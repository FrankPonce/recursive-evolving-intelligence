"""Opt-in WebAssembly capability boundary using a fixed Node.js runner.
No host imports or WASI, no shell, bounded module/input sizes and wall time.
This is not a hardened security sandbox; use an isolated machine for hostile binaries.
"""
import base64,collections,functools,json,shutil,subprocess

MAX_MODULE=65536
RUNNER=r'''
const fs=require('node:fs');
(async()=>{
 const req=JSON.parse(fs.readFileSync(0,'utf8'));
 const module=new WebAssembly.Module(Buffer.from(req.module,'base64'));
 if(WebAssembly.Module.imports(module).length!==0) throw Error('host imports forbidden');
 const exp=WebAssembly.Module.exports(module);
 if(!exp.some(x=>x.name==='memory'&&x.kind==='memory')||!exp.some(x=>x.name==='transform'&&x.kind==='function')) throw Error('missing ABI exports');
 const out=[];
 for(const row of req.inputs){
   const instance=new WebAssembly.Instance(module,{});
   const {memory,transform}=instance.exports;
   if(!(memory instanceof WebAssembly.Memory)||memory.buffer.byteLength>1048576||memory.buffer.byteLength<4096+row.length) throw Error('invalid memory size');
   const ptr=4096;
   new Uint8Array(memory.buffer,ptr,row.length).set(row);
   const n=transform(ptr,row.length);
   if(n!==row.length||memory.buffer.byteLength>1048576) throw Error('invalid result');
   out.push(Array.from(new Uint8Array(memory.buffer,ptr,n)));
 }
 process.stdout.write(JSON.stringify(out));
})().catch(e=>{process.stderr.write(String(e).slice(0,512));process.exitCode=2;});
'''

def encode_module(raw):
    if not isinstance(raw,bytes) or not 8<=len(raw)<=MAX_MODULE or raw[:8]!=b'\0asm\x01\0\0\0': raise ValueError('invalid or oversized WASM module')
    return base64.b64encode(raw).decode('ascii')

def run_module(encoded,inputs):
    if not shutil.which('node'): raise ValueError('Node.js required for optional WASM capabilities')
    if not isinstance(encoded,str) or len(encoded)>4*((MAX_MODULE+2)//3): raise ValueError('oversized WASM module')
    try: raw=base64.b64decode(encoded,validate=True)
    except (ValueError,TypeError) as e: raise ValueError('invalid module encoding') from e
    if encode_module(raw)!=encoded: raise ValueError('noncanonical module encoding')
    if not 1<=len(inputs)<=256 or any(not 2<=len(s)<=64 or any(type(x)!=int or not 0<=x<=255 for x in s) for s in inputs): raise ValueError('invalid bounded input')
    payload=json.dumps({'module':encoded,'inputs':inputs})
    try:
        result=subprocess.run(['node','--max-old-space-size=64','--wasm-max-mem-pages=16','--wasm-max-table-size=1024','-e',RUNNER],input=payload,text=True,capture_output=True,timeout=2,check=True)
        rows=json.loads(result.stdout)
    except (subprocess.SubprocessError,OSError,json.JSONDecodeError) as e: raise ValueError('WASM rejected, trapped, unavailable or timed out') from e
    if not isinstance(rows,list) or len(rows)!=len(inputs): raise ValueError('invalid module output')
    for a,b in zip(inputs,rows):
        if not isinstance(b,list) or any(type(x)!=int or not 0<=x<=255 for x in b) or collections.Counter(a)!=collections.Counter(b): raise ValueError('module violates multiset invariant')
    return [tuple(x) for x in rows]

@functools.lru_cache(maxsize=4096)
def transform(encoded,seq):
    return run_module(encoded,[seq])[0]

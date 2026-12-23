"""Compile an engine-discovered bijective byte map to WASM and independently compare
its executable behavior against the interpreter. No arbitrary source compiler input.
"""
import base64,json,shutil,subprocess,tempfile
from pathlib import Path
from .frontier import map_table,inverse
from .engine import digest,dump

def compile_map(expr):
    if not shutil.which('clang') or not shutil.which('node'):raise ValueError('clang and Node.js required')
    t=map_table(expr);inv=inverse(t)
    source='static const unsigned char f[256]={'+','.join(map(str,t))+'};\nstatic const unsigned char r[256]={'+','.join(map(str,inv))+'};\nint transform(unsigned char *p,int n){for(int i=0;i<n;i++)p[i]=f[p[i]];return n;}\nint inverse(unsigned char *p,int n){for(int i=0;i<n;i++)p[i]=r[p[i]];return n;}\n'
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);(p/'map.c').write_text(source)
        try:subprocess.run(['clang','--target=wasm32','-O2','-nostdlib','-fno-builtin','-Wl,--no-entry','-Wl,--export=transform','-Wl,--export=inverse','-Wl,--export-memory','-Wl,--initial-memory=131072','-Wl,--max-memory=131072',str(p/'map.c'),'-o',str(p/'map.wasm')],check=True,capture_output=True,timeout=10)
        except (OSError,subprocess.SubprocessError) as e:raise ValueError('compiler failed') from e
        raw=(p/'map.wasm').read_bytes()
    return raw,source
RUNNER=r'''
const fs=require('node:fs');let p=JSON.parse(fs.readFileSync(0,'utf8'));let m=new WebAssembly.Module(Buffer.from(p.module,'base64'));if(WebAssembly.Module.imports(m).length)throw Error('imports');let i=new WebAssembly.Instance(m,{}),e=i.exports;if(!(e.memory instanceof WebAssembly.Memory)||e.memory.buffer.byteLength>1048576||e.memory.buffer.byteLength<8192)throw Error('memory');let out=[];for(let row of p.rows){let b=Buffer.from(row,'hex');let mem=new Uint8Array(e.memory.buffer);let ptr=4096;mem.set(b,ptr);if(e.transform(ptr,b.length)!==b.length)throw Error('length');let after=Buffer.from(mem.slice(ptr,ptr+b.length)).toString('hex');if(e.inverse(ptr,b.length)!==b.length)throw Error('inverse');out.push([after,Buffer.from(mem.slice(ptr,ptr+b.length)).toString('hex')]);}process.stdout.write(JSON.stringify(out));
'''
def test_module(raw,rows):
    if not 8<=len(raw)<=65536 or raw[:8]!=b'\0asm\1\0\0\0' or not 1<=len(rows)<=128 or any(not 1<=len(x)<=4096 for x in rows):raise ValueError('bounded module/rows required')
    try:
        r=subprocess.run(['node','--max-old-space-size=64','--wasm-max-mem-pages=16','--wasm-max-table-size=1024','-e',RUNNER],input=json.dumps({'module':base64.b64encode(raw).decode(),'rows':[x.hex() for x in rows]}),text=True,capture_output=True,timeout=3,check=True);out=json.loads(r.stdout)
    except (OSError,subprocess.SubprocessError,ValueError) as e:raise ValueError('WASM failed') from e
    if len(out)!=len(rows) or any(b!=a.hex() for a,(_,b) in zip(rows,out)):raise ValueError('WASM inverse check failed')
    return [bytes.fromhex(a) for a,b in out]

def promote(engine,outdir):
    """Export generated native operator; engine continues to execute equivalent bounded DSL."""
    lib=engine.library();chosen=None
    def find(code):
        for ins in code:
            if ins[0]=='map':return ins[1]
            if ins[0] in lib:
                x=find(lib[ins[0]]['code'])
                if x is not None:return x
    for k,v in lib.items():
        expr=find(v['code'])
        if expr is not None and map_table(expr)!=bytes(range(256)):chosen=(k,expr);break
    if chosen is None:raise ValueError('no nonidentity map discovered')
    pid,e=chosen;raw,source=compile_map(e);rows=[bytes(range(256)),bytes(range(255,-1,-1)),*engine.train];t=map_table(e)
    if test_module(raw,rows)!=[b.translate(t) for b in rows]:raise ValueError('WASM differs from interpreter')
    p=Path(outdir);p.mkdir(parents=True,exist_ok=True);name='native_'+digest(e)[:16];(p/(name+'.wasm')).write_bytes(raw);(p/(name+'.c')).write_text(source)
    result={'primitive':pid,'expression':e,'wasm':name+'.wasm','tests':len(rows),'complete_byte_mapping_checked':True,'warning':'Generated native export; evolutionary execution remains in bounded DSL; not a hardened untrusted WASM sandbox.'}
    with engine.db:engine.event({'type':'native_export',**result})
    return result

def admit_table(engine,raw):
    """Explicitly approved external WASM. Infer a portable new byte-map operation.
    No claim of arbitrary-code safety. Native code is not retained in the execution path.
    """
    from .frontier import transform,sha
    rows=[bytes(range(256)),bytes(range(255,-1,-1)),*engine.train]
    output=test_module(raw,rows);t=output[0]
    if len(set(t))!=256 or any(a.translate(t)!=b for a,b in zip(rows,output)):raise ValueError('not a portable pointwise bijection')
    code=[['table',t.hex()]];sig=digest([sha(b) for b in output[2:]]);pid='p_'+digest(code)[:20]
    with engine.db:
        engine.db.execute('BEGIN IMMEDIATE')
        if engine.sealed():raise ValueError('sealed')
        lib=engine.library()
        if pid in lib or any(x['sig']==sig for x in lib.values()) or t==bytes(range(256)):raise ValueError('duplicate or identity')
        engine.db.execute('INSERT INTO primitives VALUES (?,?)',(pid,dump({'code':code,'sig':sig,'dependencies':[],'born':0,'contract':'bijective byte table; admitted from external native code','native_sha256':sha(raw)})))
        engine.event({'type':'native_admission','id':pid,'tests':len(rows)})
    return {'id':pid,'tests':len(rows),'native_executed':True,'runtime_uses_verified_table':True}

import json, tempfile, unittest, random, shutil, subprocess, sys
from pathlib import Path
from exnihilo.frontier import Frontier, init, corpus, transform,map_table,MAX_BYTES
from exnihilo.product import encode,decode
from exnihilo.native import compile_map,test_module,admit_table
from exnihilo.market import explore,validate_url,auto_explore
from unittest.mock import patch
from exnihilo.runtime import build,agent
from exnihilo.meta_campaign import run
class V3(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def make(self,name='a',seed=42):
        p=self.p/(name+'.sqlite');init(p,seed);return Frontier(p)
    def test_roundtrip(self):
        for b in corpus(21):
            c=[['delta'],['stride',7],['map',['xor',['mul','x',3],5]],['reverse'],['xorprev']];out=transform(b,c,{});self.assertEqual(transform(out,c,{},True),b);self.assertEqual(decode(encode(b,c,{})),b)
        with self.assertRaises(ValueError):map_table(['mul','x',2])
        with self.assertRaises(ValueError):decode(b'EXN3'+b'\0\1x')
    def test_resume_and_strategies(self):
        a=self.make('a');b=self.make('b')
        for _ in range(30):a.step()
        for _ in range(15):b.step()
        b.close();b=Frontier(self.p/'b.sqlite')
        for _ in range(15):b.step()
        self.assertEqual(a.export(),b.export());self.assertGreater(a.status()['strategies'],1);self.assertGreater(a.status()['objectives'],0);self.assertGreater(a.status()['primitives'],0);self.assertGreater(a.status()['habitats'],12);a.close();b.close()
    def test_freeze_and_product(self):
        e=self.make()
        for _ in range(40):e.step()
        c=e.freeze();self.assertEqual(c,e.freeze());self.assertTrue(e.sealed());self.assertTrue(c['resources']);self.assertTrue(c['objectives']);self.assertRaises(ValueError,e.step)
        b=build(e,self.p/'product');self.assertEqual(b['market_status'],'No verified buyer, willingness to pay, customer contact or revenue')
        if b['prototype']['created']:
            p=self.p/'product';(p/'input').write_bytes(b'hello world'*50);subprocess.run([sys.executable,'codec.py','encode','input','packed'],cwd=p,check=True);subprocess.run([sys.executable,'codec.py','decode','packed','output'],cwd=p,check=True);self.assertEqual((p/'input').read_bytes(),(p/'output').read_bytes())
        e.close()
    def test_transfer(self):
        a=self.make('a');b=self.make('b',77)
        for _ in range(25):a.step()
        r=b.transplant(a);self.assertTrue(r['accepted']);self.assertEqual(len(r['accepted']),b.status()['primitives']);b.step();a.close();b.close()
    def test_external_proposal_and_agent(self):
        a=self.make();a.submit({'code':[['delta']],'lens':[['reverse']]});x=a.step();self.assertEqual(x['code'],[['delta']]);self.assertRaises(ValueError,a.submit,{'code':[['unknown']]})
        p=self.p/'agent.py';p.write_text('import sys,json\njson.load(sys.stdin)\nprint(json.dumps({"code":[["reverse"]]}))\n');agent(a,[sys.executable,str(p)]);self.assertEqual(a.step()['code'],[['reverse']]);a.close()
    def test_evidence(self):
        a=self.make();(self.p/'source.txt').write_text('storage costs are documented.');m=self.p/'manifest.json';m.write_text(json.dumps({'sources':[{'url':'https://aws.amazon.com/s3/pricing/','kind':'price','snapshot':'source.txt','quote':'storage costs are documented.'},{'url':'https://aws.amazon.com/s3/pricing/','kind':'price','snapshot':'source.txt','quote':'not in source'},{'url':'https://aws.amazon.com/s3/pricing/','kind':'price'}]}));r=explore(a,m);self.assertEqual([x['status'] for x in r],['processed','failed','failed']);self.assertEqual(a.status()['sources'],1);self.assertRaises(ValueError,validate_url,'https://127.0.0.1/',{'127.0.0.1'});a.close()
    @unittest.skipUnless(shutil.which('clang') and shutil.which('node'),'optional compiler/runtime absent')
    def test_native(self):
        e=self.make();expr=['xor',['mul','x',7],11];raw,_=compile_map(expr);table=map_table(expr);self.assertEqual(test_module(raw,[bytes(range(256))]),[table]);p=admit_table(e,raw);lib=e.library();self.assertEqual(transform(b'hello',[[p['id']]],lib),b'hello'.translate(table));e.submit({'code':[[p['id']]]});self.assertEqual(e.step()['code'],[[p['id']]]);e.close()
    def test_campaign(self):
        a=self.make('a');b=self.make('b',73);a.close();b.close();m=self.p/'campaign.json';m.write_text(json.dumps({'worlds':[{'db':'a.sqlite'},{'db':'b.sqlite'}]}));r=run(m,10,30);self.assertEqual(r['executed'],10);r=run(m,5,30);self.assertEqual(sum(x['status']['trials'] for x in r['worlds']),15);self.assertTrue(all(x['status']['trials']>0 for x in r['worlds']))
    def test_auto_explore(self):
        e=self.make();e.step();self.assertRaises(ValueError,auto_explore,e)
        raw=json.dumps({'items':[{'title':'Need smaller compression storage footprint','html_url':'https://github.com/example/example/issues/42'}]}).encode()
        with patch('exnihilo.market.fetch',return_value=(raw,'application/json')):
            r=auto_explore(e,True,1)
        self.assertEqual(r[0]['status'],'processed');self.assertEqual(e.status()['sources'],1);e.close()
    def test_split_overlap(self):
        a=corpus(7);self.assertRaises(ValueError,init,self.p/'bad.sqlite',42,a,a)
if __name__=='__main__':unittest.main()

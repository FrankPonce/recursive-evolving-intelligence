import json,tempfile,unittest,subprocess,sys
from pathlib import Path
from exnihilo.cosmos import *

class CosmosTest(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def make(self,name='a',seed=42,cases=None):return Cosmos.init(self.p/(name+'.sqlite'),cases,seed)
    def test_type_and_fuel(self):
        self.assertEqual(execute(['length',['unique',['chars',['input']]]],'abba',{}),2)
        with self.assertRaises(ValueError):execute(['sum',['chars',['input']]],'abc',{})
        with self.assertRaises(ValueError):execute(['__import__',['input']],1,{})
        with self.assertRaises(ValueError):execute(['input'],list(range(257)),{})
    def test_replay(self):
        a=self.make();b=self.make('b')
        for _ in range(90):a.step()
        for _ in range(45):b.step()
        b.close();b=Cosmos(self.p/'b.sqlite')
        for _ in range(45):b.step()
        self.assertEqual(a.state(),b.state());s=status(a.state());self.assertGreater(s['nested_primitives'],0);self.assertGreater(s['derived_worlds'],0);self.assertGreater(s['law_worlds'],0);a.close();b.close()
    def test_world_law_and_ablation(self):
        a=self.make();a.submit({'world':'list','program':['reverse',['input']]});t=a.step();s=a.state();w=t['world_created'];pid=t['promoted'];self.assertIn(w,s['worlds']);self.assertEqual(s['worlds'][w]['law'],['reverse',['input']]);a.submit({'world':w,'program':['input']});t=a.step();self.assertEqual(t['program'],['reverse',['input']]);s=a.state();b,gone=ablate(s,pid);self.assertNotIn(w,b['worlds']);self.assertNotIn(pid,b['lib']);self.assertTrue(all(x['world'] in b['worlds'] for x in b['trials']));a.close()
    def test_causal(self):
        a=self.make()
        for _ in range(45):a.step()
        s=a.state();pid=next(iter(s['lib']));r=causal(a,pid,10,2,[{'id':'count','root':'text','cases':[{'input':'abaaa','output':2},{'input':'abcdex','output':6}]}]);self.assertEqual(r,causal(a,pid,10,2,[{'id':'count','root':'text','cases':[{'input':'abaaa','output':2},{'input':'abcdex','output':6}]}]));self.assertEqual(a.state(),s);self.assertEqual(len(r['replicates']),2);self.assertIn('new_tasks_with',r['replicates'][0]);a.close()
    def test_resources_transfer(self):
        a=self.make();b=self.make('b',77)
        for _ in range(70):a.step()
        r=find_resources(a);self.assertTrue(r['candidates']);t=transplant(b,a);self.assertTrue(t['accepted']);b.step();a.close();b.close()
    def test_product_and_source(self):
        a=self.make();a.submit({'world':'text','program':['length',['unique',['chars',['input']]]]});a.step()
        (self.p/'source.txt').write_text('The customer hypothesis is not evidence of demand.');d={'demands':[{'id':'distinct','root':'text','buyer':'test buyer','train':[{'input':'aaa','output':1},{'input':'abac','output':3}],'test':[{'input':'qwerty','output':6},{'input':'aaabbb','output':2}],'evidence':[{'url':'https://example.com/','snapshot':'source.txt','quote':'not evidence of demand.'}]}]};m=self.p/'demands.json';m.write_text(json.dumps(d));r=market_match(a,m,self.p/'products')['products'][0];self.assertTrue(r['technical_gate']);self.assertTrue(r['better_than_baseline']);self.assertEqual(r['commercial_status'],'UNVALIDATED');p=Path(r['prototype']);out=subprocess.check_output([sys.executable,str(p/'product.py')],input='"abbbc"',text=True);self.assertEqual(json.loads(out),3);d['demands'][0]['evidence'][0]['quote']='unavailable';m.write_text(json.dumps(d));self.assertRaises(ValueError,market_match,a,m,self.p/'products');a.close()
    def test_credit_and_investigation(self):
        from unittest.mock import patch
        a=self.make();a.submit({'world':'text','program':['histogram',['chars',['input']]]});t=a.step();pid=t['promoted'];self.assertTrue(pid)
        for _ in range(25):a.step()
        credit=causal_credit(a,pid,5,2);self.assertEqual(a.state()['causal_credit'][pid],credit['credit']);self.assertIn('development',a.state()['events'][-1]['probe_role'])
        (self.p/'source.txt').write_text('A histogram summarizes frequencies.');m=self.p/'sources.json';m.write_text(json.dumps({'sources':[{'url':'https://example.com/','quote':'A histogram summarizes frequencies.','snapshot':'source.txt'}]}));result=investigate(a,m,limit=30);self.assertTrue(result['plan']);self.assertTrue(result['leads']);self.assertFalse(result['network_requested'])
        raw=json.dumps({'items':[{'title':'Need histogram implementation','html_url':'https://github.com/example/example/issues/42'}]}).encode()
        with patch('exnihilo.market.fetch',return_value=(raw,'application/json')):r=investigate(a,allow_network=True,limit=2)
        self.assertTrue(r['leads']);self.assertTrue(r['network_requested']);a.close()
    def test_probes_separate(self):
        a=self.make();self.assertNotIn('probe',dump(a.state()));self.assertTrue(a.probes());a.close()
if __name__=='__main__':unittest.main()

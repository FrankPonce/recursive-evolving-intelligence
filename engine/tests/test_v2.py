import collections,json,random,shutil,tempfile,unittest
from pathlib import Path
from exnihilo.engine import Engine,init
from exnihilo.ecology import Ecology,initialize,apply,sample
from exnihilo.campaign import run
from exnihilo.commerce import dossier
from exnihilo.library import ident
from exnihilo.wasm import encode_module,run_module
ROOT=Path(__file__).resolve().parents[1]
class V2(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p=Path(self.tmp.name)
    def engine(self,name='a',**kwargs):
        path=self.p/(name+'.sqlite'); init(path,seed=42,n=6,**kwargs); e=Engine(path); self.addCleanup(e.close); return e
    def ecology(self,name='a'):
        path=self.p/(name+'.eco'); initialize(path,seed=42); e=Ecology(path); self.addCleanup(e.close); return e
    def test_learned_primitives_are_executable_and_reused(self):
        e=self.engine()
        for _ in range(90): e.step()
        lib=e.library.items; self.assertGreater(len(lib),0); self.assertTrue(any(v['dependencies'] for v in lib.values()))
        for name,v in lib.items():
            self.assertEqual(name,ident([v['body'],v['arity']])); e.library.expand([name,*v['binding']],e.fields)
        self.assertTrue(any('p_' in row[0] for row in e.db.execute('SELECT policy FROM trials')))
        self.assertRaises(ValueError,e.library.expand,['unknown','peak'],e.fields)
    def test_fixed_language_and_random_controls(self):
        for name,rand in [('fixed',False),('random',True)]:
            e=self.engine(name,learn=False,random_only=rand)
            for _ in range(25): e.step()
            self.assertEqual(e.status()['primitives'],0)
            if rand: self.assertTrue(all(row[0]=='[]' for row in e.db.execute('SELECT parents FROM trials')))
    def test_transplant_verified_and_fresh_only(self):
        a=self.engine()
        for _ in range(90): a.step()
        b=self.engine('b',world='table',world_file=ROOT/'examples/table_world.json')
        results=b.transplant(a.library.bundle()); self.assertTrue(any(x['status']=='accepted' for x in results))
        self.assertTrue(all(v['role']=='transplant' for v in b.library.items.values()))
        for _ in range(10): b.step()
        self.assertRaises(ValueError,b.transplant,a.library.bundle())
    def test_macro_expansion_bounds(self):
        e=self.engine(); # Simulate hostile local metadata: expansion remains bounded.
        e.library.items['bad']={'body':['bad','$0'],'arity':1}; e.library.arity['bad']=1
        self.assertRaises(ValueError,e.library.expand,['bad','peak'],e.fields)
    def test_ecology_new_habitats_and_replay(self):
        a=self.ecology(); b=self.ecology('b')
        for _ in range(25): a.step()
        a.db.close(); a.db=__import__('sqlite3').connect(self.p/'a.eco'); a.db.row_factory=__import__('sqlite3').Row
        for _ in range(25): a.step()
        for _ in range(50): b.step()
        self.assertEqual(a.export(),b.export()); st=a.status(); self.assertGreater(st['derived_habitats'],0); self.assertGreater(st['nested_action_macros'],0); self.assertGreater(st['lens_to_action_trials'],0)
        for t in a.export()['trials']:
            for seq in a.anchor[:2]: self.assertEqual(collections.Counter(seq),collections.Counter(apply(t['code'],seq,a.macros())))
    def test_ecology_fuel_and_integrity(self):
        self.assertRaises(ValueError,apply,[['unknown',0,1]],(1,2),{})
        self.assertRaises(ValueError,apply,[['evil']],(1,2),{'evil':{'code':[['evil']]}})
        self.assertRaises(ValueError,apply,[['rotate',999,0]],(1,2),{})
    def test_resource_miner_seals_and_retains_failures(self):
        e=self.ecology()
        for _ in range(200): e.step()
        cert=e.mine(); self.assertEqual(cert,e.mine()); self.assertEqual(cert['selected_pairs'],4); self.assertEqual(cert['passed'],1)
        self.assertRaises(ValueError,e.step)
    def test_campaign_resumes_from_counts(self):
        a=self.engine(); b=self.ecology('b'); manifest=self.p/'campaign.json'; manifest.write_text(json.dumps({'worlds':[{'db':'a.sqlite','mode':'score','weight':1},{'db':'b.eco','mode':'ecology','weight':2}]}))
        run(manifest,9); result=run(manifest,6); self.assertEqual([x['status']['trials'] for x in result['worlds']],[5,10])
    def test_dossier_quotes_and_no_revenue_claim(self):
        e=self.engine(); e.submit({'policy':'changes','probe':'changes'}); e.step(); e.freeze(json.loads((ROOT/'examples/demands.json').read_text())); report=e.validate(); v=self.p/'v.json'; v.write_text(json.dumps(report)); snap=self.p/'snapshot.txt'; snap.write_text('fixture only: need lower load changes'); m=self.p/'manifest.json'; m.write_text(json.dumps({'evidence':[{'demand_id':'D1','url':'https://example.com/fixture','snapshot':'snapshot.txt','quote':'need lower load changes','observed_at':'fixture','kind':'other'}]})); result=dossier(v,m,self.p/'out.json'); self.assertEqual(result['candidates'][0]['commercial_status'],'UNVALIDATED'); self.assertTrue(result['candidates'][0]['evidence'][0]['quote_present'])
    @unittest.skipUnless(shutil.which('node'),'optional Node.js missing')
    def test_wasm_admission_and_execution(self):
        e=self.ecology(); raw=(ROOT/'examples/sort_wasm.wasm').read_bytes(); r=e.import_wasm(raw); name=r['name']; self.assertEqual(apply([[name]],(4,2,3,1),e.macros()),(1,2,3,4)); self.assertEqual(e.import_wasm(raw)['status'],'already registered'); self.assertRaises(ValueError,e.import_wasm,b'garbage'); self.assertRaises(ValueError,run_module,encode_module(b'\0asm\x01\0\0\0'),[(1,2)])
if __name__=='__main__': unittest.main()

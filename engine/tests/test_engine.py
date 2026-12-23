import json, tempfile, unittest
from pathlib import Path
from exnihilo.engine import Engine, init
from exnihilo.dsl import check, calc, mutate
from exnihilo.worlds import Scheduling
import random

ROOT=Path(__file__).resolve().parents[1]
class Tests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p=Path(self.tmp.name)
    def create(self,name='a',seed=42,world='scheduling',world_file=None,n=3):
        p=self.p/(name+'.sqlite'); init(p,world,world_file,seed,n); return p
    def test_dsl_rejects_code_and_deep_trees(self):
        for x in [['__import__','peak'],['add','peak','other'],True,['neg',['neg',['neg',['neg',['neg',['neg','peak']]]]]],float('nan')]:
            with self.assertRaises(ValueError): check(x,['peak'])
        self.assertEqual(calc(['div',1,0],{}),0)
        r=random.Random(2); x='peak'
        for _ in range(100): x,_=mutate(r,['peak'],x); check(x,['peak'])
    def test_world_contract_and_strong_baseline(self):
        for c in Scheduling().cases(2,4):
            self.assertEqual(len(set(row['energy'] for row in c.rows)),1)
            self.assertEqual(c.rows[c.baseline]['peak'],min(row['peak'] for row in c.rows))
    def test_resume_matches_uninterrupted(self):
        a,b=self.create('a'),self.create('b')
        e=Engine(a)
        for _ in range(18): e.step()
        e.close(); e=Engine(a)
        for _ in range(20): e.step()
        x=e.context(); e.close(); e=Engine(b)
        for _ in range(38): e.step()
        self.assertEqual(x,e.context()); e.close()
    def test_submit_and_consume_once(self):
        e=Engine(self.create()); self.addCleanup(e.close)
        with self.assertRaises(ValueError): e.submit({'policy':'bad','probe':'peak'})
        e.submit({'policy':'changes','probe':'changes'}); self.assertEqual(e.step()['origin'],'external'); self.assertEqual(e.status()['queued'],0)
        self.assertNotEqual(e.step()['origin'],'external')
    def test_freeze_validation_idempotent(self):
        e=Engine(self.create()); self.addCleanup(e.close)
        e.submit({'policy':'changes','probe':'changes'}); e.step()
        e.submit({'policy':'wait','probe':'wait'}); e.step()
        e.freeze(json.loads((ROOT/'examples/demands.json').read_text())); a=e.validate(); self.assertEqual(a,e.validate()); self.assertTrue(e.status()['validated']); self.assertEqual(a['commercial_status'],'UNVALIDATED')
        with self.assertRaises(ValueError): e.step()
        with self.assertRaises(ValueError): e.submit({'policy':'wait','probe':'wait'})
        self.assertFalse(next(x for x in a['results'] if x['demand']['id']=='D3')['technical_gate'])
    def test_generic_world_and_integrity(self):
        path=self.create(world='table',world_file=ROOT/'examples/table_world.json'); e=Engine(path)
        self.assertNotIn('a4',e.train[0].actions)
        e.submit({'policy':'latency','probe':'latency'}); e.step(); e.freeze(json.loads((ROOT/'examples/table_demands.json').read_text())); self.assertTrue(e.validate()['results'][0]['technical_gate']); e.close()
        path.with_suffix('.sqlite.world.json').write_text('{}')
        with self.assertRaises(ValueError): Engine(path)
    def test_no_market_data_in_discovery(self):
        e=Engine(self.create()); self.addCleanup(e.close)
        for _ in range(8): e.step()
        self.assertNotIn('buyer',json.dumps(e.context()))
        self.assertFalse(e.status()['sealed'])

if __name__=='__main__': unittest.main()

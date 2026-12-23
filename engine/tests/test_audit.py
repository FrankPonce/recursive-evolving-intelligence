import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
from exnihilo.cosmos import (Cosmos, execute, bounded, initial_cases, market_match,
    dependency_order, transplant, causal, clean_credit, digest, compact, find_resources)
from exnihilo.evaluation import controlled_causal, validate_budget


class AuditRegression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name);self.handles=[]
    def tearDown(self):
        for c in self.handles:c.close()
        self.tmp.cleanup()
    def make(self,name='a',cases=None):
        c=Cosmos.init(self.p/(name+'.sqlite'),cases,42);self.handles.append(c);return c
    def product(self):
        c=self.make();c.submit({'world':'text','program':['length',['unique',['chars',['input']]]]});c.step()
        d={'id':'first','root':'text','buyer':'hypothesis','train':[{'input':'aaa','output':1},{'input':'abac','output':3}],
           'test':[{'input':'qwerty','output':6},{'input':'aaabbb','output':2}]}
        return c,d
    def market(self,c,demands):
        p=self.p/'demands.json';p.write_text(json.dumps({'demands':demands}),encoding='utf-8')
        return market_match(c,p,self.p/'products')
    def test_holdout_rename_and_subset_cannot_reset_usage(self):
        c,d=self.product();self.market(c,[d]);c.step();d['id']='renamed'
        with self.assertRaisesRegex(ValueError,'already used'):self.market(c,[d])
        d['test'][1]={'input':'abcdefghi','output':9}
        with self.assertRaisesRegex(ValueError,'already used'):self.market(c,[d])
    def test_batch_shared_inputs_and_exact_repeat(self):
        c,d=self.product();e=copy.deepcopy(d);e['id']='second'
        a=self.market(c,[d,e]);b=self.market(c,[d,e]);self.assertEqual(a,b)
        self.assertEqual(c.db.execute('SELECT count(*) FROM holdout_usage').fetchone()[0],2)
    def test_batch_rejects_cross_task_train_test_overlap(self):
        c,d=self.product();e=copy.deepcopy(d);e['id']='second';e['train'][0]=copy.deepcopy(d['test'][0])
        with self.assertRaisesRegex(ValueError,'overlaps'):self.market(c,[d,e])
    def test_reject_duplicate_or_reserved_demand_ids(self):
        c,d=self.product()
        for name in ('FIRST','CON','aux'):
            e=copy.deepcopy(d);e['id']=name
            with self.assertRaises(ValueError):self.market(c,[d,e])
    def test_duplicate_examples_and_wrong_root_rejected(self):
        c,d=self.product();e=copy.deepcopy(d);e['test']=[e['test'][0]]*2
        with self.assertRaises(ValueError):self.market(c,[e])
        e=copy.deepcopy(d);e['root']='missing'
        with self.assertRaises(ValueError):self.market(c,[e])
    def test_legacy_holdouts_fail_closed(self):
        c,d=self.product();c.report('historical',{'test_hash':'unknown','program':['input']})
        with self.assertRaisesRegex(ValueError,'legacy'):self.market(c,[d])
    def test_deep_or_cyclic_program_fails_cleanly(self):
        p=['input']
        for _ in range(1100):p=['reverse',p]
        with self.assertRaises(ValueError):execute(p,[1,2],{})
        p=['reverse'];p.append(p)
        with self.assertRaises(ValueError):execute(p,[1,2],{})
        with self.assertRaises(ValueError):bounded(10**1000)
    def test_compact_expansion_is_bounded(self):
        lib={};p=['input']
        for i in range(7):
            key='p_'+str(i);lib[key]={'program':['concat',p,p]};p=[key,['input']]
        with self.assertRaises(ValueError):compact(p,lib)
    def test_duplicate_discovery_inputs_rejected(self):
        cases=initial_cases();cases['text']['train'][1]=cases['text']['train'][0]
        with self.assertRaisesRegex(ValueError,'duplicate'):self.make(cases=cases)
    def test_transfer_dependencies_ignore_reset_birth_order(self):
        lib={'p_z':{'program':['reverse',['input']],'dependencies':[],'input_kind':'list','output_kind':'list','world':'list','born':0},
             'p_a':{'program':['unique',['p_z',['input']]],'dependencies':['p_z'],'input_kind':'list','output_kind':'list','world':'list','born':0}}
        self.assertEqual([k for k,v in dependency_order(lib)],['p_z','p_a'])
        a=self.make();b=self.make('b');s=a.state();s['lib']=lib
        with a.db:a.save(s)
        self.assertEqual(transplant(b,a)['accepted'],['p_z','p_a'])
        lib['p_z']['program']=['p_a',['input']]
        with self.assertRaises(ValueError):list(dependency_order(lib))
    def test_causal_cache_includes_probe_contents(self):
        c=self.make();c.submit({'world':'list','program':['reverse',['input']]});pid=c.step()['promoted']
        causal(c,pid,2,1)
        probes=c.probes();probes['list']['probe'][0]=[99,98,99,97]
        with c.db:c.db.execute('UPDATE probes SET payload=?',(json.dumps(probes),))
        causal(c,pid,2,1)
        self.assertEqual(c.db.execute('SELECT count(*) FROM reports').fetchone()[0],2)
    def test_resource_cache_includes_probe_contents(self):
        c=self.make()
        for _ in range(15):c.step()
        find_resources(c)
        probes=c.probes();probes['list']['probe'][0]=[99,98,99,97]
        with c.db:c.db.execute('UPDATE probes SET payload=?',(json.dumps(probes),))
        find_resources(c)
        self.assertEqual(c.db.execute('SELECT count(*) FROM reports').fetchone()[0],2)
    def test_economy_replay_and_exploration_floor(self):
        a=self.make();b=self.make('b')
        for _ in range(30):a.step('economy')
        for _ in range(15):b.step('economy')
        b.close();self.handles.remove(b);b=Cosmos(self.p/'b.sqlite');self.handles.append(b)
        for _ in range(15):b.step('economy')
        self.assertEqual(a.state(),b.state())
        trials=a.state()['trials'];reserve=[t for t in trials if t['exploration_reserve']]
        self.assertEqual(len(reserve),6)
        self.assertTrue(all(a.state()['worlds'][t['world']]['depth']==0 for t in reserve))
        self.assertTrue(all(t['work']['units']>0 for t in trials))
    def test_probe_values_cannot_change_search(self):
        a=self.make();b=self.make('b');probes=b.probes();probes['text']['probe'][0]='independent diagnostic only'
        with b.db:b.db.execute('UPDATE probes SET payload=?',(json.dumps(probes),))
        for _ in range(15):a.step('economy');b.step('economy')
        self.assertEqual(a.state(),b.state())
    def test_sham_matches_exactly_and_original_is_unchanged(self):
        c=self.make()
        for _ in range(25):c.step()
        s=c.state();pid=next(iter(s['lib']));r=controlled_causal(c,pid,steps=4,replicates=2)
        self.assertEqual(c.state(),s);self.assertIsNotNone(r['placebo'])
        self.assertTrue(all(x['sham_state_equal'] and x['with_minus_sham']==0 for x in r['replicates']))
        cleaned=clean_credit(copy.deepcopy(s));self.assertTrue(all(w['work']==0 for w in cleaned['worlds'].values()))
    def test_transfer_source_inputs_are_not_fresh_holdouts(self):
        c,d=self.product();cases=initial_cases();cases['text']['train'][0]='qwerty'
        source=self.make('source',cases);source.submit({'world':'text','program':['words',['input']]});source.step()
        self.assertTrue(transplant(c,source)['accepted'])
        self.assertIn(digest('qwerty'),c.state()['exposure_hashes'])
        with self.assertRaisesRegex(ValueError,'overlaps'):self.market(c,[d])
    def test_causal_panel_rejects_probe_overlap(self):
        c=self.make();c.submit({'world':'list','program':['reverse',['input']]});pid=c.step()['promoted']
        panel=[{'id':'x','root':'list','cases':[{'input':x,'output':x} for x in c.probes()['list']['probe'][:2]]}]
        with self.assertRaisesRegex(ValueError,'overlaps'):causal(c,pid,2,1,panel)
    def test_nonfinite_or_invalid_budgets(self):
        for seconds in (float('nan'),float('inf'),0,-1):
            with self.assertRaises(ValueError):validate_budget(1,seconds)
        for steps in (0,-1,True,1.5):
            with self.assertRaises(ValueError):validate_budget(steps,1)

if __name__=='__main__':unittest.main()

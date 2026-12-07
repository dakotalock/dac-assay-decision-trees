from itertools import product
from math import inf
from random import Random
import unittest
from assay import candidates, example, Planner, Test as Assay
from plan import fixture,plan

class ExactPlanning(unittest.TestCase):
    def test_threshold_inclusive_efficiency_strict(self):
        ws=candidates((20,),((18,19),),(18,19))
        self.assertEqual(ws,(((18,),0),((19,),19)))
        self.assertEqual(Planner(ws,[],1,1,19).verdict(3),"no_strict_improvement")

    def test_plan_and_replay(self):
        p=fixture('fixtures/guarded.json')
        self.assertEqual(plan(p)['worst_case_additional_cost'],1)
        self.assertEqual(plan(p,[("pool borderline batches",1610)])['verdict'],"improves")
        self.assertEqual(plan(p,[("pool borderline batches",1608)])['verdict'],"no_strict_improvement")
        self.assertEqual(plan(p,[("pool borderline batches",999)])['verdict'],"inconsistent")

    def test_sensitivity(self):
        for err,guard,opt in [(0,True,1),(1,True,1),(2,True,2),(0,False,2)]:
            p=example(err,1,guard)
            self.assertEqual(p.opt(p.start,p.all_tests)[0],opt)
        p=example(3,1,True,3)
        self.assertEqual(p.opt(p.start,p.all_tests)[0],inf)
        a,b=p.ambiguity_witness()
        self.assertNotEqual(p.labels[p.worlds.index(a)],p.labels[p.worlds.index(b)])
        for t in p.tests:
            self.assertLessEqual(abs(sum(a[k]-b[k] for k in t.indices)),2*t.error)

    def test_adaptivity_toy_oracle_cases(self):
        # Decision is y if x is 0, z otherwise: two adaptive, three fixed.
        worlds=[((x,y,z),y if x==0 else z) for x,y,z in product(range(2),repeat=3)]
        p=Planner(worlds,[Assay(str(k),(k,)) for k in range(3)],1,2,1)
        self.assertEqual(p.opt(p.start,p.all_tests),(2,0))
        self.assertEqual(p.fixed()[0],3)

    def test_against_direct_exhaustive_oracle(self):
        rng=Random(110)
        for _ in range(60):
            ws=[(x,rng.randrange(2)) for x in product(range(3),repeat=2) if rng.random()<.6]
            if not ws:
                continue
            tests=[Assay(str(i),ks,rng.randrange(2),rng.randrange(1,4))
                   for i,ks in enumerate([(0,),(1,),(0,1)])]
            def oracle(sub,choices):
                if len({b for _,b in sub})<=1:
                    return 0
                scores=[]
                for j in choices:
                    t=tests[j]
                    subset=[]
                    for y in range(6):
                        branch=[(x,b) for x,b in sub if abs(sum(x[k] for k in t.indices)-y)<=t.error]
                        if branch:
                            subset.append(oracle(branch,[i for i in choices if i!=j]))
                    scores.append(t.cost+max(subset))
                return min(scores,default=inf)
            p=Planner(ws,tests,1,2,1)
            self.assertEqual(p.opt(p.start,p.all_tests)[0],oracle(ws,[0,1,2]))
            self.assertEqual(p.fixed()[0]==inf,p.ambiguity_witness() is not None)

if __name__=="__main__":
    unittest.main()

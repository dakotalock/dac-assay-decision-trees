"""Exact, small, finite test planning for a purity-adjusted DAC comparison."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import product, combinations
from math import inf

@dataclass(frozen=True)
class Test:
    name: str
    indices: tuple
    error: int = 0
    cost: int = 1

    def __post_init__(self):
        if (not self.indices or len(set(self.indices)) != len(self.indices)
            or any(not isinstance(i, int) or i < 0 for i in self.indices)
            or not isinstance(self.error, int) or self.error < 0
            or not isinstance(self.cost, int) or self.cost <= 0):
            raise ValueError("invalid assay indices, integer error, or positive cost")

def candidates(totals, ranges, pooled, ratio=(95,100)):
    """All finite worlds, conditioned on an already observed pooled mass interval."""
    if len(totals) != len(ranges) or not totals or min(totals) <= 0 or pooled[0] > pooled[1]:
        raise ValueError("invalid batches or pool interval")
    n,d = ratio
    if not 0 < n <= d:
        raise ValueError("invalid purity ratio")
    domains = tuple(tuple(sorted(set(items))) for items in ranges)
    if any(not values or min(values)<0 or max(values)>t for t,values in zip(totals,domains)):
        raise ValueError("CO2 outside physical batch bounds")
    return tuple((x,sum(c for c,t in zip(x,totals) if d*c >= n*t))
                 for x in product(*domains) if pooled[0] <= sum(x) <= pooled[1])

class Planner:
    def __init__(self, worlds, tests, candidate_energy, baseline_energy, baseline_qualified):
        """Decision: strict increase in qualified CO2 per unit energy vs fixed baseline."""
        if not worlds:
            raise ValueError("inconsistent input: zero feasible worlds")
        if min(candidate_energy,baseline_energy,baseline_qualified) <= 0:
            raise ValueError("positive energy and baseline quantity required")
        self.worlds=tuple(x for x,_ in worlds)
        self.labels=tuple(q*baseline_energy > baseline_qualified*candidate_energy for _,q in worlds)
        self.tests=tuple(tests)
        if len({t.name for t in self.tests}) != len(self.tests):
            raise ValueError("assay names must be unique")
        if any(max(t.indices) >= len(self.worlds[0]) for t in self.tests):
            raise ValueError("assay references nonexistent batch")
        self.winning=sum(1<<i for i,v in enumerate(self.labels) if v)
        self.start=(1<<len(worlds))-1
        self.partitions=[]
        for test in self.tests:
            result={}
            for i, world in enumerate(self.worlds):
                center=sum(world[j] for j in test.indices)
                for obs in range(max(0,center-test.error),center+test.error+1):
                    result[obs]=result.get(obs,0)|(1<<i)
            self.partitions.append(result)
        self.all_tests=(1<<len(tests))-1
        self.opt=lru_cache(None)(self._opt)
    def verdict(self, possible):
        if not possible:
            return "inconsistent"
        if not (possible & self.winning):
            return "no_strict_improvement"
        if not (possible & ~self.winning):
            return "improves"
        return "unresolved"
    def branches(self, possible, k):
        return {y:mask & possible for y,mask in self.partitions[k].items() if mask & possible}
    def _opt(self, possible, remaining):
        if self.verdict(possible) != "unresolved":
            return 0,None
        best=inf,None
        for k,t in enumerate(self.tests):
            if not remaining & (1<<k):
                continue
            masks=set(self.branches(possible,k).values())
            if possible in masks:
                # Worst-case uninformative branch: discard this paid test instead.
                continue
            total=t.cost+max(self.opt(b,remaining^(1<<k))[0] for b in masks)
            if total<best[0]:
                best=total,k
        return best
    def fixed(self):
        """Cheapest fixed test list, checked by cross-label ambiguity pairs."""
        pairs=[(i,j) for i,v in enumerate(self.labels) if v
               for j,w in enumerate(self.labels) if not w]
        if not pairs:
            return 0,()
        needed=[]
        for i,j in pairs:
            a,b=self.worlds[i],self.worlds[j]
            mask=sum(1<<k for k,t in enumerate(self.tests)
                     if abs(sum(a[d]-b[d] for d in t.indices))>2*t.error)
            if not mask:
                return inf,()
            needed.append(mask)
        best=inf,()
        for length in range(1,len(self.tests)+1):
            for ks in combinations(range(len(self.tests)),length):
                mask=sum(1<<k for k in ks)
                cost=sum(self.tests[k].cost for k in ks)
                if cost<best[0] and all(mask & n for n in needed):
                    best=cost,tuple(self.tests[k].name for k in ks)
        return best
    def ambiguity_witness(self):
        """One opposite-decision pair that all available assays can confuse, if any."""
        for i,v in enumerate(self.labels):
            if not v:
                continue
            for j,w in enumerate(self.labels):
                if w:
                    continue
                a,b=self.worlds[i],self.worlds[j]
                if all(abs(sum(a[d]-b[d] for d in t.indices))<=2*t.error for t in self.tests):
                    return a,b
        return None

def example(pool_error=0,pool_cost=1,guarded=True,single_error=0,pool=True):
    borderline=(*range(798,801),*range(805,808)) if guarded else range(798,808)
    worlds=candidates((845,845,800,800),(borderline,borderline,range(680,713),range(680,713)),(2987,2987))
    tests=[Test("batch "+str(k+1),(k,),single_error) for k in range(2)]
    if pool:
        tests.append(Test("pool borderline batches",(0,1),pool_error,pool_cost))
    return Planner(worlds,tests,80,100,1800)

if __name__ == "__main__":
    print("fixture,pool_error,pool_cost,single_error,worlds,optimal_worst_case,fixed_cost,first_assay")
    for guard in [True,False]:
        for err,cost,se,enable in [(0,1,0,False),(0,1,0,True),(1,1,0,True),(2,1,0,True),(2,1,2,True),(0,2,0,True),(0,3,0,True),(3,1,3,True)]:
            p=example(err,cost,guard,se,enable)
            val,k=p.opt(p.start,p.all_tests)
            print(f"{'guarded' if guard else 'contiguous'},{err if enable else 'none'},{cost if enable else 'none'},{se},{len(p.worlds)},{val},{p.fixed()[0]},{p.tests[k].name if k is not None else 'none'}")

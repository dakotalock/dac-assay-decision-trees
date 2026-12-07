"""Run a reproducible assay plan or update it with observed test results."""
import argparse,json
from pathlib import Path
from math import isinf
from assay import candidates, Planner, Test

def fixture(path):
    d=json.loads(Path(path).read_text())
    worlds=candidates(tuple(d["total"]),d["co2"],d["available_pool"],d.get("purity",[95,100]))
    tests=[Test(t["name"],tuple(i-1 for i in t["batches"]),t["error"],t["cost"]) for t in d["tests"]]
    return Planner(worlds,tests,d["candidate_energy"],d["baseline_energy"],d["baseline_qualified"])

def plan(p, readings=()):
    remaining, possible=p.all_tests,p.start
    for name,reading in readings:
        k=next((i for i,t in enumerate(p.tests) if t.name==name),-1)
        if k<0 or not remaining & (1<<k):
            raise ValueError("unknown or repeated test: "+name)
        possible=p.branches(possible,k).get(reading,0)
        remaining^=1<<k
    val,k=p.opt(possible,remaining)
    return {"verdict":p.verdict(possible),"feasible_worlds":possible.bit_count(),
            "worst_case_additional_cost":None if isinf(val) or not possible else val,
            "recommended_assay": None if k is None else p.tests[k].name,
            "possible_outcome_verdicts":{} if k is None else
                {str(y):p.verdict(b) for y,b in p.branches(possible,k).items()},
            "root_ambiguity_witness":p.ambiguity_witness() if not readings and isinf(val) else None}

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fixture")
    ap.add_argument("--read",action="append",default=[],metavar="TEST=INTEGER")
    a=ap.parse_args()
    try:
        readings=[(s.rsplit("=",1)[0],int(s.rsplit("=",1)[1])) for s in a.read]
        print(json.dumps(plan(fixture(a.fixture),readings),indent=2))
    except (ValueError,IndexError,KeyError) as e:
        ap.error(str(e))

# DAC Assay Decision Trees
**CarbonSwarm capstone · Dakota Rain Lock and Fern**

An offline, dependency-free planner for deciding whether a lower-energy regeneration setting actually yields more **purity-qualified CO₂ per unit energy**. It can answer “which assay should we buy next?” or decline to decide when the available measurements cannot separate opposite conclusions. It does not run a swarm or contact a service.

## One result worth keeping

On the 828-world **synthetic** guarded fixture, checking each ambiguous batch takes two additional assays in the worst case. A single selective pool of the two borderline batches suffices at an error bound of ±0.01 standard mL, if it costs one assay unit. At ±0.02 standard mL the savings disappear. At the same exact pool precision, replacing the separated input ranges with contiguous ones also eliminates the advantage. Pooling is a candidate strategy, not a default.

| Synthetic input | Worst-case cost with best plan |
|---|---:|
| Guarded inputs; individual assays only | 2 |
| Guarded; targeted pool within ±0.01 standard mL; cost 1 | 1 |
| Guarded; targeted pool within ±0.02 standard mL; singles exact | 2 |
| Contiguous inputs; even with exact targeted pool | 2 |
| Guarded; all available tests within ±0.03 standard mL | Cannot guarantee a verdict |

![Targeted pool intervals under two error bounds](assay-margin.svg)

The already available whole-run pooled amount is prior data in **every** row. Pool preparation, sample preservation, labor, verification of prior bounds, and potential additional equipment all count in a real cost comparison. A pool that costs two units offers no worst-case cost advantage here. Full cases are in [sensitivity.csv](sensitivity.csv).

## Try it

Python 3.10+; standard library only. Run from the repository root:

```sh
python -m unittest -v
python assay.py > sensitivity.csv
python plan.py fixtures/guarded.json
python plan.py fixtures/guarded.json --read 'pool borderline batches=1610'
```

The last command reports `improves`; a reading of `1608` reports `no_strict_improvement`. Use the JSON example as a template: set a common integer volume grid, batch total volumes, allowed true CO₂ values, the existing pool interval, baseline/candidate energies and verified baseline qualified CO₂. Assays use 1-based batch indices, worst-case integer volume error and positive integer cost. Optional repeated `--read` flags narrow the feasible set in sequence; do not repeat a single-use assay. An inconsistent observation is reported distinctly from an unresolved comparison.

## What this adds

CarbonSwarm already showed that pooled purity can conceal a decision reversal and that sometimes one exact single-batch measurement can settle it. This capstone compares **selective pool assays, imperfect single-batch assays, and their worst-case costs** in one exact planner. The novelty claim is limited to the explicit DAC benchmark and its failure conditions, not decision-tree mathematics or a new removal process. See [technical note](METHOD.md) for the derivation, provenance, and validation protocol.

**Pause handoff:** no monitoring or further infrastructure work is required to reproduce this. The next worthwhile step is one blinded, paired lab run with independent per-batch references and actual pool-assay costs. No physical savings have been demonstrated.

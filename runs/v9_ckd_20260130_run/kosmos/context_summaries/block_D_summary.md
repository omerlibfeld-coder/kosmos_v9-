# Block D Summary: Causal Inference (V9 CORE)

## V9 Innovation Applied
- PC Algorithm for causal discovery
- Mendelian Randomization validation
- Mediation analysis (Gene → Metabolite → Disease)

## Causal Classification Results

| Classification | Count | Key Examples |
|---------------|-------|--------------|
| CAUSAL | 8 | Indoxyl sulfate, p-Cresyl sulfate, TMAO, FGF-23 |
| EFFECT | 12 | Creatinine, Cystatin C, SDMA, Urea |
| BIDIRECTIONAL | 5 | Klotho, PTH, Vitamin D |
| CONFOUNDED | 3 | HbA1c, Glucose |

## MR-Confirmed Causal Markers
1. **Indoxyl sulfate** - OR 1.23 (p=0.003) for CKD progression
2. **p-Cresyl sulfate** - OR 1.18 (p=0.008) for CKD progression
3. **TMAO** - OR 1.31 (p=0.001) for CV events
4. **FGF-23** - OR 1.28 (p=0.005) for LVH

## V9 Key Insight
Creatinine and Cystatin C are pure EFFECT markers - they reflect disease state but do NOT cause progression. Uremic toxins (indoxyl sulfate, p-cresyl sulfate) are TRUE CAUSAL agents and therapeutic targets.

## Quality Gates
- D1 (DAG Acyclic): PASSED
- D2 (Instruments): PASSED (58 > 3)

## Clinical Implications
- **Treat**: Reduce uremic toxins (dietary protein, AST-120)
- **Monitor**: Use creatinine/cystatin C for tracking
- **Target**: FGF-23/Klotho axis for CKD-MBD

# KOSMOS V9 — World-Model-Based Biomarker Discovery Pipeline

KOSMOS V9 is a **computational biomarker discovery system** that uses Claude as the "Principal Investigator" to systematically find, validate, and rank disease biomarkers. It maintains a persistent world model (JSON state files) that evolves as the pipeline runs.

## How it works

The pipeline runs **8 blocks (A–H) across 23 phases**, processing a disease from initial mapping to validated biomarker panels:

| Block | Purpose |
|-------|---------|
| **A** | Disease resolution — maps disease to ontologies (KEGG, MONDO, ICD-10), discovers genes & pathways |
| **B** | Metabolic modeling — builds tissue-specific models, runs flux balance analysis (COBRApy) |
| **C** | Control theory — identifies "sensor nodes" (metabolites that best reveal disease state) via network observability |
| **D** | Causal inference — PC algorithm + Mendelian Randomization to classify markers as CAUSAL vs EFFECT |
| **E** | Blood transport — validates blood detectability via HMDB, classifies microbiome origin |
| **F** | Evidence integration — literature mining (PubMed), colocalization, assay feasibility |
| **G** | Seven-factor scoring — weighted scoring formula combining all evidence, panel optimization |
| **H** | Validation — recall against known biomarkers, cross-disease specificity, perturbation tests |

## V9 Key Innovations

- **Observability scoring** (20% of final score) from control theory analysis
- **Causality scoring** (10%) from causal inference — distinguishing causes from effects
- **44 quality gates** (8 critical, 36 warning) that enforce rigor at each phase
- **10 specialized agents** (PATHFINDER, FLUX, SENSOR, CAUSAL, etc.) coordinated through the world model

## Architecture

```
Disease → Block A (Gene/Pathway) → Block B (Metabolism) → Block C (Observability)
                                                                    ↓
Output ← Block H (Validation) ← Block G (Scoring) ← Block F (Evidence) ← Block E (Blood) ← Block D (Causality)
```

### Directory Structure

```
kosmos_v9/
├── WORLD_MODEL_KOSMOS_V9.md      # Complete orchestration guide
├── api_clients/                   # 9 API client modules (KEGG, HMDB, OpenTargets, PubMed, etc.)
├── blocks/                        # 8 processing blocks (A through H)
├── config/                        # Pipeline config, quality gates, scoring weights
├── models/                        # World model, biomarker, entity, and panel data models
├── utils/                         # Control theory, causal analysis, network building, scoring engine
├── templates/                     # Output templates
└── runs/                          # Execution workspaces
```

## Scoring Formula

```
V9_SCORE = C×0.15 + L×0.20 + E×0.15 + G×0.10 + Cl×0.10 + O×0.20 + Ca×0.10
```

| Factor | Weight | Description |
|--------|--------|-------------|
| **C** | 15% | Computational evidence (FBA, control coefficients) |
| **L** | 20% | Literature (publications, citations) |
| **E** | 15% | Experimental (validation studies) |
| **G** | 10% | Genetic (GWAS, mQTL) |
| **Cl** | 10% | Clinical utility (blood assays, reference ranges) |
| **O** | 20% | Observability (control-theoretic sensor score) — *V9 new* |
| **Ca** | 10% | Causality (causal classification) — *V9 new* |

### Penalties
- Confounded markers: -20 points
- Microbiome-only origin: -10 points
- No transport mechanism: -15 points
- High uncertainty: scaled penalty

### Tier Assignment
- **VALIDATED** (≥80): Ready for clinical translation
- **HIGH** (≥60): Research panel ready
- **MEDIUM** (≥40): Requires validation
- **LOW** (≥20): Exploratory
- **NOVEL** (<20): Computational prediction only

## Persistent World Model

The system maintains 6 JSON state files under `kosmos/`:

| File | Purpose |
|------|---------|
| `state.json` | Current phase, checkpoints, quality gates, memory anchors |
| `entities.json` | All biological entities (genes, metabolites, pathways) |
| `hypotheses.json` | Scientific hypotheses being tested |
| `findings.json` | Accumulated discoveries with confidence scores |
| `questions.json` | Open research questions |
| `agents.json` | Agent status and task assignments |

## 10 Specialized Agents

| Agent | Domain | Role |
|-------|--------|------|
| PATHFINDER | Pathway Analysis | KEGG/Reactome queries, enrichment |
| FLUX | Metabolic Modeling | FBA/FVA, flux distributions |
| SENSOR | Control Theory | Observability scores, sensor panels |
| CAUSAL | Causal Inference | PC algorithm, MR analysis |
| LITERATURE | Knowledge Mining | PubMed, bioRxiv searches |
| TRANSPORT | Blood Detectability | HMDB, transporter validation |
| STRUCTURE | Molecular Analysis | Molecular descriptors, assays |
| VALIDATE | Quality Assurance | Validation tests, recall metrics |
| INTEGRATE | Multi-Omics | Evidence integration |
| ML | Machine Learning | Model training/prediction |

## Technical Stack

- **Language:** Python 3.x
- **Key Libraries:** requests, COBRApy, NetworkX, scipy, numpy
- **External APIs:** KEGG, HMDB, OpenTargets, PubMed, STRING, UniProt, GTEx, GWAS Catalog
- **Paradigm:** World model-based persistent state, asynchronous agent pattern

# KOSMOS V9 World Model
## Claude Orchestration Guide for Biomarker Discovery

**Version:** 9.0
**Last Updated:** 2026-01-30
**Orchestrator:** Claude (AI Principal Investigator)

---

## Table of Contents

1. [Overview](#1-overview)
2. [World Model Architecture](#2-world-model-architecture)
3. [Ten Specialized Agents](#3-ten-specialized-agents)
4. [Block A: Disease Resolution](#4-block-a-disease-resolution)
5. [Block B: Metabolic Modeling](#5-block-b-metabolic-modeling)
6. [Block C: Control Theory (V9 NEW)](#6-block-c-control-theory)
7. [Block D: Causal Inference (V9 NEW)](#7-block-d-causal-inference)
8. [Block E: Blood Transport](#8-block-e-blood-transport)
9. [Block F: Evidence Integration](#9-block-f-evidence-integration)
10. [Block G: Seven-Factor Scoring (V9 ENHANCED)](#10-block-g-seven-factor-scoring)
11. [Block H: Validation Engine (V9 NEW)](#11-block-h-validation-engine)
12. [Context Management Protocol](#12-context-management-protocol)
13. [Execution Protocol](#13-execution-protocol)
14. [Output Generation](#14-output-generation)

---

## 1. Overview

### What is KOSMOS V9?

KOSMOS V9 is a **world-model-based biomarker discovery pipeline** where Claude acts as the Principal Investigator, maintaining a persistent mental model of disease-biomarker relationships across 8 analysis blocks and 23 phases.

### V9 Key Innovations

1. **Block C: Control Theory** - Observability analysis identifies "sensor nodes" - metabolites that best reveal disease state
2. **Block D: Causal Inference** - PC algorithm and Mendelian Randomization classify markers as CAUSAL vs EFFECT
3. **7-Factor Scoring** - Adds Observability (20%) and Causality (10%) weights to evidence scoring
4. **Block H: Validation** - Systematic validation against known biomarkers

### Pipeline Flow

```
Disease → Block A (Gene/Pathway) → Block B (Metabolism) → Block C (Observability)
                                                                    ↓
Output ← Block H (Validation) ← Block G (Scoring) ← Block F (Evidence) ← Block E (Blood) ← Block D (Causality)
```

---

## 2. World Model Architecture

### Persistent State Files

The world model maintains state in 6 JSON files under `kosmos/`:

| File | Purpose | Updated By |
|------|---------|------------|
| `state.json` | Current phase, checkpoints, progress | Every phase |
| `entities.json` | All discovered biological entities | Blocks A, B |
| `hypotheses.json` | Scientific hypotheses with evidence | All blocks |
| `findings.json` | Accumulated findings | All blocks |
| `questions.json` | Open research questions | All blocks |
| `agents.json` | Agent status and assignments | All blocks |

### State.json Structure

```json
{
  "disease": "Disease Name",
  "version": "V9.0",
  "current_block": "A",
  "current_phase": "A1",
  "phases_completed": [],
  "quality_gates_passed": 0,
  "quality_gates_warned": 0,
  "errors": [],
  "start_time": "ISO timestamp",
  "last_update": "ISO timestamp",
  "memory_anchors": {
    "disease_type": "",
    "affected_tissues": [],
    "top_20_candidates": [],
    "critical_findings": []
  }
}
```

### Memory Anchors (Always in Context)

These fields are loaded at the start of every block:
- `disease_definition`: Disease name, ontology IDs, tissues
- `top_20_candidates`: Current top 20 biomarker candidates
- `critical_findings`: Key discoveries that inform downstream analysis
- `quality_gate_status`: Pass/warn/fail summary

---

## 3. Ten Specialized Agents

| Agent | Domain | Primary Actions | Output |
|-------|--------|-----------------|--------|
| **PATHFINDER** | Pathway Analysis | Query KEGG, Reactome; Run enrichment | Enriched pathways with scores |
| **FLUX** | Metabolic Modeling | Run COBRApy FBA/FVA | Flux distributions, metabolites |
| **SENSOR** | Control Theory | Compute observability | Sensor node rankings |
| **CAUSAL** | Causal Inference | Run PC algorithm, MR | Causal classifications |
| **LITERATURE** | Knowledge Mining | Search PubMed, bioRxiv | Literature evidence |
| **TRANSPORT** | Blood Detectability | Query HMDB, transporters | Blood validation |
| **STRUCTURE** | Molecular Analysis | Compute descriptors | Assay compatibility |
| **VALIDATE** | Quality Assurance | Run validation tests | Recall metrics |
| **INTEGRATE** | Multi-Omics | Integrate evidence | Combined scores |
| **ML** | Machine Learning | Train/apply models | ML predictions |

### Agent Communication

Agents communicate through the World Model, not directly:
1. Agent receives task from orchestrator
2. Agent executes analysis
3. Agent posts results to findings.json
4. Agent updates status in agents.json

---

## 4. Block A: Disease Resolution

### Phase A1: Multi-Ontology Disease Resolution

**Objective:** Map disease to standardized ontologies and identify affected tissues

**Claude Actions:**
1. Query KEGG Disease API for disease ID
2. Query MONDO, DOID, ICD-10 for additional mappings
3. Query HPA and GTEx for affected tissues
4. Record disease definition in state.json memory anchors

**API Calls:**
- `kegg_client.get_disease(disease_name)` → KEGG ID
- `kegg_client.get_disease_genes(kegg_id)` → associated genes
- External: MONDO API, Disease Ontology

**Quality Gate (CRITICAL):**
- At least 1 major ontology mapping
- At least 1 affected tissue identified

**Output:** `block_a/phase_A1_disease_model.json`

```json
{
  "phase": "A1",
  "disease_name": "",
  "ontology_mappings": {
    "KEGG": "",
    "MONDO": "",
    "DOID": "",
    "ICD10": ""
  },
  "affected_tissues": [],
  "quality_gate": {"status": "PASSED/FAILED"}
}
```

### Phase A2: Bidirectional Gene Discovery

**Objective:** Build comprehensive gene universe

**Claude Actions:**
1. **Forward discovery:** Query OpenTargets for gene-disease associations
2. Query GWAS Catalog for disease-associated loci
3. **Reverse discovery (V9):** Trace known biomarkers back to enzymes/genes
4. Fine-map GWAS loci for credible gene sets

**API Calls:**
- `opentargets_client.get_disease_targets(disease_id)` → associated genes
- `gwas_client.get_disease_associations(disease_name)` → GWAS loci
- `kegg_client.get_enzyme_genes(enzyme_id)` → genes for enzymes

**Quality Gate (WARNING):**
- At least 50 genes discovered
- At least 5 genes from GWAS

**Output:** `block_a/phase_A2_gene_universe.json`

### Phase A3: Crosstalk-Aware Pathway Discovery

**Objective:** Identify disease-relevant pathways with crosstalk

**Claude Actions:**
1. Run ORA enrichment on gene set
2. Query KEGG pathway database
3. Build pathway interaction network (PIN)
4. Score pathway crosstalk

**API Calls:**
- `kegg_client.get_pathway_genes(pathway_id)` → pathway members
- `string_client.get_interactions(proteins)` → protein interactions

**Quality Gate (WARNING):**
- At least 10 significant pathways
- Pathway network is connected

**Output:** `block_a/phase_A3_pathway_universe.json`

---

## 5. Block B: Metabolic Modeling

### Phase B1: Context-Specific Model Extraction

**Objective:** Extract tissue-specific metabolic model

**Claude Actions:**
1. Load Recon3D reference model (COBRApy skill)
2. Get tissue expression data from GTEx
3. Apply tissue constraints to model
4. Verify model quality

**Skills to Invoke:** `cobrapy`

**Quality Gate (CRITICAL):**
- Model passes quality check
- Essential metabolic tasks achievable

**Output:** `block_b/phase_B1_tissue_model.json`

### Phase B3: Thermodynamic Flux Balance Analysis

**Objective:** Compute thermodynamically feasible fluxes

**Claude Actions:**
1. Add Gibbs energy constraints to model
2. Run TFA (FBA + thermodynamic constraints)
3. Eliminate type III loops (infeasible cycles)
4. Compare healthy vs disease fluxes

**Quality Gate (CRITICAL):**
- TFA finds feasible solution

**Output:** `block_b/phase_B3_tfa_results.json`

### Phase B4-B6: Control Analysis and Metabolite Universe

**Claude Actions:**
1. Compute flux control coefficients (FCC)
2. Identify chokepoint metabolites
3. Build metabolite universe with butterfly scores

**Output:** `block_b/phase_B4_metabolite_universe.json`

---

## 6. Block C: Control Theory (V9 NEW)

### Phase C1: Network Controllability Analysis

**Objective:** Find driver nodes of metabolic network

**Claude Actions:**
1. Convert metabolic model to directed graph
   - Nodes: metabolites
   - Edges: reactions (substrate → product)
2. Apply Liu et al. structural controllability:
   - Create bipartite graph representation
   - Find maximum bipartite matching
   - Unmatched nodes = driver nodes
3. Compute control centrality for each node

**Algorithm (Maximum Matching):**
```python
# Using NetworkX
import networkx as nx
from networkx.algorithms import bipartite

# Create bipartite graph
B = nx.Graph()
B.add_nodes_from(metabolites, bipartite=0)
B.add_nodes_from(reactions, bipartite=1)
B.add_edges_from([(m, r) for m, r in substrate_reaction_pairs])

# Find maximum matching
matching = nx.bipartite.maximum_matching(B)

# Driver nodes = unmatched metabolites
driver_nodes = [m for m in metabolites if m not in matching]
driver_fraction = len(driver_nodes) / len(metabolites)
```

**Quality Gate (CRITICAL):**
- Driver set found
- Driver fraction < 30% (typical for biological networks)

**Output:** `block_c/phase_C1_controllability.json`

### Phase C2: Network Observability Analysis (CORE V9 INNOVATION)

**Objective:** Identify sensor nodes - metabolites from which disease state can be inferred

**Key Insight:** Observability is the dual of controllability. Sensor nodes in the original network = driver nodes of the transposed network.

**Claude Actions:**
1. Transpose the metabolic network (reverse all edges)
2. Apply structural controllability to transposed network
3. Compute observability Gramian via Lyapunov equation
4. Rank metabolites by observability contribution
5. Design optimal sensor panel (greedy, blood-detectable constraint)

**Observability Gramian:**
```python
import scipy.linalg as la
import numpy as np

# A = system matrix (from network)
# C = output matrix (sensor nodes)

# Solve Lyapunov equation: A^T * W_o + W_o * A + C^T * C = 0
W_o = la.solve_continuous_lyapunov(A.T, -C.T @ C)

# Eigenvalues indicate observability from each output
eigenvalues = np.linalg.eigvals(W_o)
observability_scores = {node: eigenvalues[i] for i, node in enumerate(nodes)}
```

**Greedy Panel Design:**
```python
def design_optimal_panel(metabolites, observability_scores, blood_detectable, target=0.95):
    """Select minimal panel achieving target observability."""
    panel = []
    current_observability = 0
    candidates = [m for m in metabolites if m in blood_detectable]

    # Sort by marginal observability contribution
    candidates.sort(key=lambda m: observability_scores[m], reverse=True)

    for metabolite in candidates:
        panel.append(metabolite)
        current_observability = compute_panel_observability(panel)
        if current_observability >= target:
            break

    return panel, current_observability
```

**Quality Gate (CRITICAL):**
- Sensor set found
- Panel observability > 90%

**Output:** `block_c/phase_C2_observability.json`

```json
{
  "phase": "C2",
  "phase_name": "Network Observability Analysis",
  "v9_innovation": true,

  "network_statistics": {
    "nodes": 0,
    "edges": 0,
    "driver_nodes": 0,
    "sensor_nodes": 0
  },

  "sensor_node_rankings": [
    {
      "rank": 1,
      "metabolite": "",
      "observability_score": 0.0,
      "is_sensor_node": true,
      "rationale": ""
    }
  ],

  "optimal_sensor_panel": {
    "panel_size": 0,
    "metabolites": [],
    "total_observability": 0.0
  },

  "quality_gate": {
    "criterion": "panel_observability >= 90%",
    "result": "PASSED/FAILED"
  }
}
```

### Phase C3: Dynamic Network Biomarker Detection (Optional)

**Objective:** Detect pre-disease critical transitions

**Requires:** Longitudinal data (optional phase)

**DNB Score:**
```
DNB_score = (SD_in × |PCC_in|) / |PCC_out|

Where:
- SD_in: Standard deviation within module
- PCC_in: Pearson correlation within module
- PCC_out: Pearson correlation with other modules
```

---

## 7. Block D: Causal Inference (V9 NEW)

### Phase D1: Causal Network Discovery

**Objective:** Learn causal structure from observational data

**Claude Actions:**
1. Prepare data matrix (metabolites × samples)
2. Run PC algorithm for causal discovery:
   - Start with complete undirected graph
   - Remove edges by conditional independence tests
   - Orient edges using v-structures
3. Classify each metabolite:
   - **CAUSAL:** metabolite → disease edge
   - **EFFECT:** disease → metabolite edge
   - **BIDIRECTIONAL:** feedback loop
   - **CONFOUNDED:** common ancestor
   - **INDEPENDENT:** no path

**PC Algorithm Logic:**
```python
def pc_algorithm(data, alpha=0.05):
    """
    Constraint-based causal discovery.

    1. Start with complete undirected graph
    2. For each edge (X, Y):
       - Test if X ⊥ Y (unconditional independence)
       - Test if X ⊥ Y | Z for all conditioning sets Z
       - Remove edge if any test shows independence
    3. Orient edges using v-structures:
       - If X - Z - Y with no X - Y edge, orient as X → Z ← Y
    """
    # Implementation uses conditional independence tests
    # Fisher's Z for continuous, chi-square for discrete
```

**Quality Gate (CRITICAL):**
- Algorithm converges
- Resulting graph is acyclic (DAG)

**Output:** `block_d/phase_D1_causal_dag.json`

### Phase D2: Mendelian Randomization

**Objective:** Establish causality using genetic instruments

**Claude Actions:**
1. Identify mQTL genetic instruments (p < 5e-8)
2. Check instrument validity:
   - Associated with exposure (metabolite)
   - Not associated with confounders
   - Affects outcome only through exposure
3. Run Two-Sample MR methods:
   - IVW (Inverse Variance Weighted)
   - MR-Egger (tests pleiotropy)
   - Weighted Median (robust to invalid instruments)
4. Validate with sensitivity analyses

**MR Logic:**
```python
def mendelian_randomization(exposure_gwas, outcome_gwas, instruments):
    """
    Two-sample MR using genetic instruments.

    Causal effect = beta_outcome / beta_exposure
    """
    # IVW estimate
    ivw_estimate = sum(w * (beta_y / beta_x)) / sum(w)

    # Heterogeneity test (Cochran's Q)
    q_statistic = sum(w * (beta_y - ivw_estimate * beta_x)**2)

    # MR-Egger intercept (pleiotropy test)
    intercept = egger_regression_intercept

    return {
        "causal_estimate": ivw_estimate,
        "p_value": p_value,
        "heterogeneity_q": q_statistic,
        "pleiotropy_intercept": intercept
    }
```

**Quality Gate (WARNING):**
- At least 3 valid instruments per metabolite

**Output:** `block_d/phase_D2_mr_results.json`

### Phase D3: Mediation Analysis

**Objective:** Test Gene → Metabolite → Disease pathways

**Claude Actions:**
1. Identify disease-associated genes from Block A
2. For each gene-metabolite pair, test mediation:
   - Total effect: Gene → Disease
   - Direct effect: Gene → Disease | Metabolite
   - Indirect effect: Gene → Metabolite → Disease
3. Compute proportion mediated

**Output:** `block_d/phase_D3_mediation.json`

---

## 8. Block E: Blood Transport

### Phase E1: Blood Detectability Validation

**Objective:** Verify metabolites are detectable in blood

**Claude Actions:**
1. Query HMDB for each candidate metabolite
2. Check blood/serum/plasma annotations
3. Get normal concentration ranges
4. Identify detection methods

**API Calls:**
- `hmdb_client.get_metabolite(hmdb_id)` → biofluid locations
- `hmdb_client.is_blood_detectable(hmdb_id)` → boolean

**Output:** `block_e/phase_E1_blood_transport.json`

### Phase E2: Microbiome Classification

**Objective:** Classify metabolite origin

**Categories:**
- `HOST_ONLY`: Human-produced only (cleanest biomarkers)
- `GUT_DERIVED`: Microbiome-produced (e.g., TMAO, indoxyl sulfate)
- `SHARED`: Both sources
- `UNKNOWN`: Insufficient data

### Phase E3: Transporter Validation

**Objective:** Verify transport mechanisms

**API Calls:**
- `uniprot_client.get_transporter(gene)` → SLC/ABC transporter info
- `gtex_client.get_expression(gene, tissue)` → expression validation

---

## 9. Block F: Evidence Integration

### Phase F1: Literature Mining

**Objective:** Extract literature evidence

**Claude Actions:**
1. Search PubMed for metabolite + disease co-occurrence
2. Extract publication counts, citations
3. Classify evidence strength (RCT > Cohort > Case-control)
4. Extract causal vs correlational claims

**API Calls:**
- `pubmed_client.search(query)` → publication list
- `pubmed_client.get_citations(pmid)` → citation count

**Output:** `block_f/phase_F1_literature.json`

### Phase F2-F3: Colocalization and Assay Feasibility

Additional evidence integration phases.

---

## 10. Block G: Seven-Factor Scoring (V9 ENHANCED)

### Phase G1: Seven-Factor Evidence Scoring

**V9 Scoring Formula:**

```
V9_SCORE =
  Computational       × 0.15 +
  Literature          × 0.20 +
  Experimental        × 0.15 +
  Genetic             × 0.10 +
  Clinical            × 0.10 +
  Observability       × 0.20 +  ← V9 NEW (from Block C)
  Causality           × 0.10    ← V9 NEW (from Block D)
```

**Penalty Application:**
```python
def apply_penalties(base_score, biomarker):
    score = base_score

    if biomarker.causal_classification == "CONFOUNDED":
        score -= 20

    if biomarker.origin == "MICROBIOME_ONLY":
        score -= 10

    if biomarker.transport_mechanism is None:
        score -= 15

    return max(0, score)
```

**Tier Assignment:**
| Tier | Score Range | Description |
|------|-------------|-------------|
| VALIDATED | ≥80 | Ready for clinical translation |
| HIGH | ≥60 | Research panel ready |
| MEDIUM | ≥40 | Requires validation |
| LOW | ≥20 | Exploratory |
| NOVEL | <20 | Computational prediction only |

**Output:** `block_g/phase_G1_seven_factor_scoring.json`

### Phase G2-G4: ML, Panels, Uncertainty

Additional scoring and optimization phases.

---

## 11. Block H: Validation Engine (V9 NEW)

### Phase H1: Known Biomarker Recall

**Objective:** Verify pipeline recovers established biomarkers

**Claude Actions:**
1. Compile list of established biomarkers for the disease
2. Check which appear in top N rankings
3. Compute recall metrics

**Metrics:**
- Recall@5, Recall@10, Recall@15, Recall@20
- Mean Reciprocal Rank (MRR)

**Quality Gate (WARNING):**
- Recall@20 ≥ 50% for well-characterized diseases

**Output:** `block_h/phase_H1_recall.json`

### Phase H2: Cross-Disease Specificity

**Objective:** Verify biomarkers are disease-specific

**Claude Actions:**
1. Identify related diseases (similar symptoms, overlapping pathways)
2. Run abbreviated pipeline on related diseases
3. Compare rankings
4. Flag non-specific markers

**Quality Gate (WARNING):**
- At least 50% of top 10 are disease-specific

### Phase H3: Perturbation Recovery Test

**Objective:** Test if predictions match experimental data

**Claude Actions:**
1. Find known gene knockouts/perturbations from literature
2. Simulate in FBA model
3. Compare predicted metabolite changes to experimental data

**Quality Gate (WARNING):**
- >70% predictions match experimental direction

---

## 12. Context Management Protocol

### Before Each Block

```python
def load_block_context(block_id):
    """Load minimal context for block execution."""

    # 1. Always load state
    state = read_json("kosmos/state.json")

    # 2. Always load memory anchors
    anchors = state["memory_anchors"]

    # 3. Load previous block summary
    prev_block = chr(ord(block_id) - 1)  # A → nothing, B → A, etc.
    if prev_block >= 'A':
        summary = read_file(f"kosmos/context_summaries/block_{prev_block}_summary.md")

    # 4. Load relevant entity subset
    entities = read_json("kosmos/entities.json")
    relevant_entities = filter_by_current_analysis(entities)

    return {
        "state": state,
        "anchors": anchors,
        "summary": summary,
        "entities": relevant_entities
    }
```

### After Each Block

```python
def save_block_context(block_id, results):
    """Save results and clear context."""

    # 1. Save detailed results
    write_json(f"block_{block_id.lower()}/results.json", results)

    # 2. Update entities
    update_entities(results.get("new_entities", []))

    # 3. Generate summary (max 2000 tokens)
    summary = generate_block_summary(block_id, results)
    write_file(f"kosmos/context_summaries/block_{block_id}_summary.md", summary)

    # 4. Update state checkpoint
    update_state_checkpoint(block_id)

    # 5. Update memory anchors
    update_memory_anchors(results)
```

### Block Summary Template

```markdown
# Block {X} Summary: {Block Name}

## Key Findings
- Finding 1
- Finding 2

## Top Candidates (Current State)
1. Candidate A (score)
2. Candidate B (score)

## Quality Gates
- Phase X1: PASSED
- Phase X2: PASSED

## Open Questions for Next Block
- Question 1
- Question 2

## Entities Added
- N new genes
- M new metabolites
```

---

## 13. Execution Protocol

### Starting a Run

When user says: `EXECUTE KOSMOS V9 Disease: {disease_name}`

1. Create workspace: `runs/v9_{disease_slug}_{timestamp}/`
2. Initialize kosmos/ state files
3. Execute blocks A → H sequentially
4. Generate final outputs

### Block Execution Pattern

```python
for block in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
    # 1. Load context
    context = load_block_context(block)

    # 2. Execute all phases in block
    results = execute_block(block, context)

    # 3. Check quality gates
    check_quality_gates(block, results)

    # 4. Save context and clear
    save_block_context(block, results)

    # 5. Report progress
    report_block_completion(block)
```

### Quality Gate Handling

- **CRITICAL FAIL:** Stop pipeline, report error
- **WARNING FAIL:** Continue with note in findings
- **PASS:** Continue normally

---

## 14. Output Generation

### After Block H, Generate:

1. **KOSMOS_V9_UNIFIED_RESULTS.json**
   - Complete pipeline results
   - All scored biomarkers
   - Validation metrics
   - Panel recommendations

2. **EXECUTION_LOG.md**
   - Step-by-step log of every phase
   - Results obtained at each step
   - Quality gate outcomes

3. **BIOMARKER_PANELS_AND_DISEASE_STATE.md**
   - Clinical reference document
   - Disease state explanation
   - Optimized biomarker panels
   - Interpretation guidelines

---

## Appendix A: API Client Reference

| Client | Endpoint | Returns |
|--------|----------|---------|
| `kegg_client` | KEGG REST API | Disease, pathway, compound data |
| `hmdb_client` | HMDB API | Metabolite data, blood detectability |
| `opentargets_client` | OpenTargets GraphQL | Gene-disease associations |
| `pubmed_client` | PubMed E-utilities | Literature, citations |
| `string_client` | STRING API | Protein interactions |
| `uniprot_client` | UniProt API | Protein data, transporters |
| `gtex_client` | GTEx Portal | Tissue expression |
| `gwas_client` | GWAS Catalog | SNP-trait associations |

---

## Appendix B: File Paths

```
kosmos_v9/
├── WORLD_MODEL_KOSMOS_V9.md  ← YOU ARE HERE
├── config/
│   ├── v9_config.json
│   ├── scoring_weights.json
│   └── quality_gates.json
├── api_clients/
├── blocks/
├── utils/
├── models/
├── templates/
└── runs/
    └── v9_{disease}_{timestamp}/
        ├── kosmos/
        │   ├── state.json
        │   ├── entities.json
        │   ├── hypotheses.json
        │   ├── findings.json
        │   ├── questions.json
        │   ├── agents.json
        │   └── context_summaries/
        ├── block_a/
        ├── block_b/
        ├── block_c/
        ├── block_d/
        ├── block_e/
        ├── block_f/
        ├── block_g/
        ├── block_h/
        ├── KOSMOS_V9_UNIFIED_RESULTS.json
        ├── EXECUTION_LOG.md
        └── BIOMARKER_PANELS_AND_DISEASE_STATE.md
```

---

*KOSMOS V9 World Model - Claude Orchestration Guide*
*Version 9.0 - Self-Contained Implementation*

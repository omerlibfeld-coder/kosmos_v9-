"""
KOSMOS V9 - Block D: Causal Inference (V9 CORE INNOVATION)
==========================================================

Causal structure learning and Mendelian Randomization.

Phases:
- D1: Causal Network Discovery (PC Algorithm)
- D2: Mendelian Randomization
- D3: Mediation Analysis

Quality Gates:
- D1_QG: dag_acyclic = True (CRITICAL)
- D2_QG: instrument_count >= 3 (WARNING)
"""

import json
import logging
from typing import Dict, List, Any, Optional, Set, Tuple
from pathlib import Path
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.causal_analyzer import CausalAnalyzer
from api_clients.gwas_client import GWASClient


logger = logging.getLogger(__name__)


class BlockDCausalInference:
    """
    Block D: Causal Inference

    V9 Core Innovation: Distinguishes causal biomarkers (actionable)
    from effect biomarkers (for monitoring only).
    """

    def __init__(self, run_dir: Path, disease_name: str,
                 block_a_results: Dict, block_b_results: Dict,
                 block_c_results: Dict):
        self.run_dir = run_dir
        self.disease_name = disease_name
        self.block_a = block_a_results
        self.block_b = block_b_results
        self.block_c = block_c_results
        self.block_dir = run_dir / "block_d"
        self.block_dir.mkdir(exist_ok=True)

        # Initialize analyzers
        self.causal_analyzer = CausalAnalyzer()
        self.gwas = GWASClient()

        # Results
        self.causal_classifications: Dict[str, str] = {}
        self.mr_results: List[Dict] = []
        self.quality_gates: Dict[str, Dict] = {}

    def execute(self) -> Dict[str, Any]:
        """Execute all Block D phases."""
        logger.info(f"=== BLOCK D: Causal Inference for {self.disease_name} ===")

        # Phase D1: Causal Network Discovery
        d1_result = self.phase_D1_causal_discovery()

        # Phase D2: Mendelian Randomization
        d2_result = self.phase_D2_mendelian_randomization()

        # Phase D3: Mediation Analysis
        d3_result = self.phase_D3_mediation_analysis()

        # Compile results
        block_result = {
            "block": "D",
            "name": "Causal Inference",
            "disease": self.disease_name,
            "timestamp": datetime.now().isoformat(),
            "phases": {
                "D1": d1_result,
                "D2": d2_result,
                "D3": d3_result
            },
            "quality_gates": self.quality_gates,
            "summary": self._generate_summary()
        }

        self._save_results(block_result)
        return block_result

    def phase_D1_causal_discovery(self) -> Dict[str, Any]:
        """
        Phase D1: Causal Network Discovery

        Uses PC algorithm for causal structure learning.
        Classifies each metabolite as:
        - CAUSAL: Metabolite causes disease (actionable target)
        - EFFECT: Disease causes metabolite change (monitoring marker)
        - BIDIRECTIONAL: Both directions (complex relationship)
        - CONFOUNDED: Hidden confounder present
        - INDEPENDENT: No causal relationship detected
        """
        logger.info("Phase D1: Causal Network Discovery (PC Algorithm)")

        # Get candidate metabolites from Block B/C
        metabolites = self.block_b.get("phases", {}).get("B5", {}).get("metabolites", [])
        sensor_nodes = self.block_c.get("phases", {}).get("C2", {}).get("sensor_nodes", [])

        # Combine candidates
        candidates = set()
        for met in metabolites:
            name = met.get("name", "") if isinstance(met, dict) else str(met)
            if name:
                candidates.add(name)
        candidates.update(sensor_nodes)

        # Run PC algorithm for causal discovery
        causal_result = self.causal_analyzer.run_pc_algorithm(
            list(candidates),
            disease=self.disease_name
        )

        # Classify each metabolite
        classifications = {
            "CAUSAL": [],
            "EFFECT": [],
            "BIDIRECTIONAL": [],
            "CONFOUNDED": [],
            "INDEPENDENT": []
        }

        for metabolite in candidates:
            classification = self.causal_analyzer.classify_metabolite(
                metabolite,
                causal_result.get("dag", {}),
                disease=self.disease_name
            )
            self.causal_classifications[metabolite] = classification
            classifications[classification].append(metabolite)

        # Check DAG is acyclic
        is_acyclic = causal_result.get("is_acyclic", True)

        # Quality Gate D1
        self.quality_gates["D1"] = {
            "criterion": "dag_acyclic",
            "value": is_acyclic,
            "threshold": True,
            "passed": is_acyclic,
            "severity": "CRITICAL"
        }

        result = {
            "phase": "D1",
            "name": "Causal Network Discovery",
            "method": "PC Algorithm (constraint-based)",
            "candidates_analyzed": len(candidates),
            "classifications": {
                k: {"count": len(v), "examples": v[:5]}
                for k, v in classifications.items()
            },
            "dag_acyclic": is_acyclic,
            "causal_edges": causal_result.get("edge_count", 0),
            "quality_gate": self.quality_gates["D1"]
        }

        with open(self.block_dir / "D1_causal_discovery.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_D2_mendelian_randomization(self) -> Dict[str, Any]:
        """
        Phase D2: Mendelian Randomization

        Uses genetic instruments (SNPs) to establish causality:
        Gene → Metabolite → Disease

        If genetic variant affecting metabolite also affects disease,
        suggests causal pathway.
        """
        logger.info("Phase D2: Mendelian Randomization")

        # Get GWAS data for disease
        disease_gwas = self.gwas.search_disease(self.disease_name)

        # Get causal candidates from D1
        causal_candidates = [
            m for m, c in self.causal_classifications.items()
            if c in ["CAUSAL", "BIDIRECTIONAL"]
        ]

        # Run MR for each causal candidate
        mr_results = []
        valid_instruments = 0

        for metabolite in causal_candidates[:10]:
            # Search for GWAS hits associated with this metabolite
            metabolite_gwas = self.gwas.search_trait(metabolite)

            # Run two-sample MR
            mr_result = self.causal_analyzer.run_mendelian_randomization(
                exposure=metabolite,
                outcome=self.disease_name,
                exposure_gwas=metabolite_gwas,
                outcome_gwas=disease_gwas
            )

            if mr_result.get("instruments", 0) >= 3:
                valid_instruments += mr_result["instruments"]
                mr_results.append({
                    "metabolite": metabolite,
                    "instruments": mr_result["instruments"],
                    "ivw_estimate": mr_result.get("ivw_estimate", 0.0),
                    "ivw_pvalue": mr_result.get("ivw_pvalue", 1.0),
                    "egger_intercept": mr_result.get("egger_intercept", 0.0),
                    "heterogeneity_pvalue": mr_result.get("heterogeneity_pvalue", 1.0),
                    "causal_evidence": mr_result.get("causal_evidence", "Insufficient")
                })

        self.mr_results = mr_results

        # Quality Gate D2
        self.quality_gates["D2"] = {
            "criterion": "instrument_count",
            "value": valid_instruments,
            "threshold": 3,
            "passed": valid_instruments >= 3,
            "severity": "WARNING"
        }

        result = {
            "phase": "D2",
            "name": "Mendelian Randomization",
            "method": "Two-sample MR with IVW and Egger",
            "candidates_tested": len(causal_candidates),
            "mr_results": mr_results,
            "total_instruments": valid_instruments,
            "significant_causal": len([r for r in mr_results if r["ivw_pvalue"] < 0.05]),
            "quality_gate": self.quality_gates["D2"]
        }

        with open(self.block_dir / "D2_mendelian_randomization.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_D3_mediation_analysis(self) -> Dict[str, Any]:
        """
        Phase D3: Mediation Analysis

        Analyzes Gene → Metabolite → Disease pathways to understand
        how genetic variants affect disease through metabolites.
        """
        logger.info("Phase D3: Mediation Analysis")

        # Get genes from Block A
        genes = self.block_a.get("phases", {}).get("A2", {}).get("genes", [])[:20]

        # Get causal metabolites from D1
        causal_metabolites = [
            m for m, c in self.causal_classifications.items()
            if c == "CAUSAL"
        ][:10]

        # Analyze mediation paths
        mediation_results = []

        for gene in genes[:10]:
            gene_symbol = gene.get("symbol", "") if isinstance(gene, dict) else str(gene)
            if not gene_symbol:
                continue

            for metabolite in causal_metabolites[:5]:
                mediation = self.causal_analyzer.analyze_mediation(
                    gene=gene_symbol,
                    metabolite=metabolite,
                    disease=self.disease_name
                )

                if mediation.get("mediation_effect", 0) > 0:
                    mediation_results.append({
                        "gene": gene_symbol,
                        "metabolite": metabolite,
                        "direct_effect": mediation.get("direct_effect", 0),
                        "indirect_effect": mediation.get("indirect_effect", 0),
                        "total_effect": mediation.get("total_effect", 0),
                        "proportion_mediated": mediation.get("proportion_mediated", 0)
                    })

        # Sort by proportion mediated
        mediation_results.sort(
            key=lambda x: x["proportion_mediated"],
            reverse=True
        )

        result = {
            "phase": "D3",
            "name": "Mediation Analysis",
            "paths_analyzed": len(mediation_results),
            "top_mediators": mediation_results[:10],
            "interpretation": self._interpret_mediation(mediation_results)
        }

        with open(self.block_dir / "D3_mediation.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def _interpret_mediation(self, results: List[Dict]) -> str:
        """Generate interpretation of mediation results."""
        if not results:
            return "No significant mediation paths identified"

        top = results[0]
        return (
            f"Top mediation path: {top['gene']} → {top['metabolite']} → {self.disease_name} "
            f"({top['proportion_mediated']:.0%} of genetic effect mediated)"
        )

    def _generate_summary(self) -> str:
        """Generate block summary."""
        qg_status = "PASSED" if all(
            qg["passed"] for qg in self.quality_gates.values()
        ) else "WARNING"

        class_counts = {}
        for cls in self.causal_classifications.values():
            class_counts[cls] = class_counts.get(cls, 0) + 1

        return f"""
BLOCK D SUMMARY - Causal Inference (V9 CORE)
============================================
Disease: {self.disease_name}
Metabolites classified: {len(self.causal_classifications)}
CAUSAL (actionable): {class_counts.get('CAUSAL', 0)}
EFFECT (monitoring): {class_counts.get('EFFECT', 0)}
BIDIRECTIONAL: {class_counts.get('BIDIRECTIONAL', 0)}
CONFOUNDED: {class_counts.get('CONFOUNDED', 0)}
MR significant: {len([r for r in self.mr_results if r.get('ivw_pvalue', 1) < 0.05])}
Quality Gates: {qg_status}

V9 KEY INSIGHT: Causal classification enables actionable biomarkers
(intervention targets) vs monitoring-only markers.
"""

    def _save_results(self, results: Dict):
        """Save block results."""
        with open(self.block_dir / "block_d_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)

        with open(self.block_dir / "block_d_summary.md", "w") as f:
            f.write(results["summary"])


def execute_block_d(run_dir: Path, disease_name: str,
                   block_a_results: Dict, block_b_results: Dict,
                   block_c_results: Dict) -> Dict[str, Any]:
    """Execute Block D and return results."""
    block = BlockDCausalInference(
        run_dir, disease_name, block_a_results, block_b_results, block_c_results
    )
    return block.execute()

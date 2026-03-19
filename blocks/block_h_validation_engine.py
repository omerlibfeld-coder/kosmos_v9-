"""
KOSMOS V9 - Block H: Validation Engine (V9 NEW)
================================================

Pipeline validation and quality assessment.

Phases:
- H1: Known Biomarker Recall
- H2: Cross-Disease Specificity
- H3: Summary Report Generation

Quality Gates:
- H1_QG: recall_at_20 >= 50% (WARNING)
- H2_QG: cross_disease_specificity >= 70% (WARNING)
"""

import json
import logging
from typing import Dict, List, Any, Optional, Set
from pathlib import Path
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))


logger = logging.getLogger(__name__)


# Known biomarkers for validation (reference sets)
KNOWN_BIOMARKERS = {
    "parkinson": [
        "dopamine", "alpha-synuclein", "DJ-1", "uric acid",
        "homovanillic acid", "neurofilament light chain", "GFAP",
        "8-hydroxydeoxyguanosine", "glutathione", "coenzyme Q10"
    ],
    "alzheimer": [
        "amyloid beta 42", "tau", "phospho-tau", "neurofilament light chain",
        "YKL-40", "GFAP", "neurogranin", "VILIP-1", "SNAP-25"
    ],
    "diabetes": [
        "glucose", "HbA1c", "insulin", "C-peptide", "adiponectin",
        "leptin", "GLP-1", "fructosamine", "1,5-anhydroglucitol"
    ],
    "chronic kidney disease": [
        "creatinine", "cystatin C", "NGAL", "KIM-1", "urea",
        "FGF-23", "klotho", "UACR", "beta-2 microglobulin", "uromodulin"
    ],
    "ckd": [
        "creatinine", "cystatin C", "NGAL", "KIM-1", "urea",
        "FGF-23", "klotho", "UACR", "beta-2 microglobulin", "uromodulin"
    ],
    "nafld": [
        "ALT", "AST", "GGT", "cytokeratin-18", "FGF-21",
        "adiponectin", "PNPLA3", "ELF score", "FIB-4"
    ],
    "heart failure": [
        "BNP", "NT-proBNP", "troponin", "galectin-3", "ST2",
        "GDF-15", "copeptin", "MR-proANP", "sST2"
    ]
}


class BlockHValidationEngine:
    """
    Block H: Validation Engine

    V9 New Block: Validates pipeline results against known biomarkers
    and assesses cross-disease specificity.
    """

    def __init__(self, run_dir: Path, disease_name: str,
                 block_g_results: Dict, all_block_results: Dict):
        self.run_dir = run_dir
        self.disease_name = disease_name
        self.block_g = block_g_results
        self.all_results = all_block_results
        self.block_dir = run_dir / "block_h"
        self.block_dir.mkdir(exist_ok=True)

        # Results
        self.recall_metrics: Dict[str, float] = {}
        self.specificity_metrics: Dict[str, float] = {}
        self.quality_gates: Dict[str, Dict] = {}

    def execute(self) -> Dict[str, Any]:
        """Execute all Block H phases."""
        logger.info(f"=== BLOCK H: Validation Engine for {self.disease_name} ===")

        # Phase H1: Known Biomarker Recall
        h1_result = self.phase_H1_known_biomarker_recall()

        # Phase H2: Cross-Disease Specificity
        h2_result = self.phase_H2_cross_disease_specificity()

        # Phase H3: Summary Report Generation
        h3_result = self.phase_H3_summary_report()

        # Compile results
        block_result = {
            "block": "H",
            "name": "Validation Engine",
            "disease": self.disease_name,
            "timestamp": datetime.now().isoformat(),
            "phases": {
                "H1": h1_result,
                "H2": h2_result,
                "H3": h3_result
            },
            "quality_gates": self.quality_gates,
            "summary": self._generate_summary()
        }

        self._save_results(block_result)
        return block_result

    def phase_H1_known_biomarker_recall(self) -> Dict[str, Any]:
        """
        Phase H1: Known Biomarker Recall

        Calculates recall@k metrics comparing pipeline output
        to known validated biomarkers.
        """
        logger.info("Phase H1: Known Biomarker Recall")

        # Get known biomarkers for this disease
        disease_lower = self.disease_name.lower()
        known_set = set()
        for key, biomarkers in KNOWN_BIOMARKERS.items():
            if key in disease_lower or disease_lower in key:
                known_set.update(b.lower() for b in biomarkers)

        # Get pipeline ranked biomarkers
        ranked = self.block_g.get("phases", {}).get("G3", {}).get("final_ranking", [])
        ranked_names = [r.get("biomarker", "").lower() for r in ranked]

        # Calculate recall@k
        recall_at_k = {}
        for k in [5, 10, 15, 20]:
            top_k = set(ranked_names[:k])
            if known_set:
                recall = len(top_k & known_set) / len(known_set)
            else:
                recall = 0.0
            recall_at_k[k] = recall

        # Calculate Mean Reciprocal Rank (MRR)
        mrr = 0.0
        for known in known_set:
            if known in ranked_names:
                rank = ranked_names.index(known) + 1
                mrr += 1.0 / rank
        if known_set:
            mrr /= len(known_set)

        self.recall_metrics = {
            "recall_at_5": recall_at_k.get(5, 0),
            "recall_at_10": recall_at_k.get(10, 0),
            "recall_at_15": recall_at_k.get(15, 0),
            "recall_at_20": recall_at_k.get(20, 0),
            "mrr": mrr
        }

        # Identify found and missed known biomarkers
        found = [r for r in ranked[:20] if r.get("biomarker", "").lower() in known_set]
        missed = [k for k in known_set if k not in ranked_names[:20]]

        # Quality Gate H1
        recall_20 = recall_at_k.get(20, 0)
        self.quality_gates["H1"] = {
            "criterion": "recall_at_20",
            "value": recall_20,
            "threshold": 0.50,
            "passed": recall_20 >= 0.50 or len(known_set) == 0,
            "severity": "WARNING"
        }

        result = {
            "phase": "H1",
            "name": "Known Biomarker Recall",
            "known_biomarkers": list(known_set),
            "known_count": len(known_set),
            "recall_metrics": self.recall_metrics,
            "found_in_top_20": [f["biomarker"] for f in found],
            "missed": missed[:10],
            "quality_gate": self.quality_gates["H1"]
        }

        with open(self.block_dir / "H1_recall.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_H2_cross_disease_specificity(self) -> Dict[str, Any]:
        """
        Phase H2: Cross-Disease Specificity

        Checks if biomarkers are specific to the target disease
        or are generic markers appearing in many diseases.
        """
        logger.info("Phase H2: Cross-Disease Specificity")

        # Get pipeline biomarkers
        ranked = self.block_g.get("phases", {}).get("G3", {}).get("final_ranking", [])
        ranked_names = [r.get("biomarker", "").lower() for r in ranked[:20]]

        # Check overlap with other diseases
        other_disease_overlap = {}
        for disease, biomarkers in KNOWN_BIOMARKERS.items():
            if disease.lower() not in self.disease_name.lower():
                overlap = set(ranked_names) & set(b.lower() for b in biomarkers)
                if overlap:
                    other_disease_overlap[disease] = list(overlap)

        # Calculate specificity
        total_biomarkers = len(ranked_names)
        non_specific = set()
        for overlap_list in other_disease_overlap.values():
            non_specific.update(overlap_list)

        specificity = 1.0 - (len(non_specific) / max(1, total_biomarkers))

        self.specificity_metrics = {
            "specificity": specificity,
            "non_specific_count": len(non_specific),
            "disease_overlaps": len(other_disease_overlap)
        }

        # Quality Gate H2
        self.quality_gates["H2"] = {
            "criterion": "cross_disease_specificity",
            "value": specificity,
            "threshold": 0.70,
            "passed": specificity >= 0.70,
            "severity": "WARNING"
        }

        result = {
            "phase": "H2",
            "name": "Cross-Disease Specificity",
            "specificity": specificity,
            "non_specific_markers": list(non_specific),
            "disease_overlaps": other_disease_overlap,
            "interpretation": self._interpret_specificity(specificity),
            "quality_gate": self.quality_gates["H2"]
        }

        with open(self.block_dir / "H2_specificity.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_H3_summary_report(self) -> Dict[str, Any]:
        """
        Phase H3: Summary Report Generation

        Generate comprehensive validation summary.
        """
        logger.info("Phase H3: Summary Report Generation")

        # Collect all quality gates
        all_qg = {}
        for block_name, block_result in self.all_results.items():
            if isinstance(block_result, dict):
                block_qg = block_result.get("quality_gates", {})
                all_qg.update({f"{block_name}_{k}": v for k, v in block_qg.items()})
        all_qg.update(self.quality_gates)

        # Calculate summary statistics
        passed = sum(1 for qg in all_qg.values() if qg.get("passed", False))
        warned = sum(1 for qg in all_qg.values() if not qg.get("passed", False) and qg.get("severity") == "WARNING")
        failed = sum(1 for qg in all_qg.values() if not qg.get("passed", False) and qg.get("severity") == "CRITICAL")

        # Get key metrics
        ranked = self.block_g.get("phases", {}).get("G3", {}).get("final_ranking", [])
        tier_dist = self.block_g.get("phases", {}).get("G1", {}).get("tier_distribution", {})

        summary_stats = {
            "total_quality_gates": len(all_qg),
            "passed": passed,
            "warnings": warned,
            "critical_failures": failed,
            "total_biomarkers_ranked": len(ranked),
            "validated_tier": tier_dist.get("VALIDATED", 0),
            "high_tier": tier_dist.get("HIGH", 0),
            "recall_at_20": self.recall_metrics.get("recall_at_20", 0),
            "specificity": self.specificity_metrics.get("specificity", 0),
            "pipeline_status": "PASSED" if failed == 0 else "FAILED"
        }

        result = {
            "phase": "H3",
            "name": "Summary Report Generation",
            "summary_statistics": summary_stats,
            "quality_gate_details": all_qg,
            "recommendations": self._generate_recommendations(summary_stats, all_qg)
        }

        with open(self.block_dir / "H3_summary.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def _interpret_specificity(self, specificity: float) -> str:
        """Generate interpretation of specificity."""
        if specificity >= 0.90:
            return "Highly disease-specific panel"
        elif specificity >= 0.70:
            return "Moderately specific panel with some shared markers"
        elif specificity >= 0.50:
            return "Panel contains several non-specific markers"
        else:
            return "Low specificity - many markers shared with other diseases"

    def _generate_recommendations(self, stats: Dict, qg: Dict) -> List[str]:
        """Generate recommendations based on validation results."""
        recommendations = []

        if stats["critical_failures"] > 0:
            recommendations.append("CRITICAL: Address failed quality gates before clinical use")

        if stats["recall_at_20"] < 0.50:
            recommendations.append("Consider expanding candidate discovery to capture more known biomarkers")

        if stats["specificity"] < 0.70:
            recommendations.append("Panel may benefit from removing non-specific markers")

        if stats["validated_tier"] < 3:
            recommendations.append("Limited validated biomarkers - additional clinical validation recommended")

        if not recommendations:
            recommendations.append("Pipeline results meet quality thresholds - proceed with validation studies")

        return recommendations

    def _generate_summary(self) -> str:
        """Generate block summary."""
        qg_status = "PASSED" if all(
            qg["passed"] for qg in self.quality_gates.values()
        ) else "WARNING"

        return f"""
BLOCK H SUMMARY - Validation Engine (V9 NEW)
============================================
Disease: {self.disease_name}

Recall Metrics:
- Recall@5: {self.recall_metrics.get('recall_at_5', 0):.0%}
- Recall@10: {self.recall_metrics.get('recall_at_10', 0):.0%}
- Recall@15: {self.recall_metrics.get('recall_at_15', 0):.0%}
- Recall@20: {self.recall_metrics.get('recall_at_20', 0):.0%}
- MRR: {self.recall_metrics.get('mrr', 0):.3f}

Specificity: {self.specificity_metrics.get('specificity', 0):.0%}

Quality Gates: {qg_status}
"""

    def _save_results(self, results: Dict):
        """Save block results."""
        with open(self.block_dir / "block_h_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)

        with open(self.block_dir / "block_h_summary.md", "w") as f:
            f.write(results["summary"])


def execute_block_h(run_dir: Path, disease_name: str,
                   block_g_results: Dict, all_block_results: Dict) -> Dict[str, Any]:
    """Execute Block H and return results."""
    block = BlockHValidationEngine(
        run_dir, disease_name, block_g_results, all_block_results
    )
    return block.execute()

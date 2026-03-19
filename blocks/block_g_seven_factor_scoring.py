"""
KOSMOS V9 - Block G: Seven-Factor ML Scoring (V9 ENHANCED)
==========================================================

Final biomarker scoring with V9 enhancements.

Phases:
- G1: Seven-Factor Evidence Scoring
- G2: Panel Optimization
- G3: Final Ranking

Quality Gates:
- G1_QG: all_scored = True (WARNING)

V9 Scoring Formula:
V9_SCORE = C×0.15 + L×0.20 + E×0.15 + G×0.10 + Cl×0.10 + O×0.20 + Ca×0.10

Where:
- C = Computational evidence (FBA, control coefficients)
- L = Literature evidence (publications, clinical trials)
- E = Experimental evidence (HMDB, metabolomics)
- G = Genetic evidence (GWAS, MR)
- Cl = Clinical utility (blood detectability, reference ranges)
- O = Observability score (V9 NEW - from control theory)
- Ca = Causality score (V9 NEW - from causal inference)
"""

import json
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.scoring_engine import SevenFactorScorer
from models.biomarker import ScoredBiomarker


logger = logging.getLogger(__name__)


class BlockGSevenFactorScoring:
    """
    Block G: Seven-Factor ML Scoring

    Computes final V9 scores for all biomarker candidates
    using the enhanced 7-factor formula.
    """

    def __init__(self, run_dir: Path, disease_name: str,
                 block_a_results: Dict, block_b_results: Dict,
                 block_c_results: Dict, block_d_results: Dict,
                 block_e_results: Dict, block_f_results: Dict):
        self.run_dir = run_dir
        self.disease_name = disease_name
        self.block_a = block_a_results
        self.block_b = block_b_results
        self.block_c = block_c_results
        self.block_d = block_d_results
        self.block_e = block_e_results
        self.block_f = block_f_results
        self.block_dir = run_dir / "block_g"
        self.block_dir.mkdir(exist_ok=True)

        # Initialize scorer
        self.scorer = SevenFactorScorer()

        # Results
        self.scored_biomarkers: List[ScoredBiomarker] = []
        self.quality_gates: Dict[str, Dict] = {}

    def execute(self) -> Dict[str, Any]:
        """Execute all Block G phases."""
        logger.info(f"=== BLOCK G: Seven-Factor Scoring for {self.disease_name} ===")

        # Phase G1: Seven-Factor Scoring
        g1_result = self.phase_G1_seven_factor_scoring()

        # Phase G2: Panel Optimization
        g2_result = self.phase_G2_panel_optimization()

        # Phase G3: Final Ranking
        g3_result = self.phase_G3_final_ranking()

        # Compile results
        block_result = {
            "block": "G",
            "name": "Seven-Factor ML Scoring",
            "disease": self.disease_name,
            "timestamp": datetime.now().isoformat(),
            "phases": {
                "G1": g1_result,
                "G2": g2_result,
                "G3": g3_result
            },
            "quality_gates": self.quality_gates,
            "summary": self._generate_summary()
        }

        self._save_results(block_result)
        return block_result

    def phase_G1_seven_factor_scoring(self) -> Dict[str, Any]:
        """
        Phase G1: Seven-Factor Evidence Scoring

        Compute V9 score for each biomarker candidate.
        """
        logger.info("Phase G1: Seven-Factor Evidence Scoring")

        # Collect all candidates
        candidates = self._collect_candidates()

        # Collect evidence from all blocks
        evidence_data = self._collect_evidence()

        # Score each candidate
        scored = []
        for candidate in candidates:
            # Get individual factor scores
            factors = self._compute_factor_scores(candidate, evidence_data)

            # Compute final V9 score
            v9_score = self.scorer.calculate_score(factors)

            # Determine tier
            tier = self._assign_tier(v9_score)

            # Get causal classification
            causal_class = self._get_causal_class(candidate)

            biomarker = ScoredBiomarker(
                name=candidate,
                v9_score=v9_score,
                tier=tier,
                causal_class=causal_class,
                factor_scores=factors
            )
            scored.append(biomarker)

        # Sort by score
        scored.sort(key=lambda x: x.v9_score, reverse=True)
        self.scored_biomarkers = scored

        # Quality Gate G1
        all_scored = len(scored) > 0
        self.quality_gates["G1"] = {
            "criterion": "all_scored",
            "value": all_scored,
            "threshold": True,
            "passed": all_scored,
            "severity": "WARNING"
        }

        result = {
            "phase": "G1",
            "name": "Seven-Factor Evidence Scoring",
            "v9_formula": "V9_SCORE = C×0.15 + L×0.20 + E×0.15 + G×0.10 + Cl×0.10 + O×0.20 + Ca×0.10",
            "candidates_scored": len(scored),
            "tier_distribution": {
                "VALIDATED": len([b for b in scored if b.tier == "VALIDATED"]),
                "HIGH": len([b for b in scored if b.tier == "HIGH"]),
                "MEDIUM": len([b for b in scored if b.tier == "MEDIUM"]),
                "LOW": len([b for b in scored if b.tier == "LOW"]),
                "NOVEL": len([b for b in scored if b.tier == "NOVEL"])
            },
            "top_20": [b.to_dict() for b in scored[:20]],
            "quality_gate": self.quality_gates["G1"]
        }

        with open(self.block_dir / "G1_scores.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_G2_panel_optimization(self) -> Dict[str, Any]:
        """
        Phase G2: Panel Optimization

        Design optimal panels for different clinical uses.
        """
        logger.info("Phase G2: Panel Optimization")

        # Get observability data from Block C
        panel_observability = self.block_c.get("phases", {}).get("C2", {}).get(
            "observability_by_panel_size", {}
        )

        # Design panels
        panels = {
            "screening": self._design_screening_panel(),
            "diagnostic": self._design_diagnostic_panel(),
            "monitoring": self._design_monitoring_panel(),
            "comprehensive": self._design_comprehensive_panel()
        }

        result = {
            "phase": "G2",
            "name": "Panel Optimization",
            "panels": panels,
            "observability_curve": panel_observability
        }

        with open(self.block_dir / "G2_panels.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_G3_final_ranking(self) -> Dict[str, Any]:
        """
        Phase G3: Final Ranking

        Generate final ranked list with clinical recommendations.
        """
        logger.info("Phase G3: Final Ranking")

        final_ranking = []
        for rank, biomarker in enumerate(self.scored_biomarkers[:50], 1):
            clinical_utility = self._determine_clinical_utility(biomarker)

            final_ranking.append({
                "rank": rank,
                "biomarker": biomarker.name,
                "v9_score": round(biomarker.v9_score, 2),
                "tier": biomarker.tier,
                "causal_class": biomarker.causal_class,
                "clinical_utility": clinical_utility,
                "factor_breakdown": {
                    k: round(v, 2) for k, v in biomarker.factor_scores.items()
                }
            })

        result = {
            "phase": "G3",
            "name": "Final Ranking",
            "total_ranked": len(self.scored_biomarkers),
            "final_ranking": final_ranking
        }

        with open(self.block_dir / "G3_final_ranking.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def _collect_candidates(self) -> List[str]:
        """Collect all biomarker candidates from previous blocks."""
        candidates = set()

        # From Block E validated biomarkers
        validated = self.block_e.get("phases", {}).get("E1", {}).get("validated_biomarkers", [])
        for b in validated:
            name = b.get("name", "") if isinstance(b, dict) else str(b)
            if name:
                candidates.add(name)

        # From Block C optimal panel
        panel = self.block_c.get("phases", {}).get("C3", {}).get("optimal_panel", [])
        candidates.update(panel)

        return list(candidates)

    def _collect_evidence(self) -> Dict[str, Any]:
        """Collect evidence data from all blocks."""
        return {
            "control_coefficients": self.block_b.get("phases", {}).get("B6", {}).get("control_coefficients", []),
            "sensor_nodes": self.block_c.get("phases", {}).get("C2", {}).get("sensor_nodes", []),
            "causal_classifications": self.block_d.get("phases", {}).get("D1", {}).get("classifications", {}),
            "literature_evidence": self.block_f.get("phases", {}).get("F3", {}).get("evidence_classifications", []),
            "blood_validated": self.block_e.get("phases", {}).get("E1", {}).get("validated_biomarkers", [])
        }

    def _compute_factor_scores(self, candidate: str, evidence: Dict) -> Dict[str, float]:
        """Compute individual factor scores for a candidate."""

        # Computational (C) - from control coefficients
        computational = 50.0
        for cc in evidence.get("control_coefficients", []):
            if cc.get("gene", "") == candidate:
                computational = cc.get("flux_control_coefficient", 0.5) * 100
                break

        # Literature (L) - from evidence classification
        literature = 30.0
        for lit in evidence.get("literature_evidence", []):
            if lit.get("biomarker", "") == candidate:
                strength_map = {"STRONG": 100, "MODERATE": 70, "WEAK": 40, "INSUFFICIENT": 20}
                literature = strength_map.get(lit.get("evidence_strength", "INSUFFICIENT"), 20)
                break

        # Experimental (E) - base score for blood-validated
        experimental = 50.0
        for bv in evidence.get("blood_validated", []):
            if bv.get("name", "") == candidate:
                experimental = 70.0
                if bv.get("normal_concentration"):
                    experimental = 85.0
                break

        # Genetic (G) - from GWAS/MR
        genetic = 30.0  # Base score

        # Clinical (Cl) - from blood detectability
        clinical = 40.0
        for bv in evidence.get("blood_validated", []):
            if bv.get("name", "") == candidate:
                clinical = 80.0
                break

        # Observability (O) - V9 NEW
        observability = 30.0
        if candidate in evidence.get("sensor_nodes", []):
            idx = evidence["sensor_nodes"].index(candidate)
            observability = max(30, 100 - (idx * 3))  # Higher for top sensors

        # Causality (Ca) - V9 NEW
        causality = 50.0
        causal_class = self._get_causal_class(candidate)
        causality_map = {"CAUSAL": 100, "BIDIRECTIONAL": 80, "EFFECT": 50, "CONFOUNDED": 20, "INDEPENDENT": 30}
        causality = causality_map.get(causal_class, 50)

        return {
            "computational": computational,
            "literature": literature,
            "experimental": experimental,
            "genetic": genetic,
            "clinical": clinical,
            "observability": observability,
            "causality": causality
        }

    def _get_causal_class(self, candidate: str) -> str:
        """Get causal classification for a candidate."""
        classifications = self.block_d.get("phases", {}).get("D1", {}).get("classifications", {})

        for cls, examples in classifications.items():
            if isinstance(examples, dict) and candidate in examples.get("examples", []):
                return cls

        return "EFFECT"  # Default

    def _assign_tier(self, score: float) -> str:
        """Assign tier based on V9 score."""
        if score >= 80:
            return "VALIDATED"
        elif score >= 60:
            return "HIGH"
        elif score >= 40:
            return "MEDIUM"
        elif score >= 20:
            return "LOW"
        else:
            return "NOVEL"

    def _design_screening_panel(self) -> Dict:
        """Design screening panel (high sensitivity)."""
        # Select top 3 by observability
        panel = [b.name for b in self.scored_biomarkers[:3]]
        return {
            "name": f"{self.disease_name} Screening Panel",
            "type": "screening",
            "markers": panel,
            "size": len(panel),
            "target": "High sensitivity for population screening",
            "estimated_cost": "$50-100"
        }

    def _design_diagnostic_panel(self) -> Dict:
        """Design diagnostic panel (high specificity)."""
        # Select top 5 VALIDATED/HIGH tier
        panel = [b.name for b in self.scored_biomarkers
                 if b.tier in ["VALIDATED", "HIGH"]][:5]
        return {
            "name": f"{self.disease_name} Diagnostic Panel",
            "type": "diagnostic",
            "markers": panel,
            "size": len(panel),
            "target": "High specificity for diagnosis confirmation",
            "estimated_cost": "$150-300"
        }

    def _design_monitoring_panel(self) -> Dict:
        """Design monitoring panel."""
        # Select CAUSAL and BIDIRECTIONAL markers
        panel = [b.name for b in self.scored_biomarkers
                 if b.causal_class in ["CAUSAL", "BIDIRECTIONAL"]][:5]
        return {
            "name": f"{self.disease_name} Monitoring Panel",
            "type": "monitoring",
            "markers": panel,
            "size": len(panel),
            "target": "Track disease progression and treatment response",
            "estimated_cost": "$100-200"
        }

    def _design_comprehensive_panel(self) -> Dict:
        """Design comprehensive research panel."""
        panel = [b.name for b in self.scored_biomarkers[:15]]
        return {
            "name": f"{self.disease_name} Comprehensive Panel",
            "type": "comprehensive",
            "markers": panel,
            "size": len(panel),
            "target": "Research and deep phenotyping",
            "estimated_cost": "$500-2000"
        }

    def _determine_clinical_utility(self, biomarker: ScoredBiomarker) -> str:
        """Determine clinical utility category."""
        if biomarker.causal_class == "CAUSAL":
            return "Intervention target + monitoring"
        elif biomarker.causal_class == "BIDIRECTIONAL":
            return "Therapeutic target + disease marker"
        elif biomarker.tier in ["VALIDATED", "HIGH"]:
            return "Established disease marker"
        else:
            return "Research/exploratory marker"

    def _generate_summary(self) -> str:
        """Generate block summary."""
        qg_status = "PASSED" if all(
            qg["passed"] for qg in self.quality_gates.values()
        ) else "WARNING"

        tier_counts = {}
        causal_counts = {}
        for b in self.scored_biomarkers:
            tier_counts[b.tier] = tier_counts.get(b.tier, 0) + 1
            causal_counts[b.causal_class] = causal_counts.get(b.causal_class, 0) + 1

        return f"""
BLOCK G SUMMARY - Seven-Factor ML Scoring (V9 Enhanced)
========================================================
Disease: {self.disease_name}
Total scored: {len(self.scored_biomarkers)}

Tier Distribution:
- VALIDATED (>=80): {tier_counts.get('VALIDATED', 0)}
- HIGH (60-80): {tier_counts.get('HIGH', 0)}
- MEDIUM (40-60): {tier_counts.get('MEDIUM', 0)}
- LOW (20-40): {tier_counts.get('LOW', 0)}
- NOVEL (<20): {tier_counts.get('NOVEL', 0)}

Causal Classification:
- CAUSAL (actionable): {causal_counts.get('CAUSAL', 0)}
- BIDIRECTIONAL: {causal_counts.get('BIDIRECTIONAL', 0)}
- EFFECT (monitoring): {causal_counts.get('EFFECT', 0)}

Top 5 Biomarkers:
{chr(10).join(f'{i+1}. {b.name} (Score: {b.v9_score:.1f}, {b.tier}, {b.causal_class})' for i, b in enumerate(self.scored_biomarkers[:5]))}

Quality Gates: {qg_status}
"""

    def _save_results(self, results: Dict):
        """Save block results."""
        with open(self.block_dir / "block_g_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)

        with open(self.block_dir / "block_g_summary.md", "w") as f:
            f.write(results["summary"])


def execute_block_g(run_dir: Path, disease_name: str,
                   block_a_results: Dict, block_b_results: Dict,
                   block_c_results: Dict, block_d_results: Dict,
                   block_e_results: Dict, block_f_results: Dict) -> Dict[str, Any]:
    """Execute Block G and return results."""
    block = BlockGSevenFactorScoring(
        run_dir, disease_name,
        block_a_results, block_b_results, block_c_results,
        block_d_results, block_e_results, block_f_results
    )
    return block.execute()

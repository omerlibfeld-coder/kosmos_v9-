"""
KOSMOS V9 - Block F: Evidence Integration
==========================================

Literature mining and evidence synthesis.

Phases:
- F1: Literature Mining
- F2: Clinical Trial Mining
- F3: Evidence Classification

Quality Gates:
- F1_QG: publications_retrieved >= 50 (WARNING)
"""

import json
import logging
from typing import Dict, List, Any, Optional, Set
from pathlib import Path
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from api_clients.pubmed_client import PubMedClient


logger = logging.getLogger(__name__)


class BlockFEvidenceIntegration:
    """
    Block F: Evidence Integration

    Mines scientific literature and clinical trials for
    biomarker evidence.
    """

    def __init__(self, run_dir: Path, disease_name: str,
                 block_e_results: Dict):
        self.run_dir = run_dir
        self.disease_name = disease_name
        self.block_e = block_e_results
        self.block_dir = run_dir / "block_f"
        self.block_dir.mkdir(exist_ok=True)

        # API clients
        self.pubmed = PubMedClient()

        # Results
        self.literature_evidence: Dict[str, List[Dict]] = {}
        self.quality_gates: Dict[str, Dict] = {}

    def execute(self) -> Dict[str, Any]:
        """Execute all Block F phases."""
        logger.info(f"=== BLOCK F: Evidence Integration for {self.disease_name} ===")

        # Phase F1: Literature Mining
        f1_result = self.phase_F1_literature_mining()

        # Phase F2: Clinical Trial Mining
        f2_result = self.phase_F2_clinical_trials()

        # Phase F3: Evidence Classification
        f3_result = self.phase_F3_evidence_classification()

        # Compile results
        block_result = {
            "block": "F",
            "name": "Evidence Integration",
            "disease": self.disease_name,
            "timestamp": datetime.now().isoformat(),
            "phases": {
                "F1": f1_result,
                "F2": f2_result,
                "F3": f3_result
            },
            "quality_gates": self.quality_gates,
            "summary": self._generate_summary()
        }

        self._save_results(block_result)
        return block_result

    def phase_F1_literature_mining(self) -> Dict[str, Any]:
        """
        Phase F1: Literature Mining

        Search PubMed for evidence linking each biomarker to disease.
        """
        logger.info("Phase F1: Literature Mining")

        # Get validated biomarkers from Block E
        validated = self.block_e.get("phases", {}).get("E1", {}).get("validated_biomarkers", [])

        total_publications = 0
        biomarker_evidence = []

        for biomarker in validated[:30]:
            name = biomarker.get("name", "") if isinstance(biomarker, dict) else str(biomarker)
            if not name:
                continue

            # Search PubMed for biomarker + disease
            query = f'"{name}"[Title/Abstract] AND "{self.disease_name}"[Title/Abstract]'
            results = self.pubmed.search(query, max_results=20)

            publications = results.get("publications", [])
            total_publications += len(publications)

            # Store evidence
            self.literature_evidence[name] = publications

            biomarker_evidence.append({
                "biomarker": name,
                "publication_count": len(publications),
                "top_publications": [
                    {
                        "pmid": p.get("pmid"),
                        "title": p.get("title", "")[:100],
                        "year": p.get("year"),
                        "journal": p.get("journal", "")
                    }
                    for p in publications[:5]
                ]
            })

        # Quality Gate F1
        self.quality_gates["F1"] = {
            "criterion": "publications_retrieved",
            "value": total_publications,
            "threshold": 50,
            "passed": total_publications >= 50,
            "severity": "WARNING"
        }

        result = {
            "phase": "F1",
            "name": "Literature Mining",
            "biomarkers_searched": len(validated),
            "total_publications": total_publications,
            "biomarker_evidence": biomarker_evidence,
            "quality_gate": self.quality_gates["F1"]
        }

        with open(self.block_dir / "F1_literature.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_F2_clinical_trials(self) -> Dict[str, Any]:
        """
        Phase F2: Clinical Trial Mining

        Search for clinical trials using candidate biomarkers.
        """
        logger.info("Phase F2: Clinical Trial Mining")

        # Search for trials mentioning the disease and biomarkers
        validated = self.block_e.get("phases", {}).get("E1", {}).get("validated_biomarkers", [])

        trial_evidence = []

        for biomarker in validated[:10]:
            name = biomarker.get("name", "") if isinstance(biomarker, dict) else str(biomarker)
            if not name:
                continue

            # Search for clinical trial publications
            query = f'"{name}"[Title/Abstract] AND "{self.disease_name}"[Title/Abstract] AND "clinical trial"[Publication Type]'
            results = self.pubmed.search(query, max_results=10)

            if results.get("publications"):
                trial_evidence.append({
                    "biomarker": name,
                    "trial_publications": len(results["publications"]),
                    "examples": [p.get("title", "")[:80] for p in results["publications"][:3]]
                })

        result = {
            "phase": "F2",
            "name": "Clinical Trial Mining",
            "biomarkers_with_trial_evidence": len(trial_evidence),
            "trial_evidence": trial_evidence
        }

        with open(self.block_dir / "F2_clinical_trials.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_F3_evidence_classification(self) -> Dict[str, Any]:
        """
        Phase F3: Evidence Classification

        Classify evidence strength for each biomarker:
        - STRONG: Multiple clinical studies, meta-analyses
        - MODERATE: Case-control studies, cohort studies
        - WEAK: Case reports, in vitro studies
        - INSUFFICIENT: < 3 publications
        """
        logger.info("Phase F3: Evidence Classification")

        evidence_classifications = []

        for biomarker, publications in self.literature_evidence.items():
            pub_count = len(publications)

            # Classify by publication count and types
            if pub_count >= 20:
                strength = "STRONG"
            elif pub_count >= 10:
                strength = "MODERATE"
            elif pub_count >= 3:
                strength = "WEAK"
            else:
                strength = "INSUFFICIENT"

            # Check for high-impact evidence
            has_review = any("review" in p.get("title", "").lower() for p in publications)
            has_meta = any("meta-analysis" in p.get("title", "").lower() for p in publications)
            has_clinical = any("clinical" in p.get("title", "").lower() for p in publications)

            if has_meta:
                strength = "STRONG"
            elif has_review and pub_count >= 5:
                strength = "MODERATE" if strength == "WEAK" else strength

            evidence_classifications.append({
                "biomarker": biomarker,
                "publication_count": pub_count,
                "evidence_strength": strength,
                "has_meta_analysis": has_meta,
                "has_review": has_review,
                "has_clinical_study": has_clinical
            })

        # Sort by strength and publication count
        strength_order = {"STRONG": 0, "MODERATE": 1, "WEAK": 2, "INSUFFICIENT": 3}
        evidence_classifications.sort(
            key=lambda x: (strength_order.get(x["evidence_strength"], 4), -x["publication_count"])
        )

        result = {
            "phase": "F3",
            "name": "Evidence Classification",
            "total_biomarkers": len(evidence_classifications),
            "by_strength": {
                "STRONG": len([e for e in evidence_classifications if e["evidence_strength"] == "STRONG"]),
                "MODERATE": len([e for e in evidence_classifications if e["evidence_strength"] == "MODERATE"]),
                "WEAK": len([e for e in evidence_classifications if e["evidence_strength"] == "WEAK"]),
                "INSUFFICIENT": len([e for e in evidence_classifications if e["evidence_strength"] == "INSUFFICIENT"])
            },
            "evidence_classifications": evidence_classifications
        }

        with open(self.block_dir / "F3_evidence_classification.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def _generate_summary(self) -> str:
        """Generate block summary."""
        qg_status = "PASSED" if all(
            qg["passed"] for qg in self.quality_gates.values()
        ) else "WARNING"

        total_pubs = sum(len(pubs) for pubs in self.literature_evidence.values())

        return f"""
BLOCK F SUMMARY - Evidence Integration
======================================
Disease: {self.disease_name}
Biomarkers searched: {len(self.literature_evidence)}
Total publications: {total_pubs}
Quality Gates: {qg_status}
"""

    def _save_results(self, results: Dict):
        """Save block results."""
        with open(self.block_dir / "block_f_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)

        with open(self.block_dir / "block_f_summary.md", "w") as f:
            f.write(results["summary"])


def execute_block_f(run_dir: Path, disease_name: str,
                   block_e_results: Dict) -> Dict[str, Any]:
    """Execute Block F and return results."""
    block = BlockFEvidenceIntegration(run_dir, disease_name, block_e_results)
    return block.execute()

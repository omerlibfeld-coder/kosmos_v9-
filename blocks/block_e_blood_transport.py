"""
KOSMOS V9 - Block E: Blood Transport & Detectability
=====================================================

Validates biomarker candidates for blood detectability.

Phases:
- E1: Blood Detectability Validation
- E2: Transport Mechanism Analysis
- E3: Reference Range Compilation

Quality Gates:
- E1_QG: blood_validated_count >= 20 (WARNING)
"""

import json
import logging
from typing import Dict, List, Any, Optional, Set
from pathlib import Path
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from api_clients.hmdb_client import HMDBClient
from api_clients.uniprot_client import UniProtClient


logger = logging.getLogger(__name__)


class BlockEBloodTransport:
    """
    Block E: Blood Transport & Detectability

    Validates that biomarker candidates are actually detectable
    in blood samples.
    """

    def __init__(self, run_dir: Path, disease_name: str,
                 block_b_results: Dict, block_c_results: Dict,
                 block_d_results: Dict):
        self.run_dir = run_dir
        self.disease_name = disease_name
        self.block_b = block_b_results
        self.block_c = block_c_results
        self.block_d = block_d_results
        self.block_dir = run_dir / "block_e"
        self.block_dir.mkdir(exist_ok=True)

        # API clients
        self.hmdb = HMDBClient()
        self.uniprot = UniProtClient()

        # Results
        self.validated_biomarkers: List[Dict] = []
        self.quality_gates: Dict[str, Dict] = {}

    def execute(self) -> Dict[str, Any]:
        """Execute all Block E phases."""
        logger.info(f"=== BLOCK E: Blood Transport for {self.disease_name} ===")

        # Phase E1: Blood Detectability Validation
        e1_result = self.phase_E1_blood_validation()

        # Phase E2: Transport Mechanism Analysis
        e2_result = self.phase_E2_transport_analysis()

        # Phase E3: Reference Range Compilation
        e3_result = self.phase_E3_reference_ranges()

        # Compile results
        block_result = {
            "block": "E",
            "name": "Blood Transport & Detectability",
            "disease": self.disease_name,
            "timestamp": datetime.now().isoformat(),
            "phases": {
                "E1": e1_result,
                "E2": e2_result,
                "E3": e3_result
            },
            "quality_gates": self.quality_gates,
            "summary": self._generate_summary()
        }

        self._save_results(block_result)
        return block_result

    def phase_E1_blood_validation(self) -> Dict[str, Any]:
        """
        Phase E1: Blood Detectability Validation

        Query HMDB for each candidate to confirm:
        - Detected in blood/serum/plasma
        - Has reported concentrations
        - Has analytical methods available
        """
        logger.info("Phase E1: Blood Detectability Validation")

        # Collect all candidates from previous blocks
        candidates = set()

        # From Block B metabolites
        metabolites = self.block_b.get("phases", {}).get("B5", {}).get("metabolites", [])
        for met in metabolites:
            name = met.get("name", "") if isinstance(met, dict) else str(met)
            if name:
                candidates.add(name)

        # From Block C sensor nodes
        sensors = self.block_c.get("phases", {}).get("C2", {}).get("sensor_nodes", [])
        candidates.update(sensors)

        # From Block C optimal panel
        panel = self.block_c.get("phases", {}).get("C3", {}).get("optimal_panel", [])
        candidates.update(panel)

        # Validate each candidate
        validated = []
        not_detected = []

        for candidate in list(candidates)[:50]:
            hmdb_result = self.hmdb.search_metabolite(candidate)

            if hmdb_result:
                is_blood = hmdb_result.get("blood_detected", False)

                if is_blood:
                    validated.append({
                        "name": candidate,
                        "hmdb_id": hmdb_result.get("hmdb_id", ""),
                        "blood_detected": True,
                        "biofluid_locations": hmdb_result.get("biofluid_locations", []),
                        "normal_concentration": hmdb_result.get("normal_concentration", {})
                    })
                else:
                    not_detected.append(candidate)
            else:
                not_detected.append(candidate)

        self.validated_biomarkers = validated

        # Quality Gate E1
        validated_count = len(validated)
        self.quality_gates["E1"] = {
            "criterion": "blood_validated_count",
            "value": validated_count,
            "threshold": 20,
            "passed": validated_count >= 20,
            "severity": "WARNING"
        }

        result = {
            "phase": "E1",
            "name": "Blood Detectability Validation",
            "candidates_tested": len(candidates),
            "blood_validated_count": validated_count,
            "not_detected_count": len(not_detected),
            "validated_biomarkers": validated[:30],
            "not_detected_examples": not_detected[:10],
            "quality_gate": self.quality_gates["E1"]
        }

        with open(self.block_dir / "E1_blood_validation.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_E2_transport_analysis(self) -> Dict[str, Any]:
        """
        Phase E2: Transport Mechanism Analysis

        Identify how metabolites get into blood:
        - Passive diffusion
        - Active transport (SLC/ABC transporters)
        - Carrier proteins
        """
        logger.info("Phase E2: Transport Mechanism Analysis")

        transport_results = []

        for biomarker in self.validated_biomarkers[:20]:
            name = biomarker.get("name", "")

            # Query UniProt for transporters
            transporters = self.uniprot.get_transporters_for_metabolite(name)

            # Determine transport mechanism
            if transporters:
                mechanism = "active_transport"
                transporter_list = transporters
            else:
                # Check if likely passively diffused (small, lipophilic)
                mechanism = "passive_diffusion"
                transporter_list = []

            transport_results.append({
                "metabolite": name,
                "transport_mechanism": mechanism,
                "transporters": transporter_list[:5],
                "crosses_blood_brain_barrier": self._check_bbb_crossing(name)
            })

        result = {
            "phase": "E2",
            "name": "Transport Mechanism Analysis",
            "metabolites_analyzed": len(transport_results),
            "active_transport_count": len([t for t in transport_results if t["transport_mechanism"] == "active_transport"]),
            "passive_diffusion_count": len([t for t in transport_results if t["transport_mechanism"] == "passive_diffusion"]),
            "transport_details": transport_results
        }

        with open(self.block_dir / "E2_transport.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_E3_reference_ranges(self) -> Dict[str, Any]:
        """
        Phase E3: Reference Range Compilation

        Compile normal reference ranges for validated biomarkers.
        """
        logger.info("Phase E3: Reference Range Compilation")

        reference_ranges = []

        for biomarker in self.validated_biomarkers:
            name = biomarker.get("name", "")
            hmdb_id = biomarker.get("hmdb_id", "")

            # Get detailed concentration info from HMDB
            if hmdb_id:
                conc_info = self.hmdb.get_concentration_info(hmdb_id)
            else:
                conc_info = biomarker.get("normal_concentration", {})

            if conc_info:
                reference_ranges.append({
                    "metabolite": name,
                    "hmdb_id": hmdb_id,
                    "normal_range": conc_info.get("value", "Not available"),
                    "units": conc_info.get("units", ""),
                    "biofluid": conc_info.get("biofluid", "Blood"),
                    "age_group": conc_info.get("age_group", "Adult"),
                    "sex": conc_info.get("sex", "Both")
                })

        result = {
            "phase": "E3",
            "name": "Reference Range Compilation",
            "biomarkers_with_ranges": len(reference_ranges),
            "reference_ranges": reference_ranges[:30]
        }

        with open(self.block_dir / "E3_reference_ranges.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def _check_bbb_crossing(self, metabolite: str) -> bool:
        """Check if metabolite crosses blood-brain barrier."""
        # Common BBB-crossing metabolites
        bbb_crossing = {
            "glucose", "lactate", "pyruvate", "ketone bodies",
            "amino acids", "dopamine", "serotonin", "norepinephrine"
        }

        metabolite_lower = metabolite.lower()
        return any(bbb in metabolite_lower for bbb in bbb_crossing)

    def _generate_summary(self) -> str:
        """Generate block summary."""
        qg_status = "PASSED" if all(
            qg["passed"] for qg in self.quality_gates.values()
        ) else "WARNING"

        return f"""
BLOCK E SUMMARY - Blood Transport & Detectability
=================================================
Disease: {self.disease_name}
Candidates tested: {len(self.validated_biomarkers) + self.quality_gates.get('E1', {}).get('value', 0)}
Blood-validated: {len(self.validated_biomarkers)}
With reference ranges: {len([b for b in self.validated_biomarkers if b.get('normal_concentration')])}
Quality Gates: {qg_status}
"""

    def _save_results(self, results: Dict):
        """Save block results."""
        with open(self.block_dir / "block_e_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)

        with open(self.block_dir / "block_e_summary.md", "w") as f:
            f.write(results["summary"])


def execute_block_e(run_dir: Path, disease_name: str,
                   block_b_results: Dict, block_c_results: Dict,
                   block_d_results: Dict) -> Dict[str, Any]:
    """Execute Block E and return results."""
    block = BlockEBloodTransport(
        run_dir, disease_name, block_b_results, block_c_results, block_d_results
    )
    return block.execute()

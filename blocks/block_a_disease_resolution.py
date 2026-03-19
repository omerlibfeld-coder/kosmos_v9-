"""
KOSMOS V9 - Block A: Disease Resolution
========================================

Multi-ontology disease mapping and gene discovery.

Phases:
- A1: Multi-Ontology Disease Resolution
- A2: Bidirectional Gene Discovery
- A3: Crosstalk-Aware Pathway Discovery

Quality Gates:
- A1_QG: ontology_count >= 1 (CRITICAL)
- A2_QG: gene_count >= 50 (WARNING)
- A3_QG: pathway_count >= 10 (WARNING)
"""

import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime

# Import V9 components
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from api_clients.kegg_client import KEGGClient
from api_clients.opentargets_client import OpenTargetsClient
from api_clients.gwas_client import GWASClient
from api_clients.uniprot_client import UniProtClient
from models.entities import Gene, Pathway, DiseaseOntologyMapping


logger = logging.getLogger(__name__)


class BlockADiseaseResolution:
    """
    Block A: Disease Resolution

    Resolves disease identity across ontologies and discovers
    disease-relevant genes and pathways.
    """

    def __init__(self, run_dir: Path, disease_name: str):
        self.run_dir = run_dir
        self.disease_name = disease_name
        self.block_dir = run_dir / "block_a"
        self.block_dir.mkdir(exist_ok=True)

        # Initialize API clients
        self.kegg = KEGGClient()
        self.opentargets = OpenTargetsClient()
        self.gwas = GWASClient()
        self.uniprot = UniProtClient()

        # Results storage
        self.ontology_mappings: Dict[str, str] = {}
        self.affected_tissues: List[str] = []
        self.genes: List[Gene] = []
        self.pathways: List[Pathway] = []
        self.quality_gates: Dict[str, Dict] = {}

    def execute(self) -> Dict[str, Any]:
        """Execute all Block A phases."""
        logger.info(f"=== BLOCK A: Disease Resolution for {self.disease_name} ===")

        # Phase A1: Multi-Ontology Disease Resolution
        a1_result = self.phase_A1_disease_resolution()

        # Phase A2: Bidirectional Gene Discovery
        a2_result = self.phase_A2_gene_discovery()

        # Phase A3: Crosstalk-Aware Pathway Discovery
        a3_result = self.phase_A3_pathway_discovery()

        # Compile block results
        block_result = {
            "block": "A",
            "name": "Disease Resolution",
            "disease": self.disease_name,
            "timestamp": datetime.now().isoformat(),
            "phases": {
                "A1": a1_result,
                "A2": a2_result,
                "A3": a3_result
            },
            "quality_gates": self.quality_gates,
            "summary": self._generate_summary()
        }

        # Save block results
        self._save_results(block_result)

        return block_result

    def phase_A1_disease_resolution(self) -> Dict[str, Any]:
        """
        Phase A1: Multi-Ontology Disease Resolution

        Maps disease to standardized ontologies:
        - KEGG Disease
        - MONDO
        - EFO (Experimental Factor Ontology)
        - DOID (Disease Ontology)
        - ICD-10
        - OMIM
        - MeSH
        - SNOMED-CT
        """
        logger.info("Phase A1: Multi-Ontology Disease Resolution")

        # Query KEGG for disease ID
        kegg_result = self.kegg.search_disease(self.disease_name)
        if kegg_result.get("disease_id"):
            self.ontology_mappings["KEGG"] = kegg_result["disease_id"]

            # Get disease details including pathways
            disease_info = self.kegg.get_disease_info(kegg_result["disease_id"])
            if disease_info:
                self.ontology_mappings.update({
                    k: v for k, v in disease_info.get("db_links", {}).items()
                    if k in ["ICD-10", "MeSH", "OMIM"]
                })

        # Query OpenTargets for disease mapping
        ot_disease = self.opentargets.search_disease(self.disease_name)
        if ot_disease:
            if ot_disease.get("id"):
                # OpenTargets uses EFO IDs
                self.ontology_mappings["EFO"] = ot_disease["id"]
            if ot_disease.get("dbXRefs"):
                for xref in ot_disease["dbXRefs"]:
                    if "MONDO" in xref:
                        self.ontology_mappings["MONDO"] = xref
                    elif "DOID" in xref:
                        self.ontology_mappings["DOID"] = xref

        # Identify affected tissues from disease context
        self.affected_tissues = self._identify_affected_tissues()

        # Quality Gate A1
        ontology_count = len([v for v in self.ontology_mappings.values() if v])
        self.quality_gates["A1"] = {
            "criterion": "ontology_count",
            "value": ontology_count,
            "threshold": 1,
            "passed": ontology_count >= 1,
            "severity": "CRITICAL"
        }

        result = {
            "phase": "A1",
            "name": "Multi-Ontology Disease Resolution",
            "ontology_mappings": self.ontology_mappings,
            "affected_tissues": self.affected_tissues,
            "quality_gate": self.quality_gates["A1"]
        }

        # Save phase results
        with open(self.block_dir / "A1_ontology_mappings.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_A2_gene_discovery(self) -> Dict[str, Any]:
        """
        Phase A2: Bidirectional Gene Discovery

        Forward discovery:
        - OpenTargets gene-disease associations
        - GWAS Catalog loci

        Reverse discovery:
        - Trace known biomarkers back to enzymes/genes
        """
        logger.info("Phase A2: Bidirectional Gene Discovery")

        discovered_genes: Dict[str, Gene] = {}

        # Forward discovery: OpenTargets
        if "EFO" in self.ontology_mappings:
            ot_genes = self.opentargets.get_disease_targets(
                self.ontology_mappings["EFO"]
            )
            for gene_data in ot_genes:
                gene_id = gene_data.get("id", "")
                if gene_id and gene_id not in discovered_genes:
                    discovered_genes[gene_id] = Gene(
                        id=gene_id,
                        symbol=gene_data.get("symbol", ""),
                        name=gene_data.get("name", ""),
                        source="OpenTargets",
                        association_score=gene_data.get("score", 0.0)
                    )

        # Forward discovery: GWAS Catalog
        gwas_loci = self.gwas.search_disease(self.disease_name)
        gwas_genes = []
        for locus in gwas_loci:
            gene_symbol = locus.get("mapped_gene")
            if gene_symbol and gene_symbol not in discovered_genes:
                discovered_genes[gene_symbol] = Gene(
                    id=gene_symbol,
                    symbol=gene_symbol,
                    name="",
                    source="GWAS",
                    association_score=locus.get("p_value", 1.0)
                )
                gwas_genes.append(gene_symbol)

        # Convert to list and sort by association score
        self.genes = sorted(
            discovered_genes.values(),
            key=lambda g: g.association_score,
            reverse=True
        )

        # Identify core genes (top 20% by score)
        core_count = max(10, len(self.genes) // 5)
        core_genes = [g.symbol for g in self.genes[:core_count]]

        # Quality Gate A2
        gene_count = len(self.genes)
        self.quality_gates["A2"] = {
            "criterion": "gene_count",
            "value": gene_count,
            "threshold": 50,
            "passed": gene_count >= 50,
            "severity": "WARNING"
        }

        result = {
            "phase": "A2",
            "name": "Bidirectional Gene Discovery",
            "total_genes": gene_count,
            "core_genes": core_genes,
            "gwas_loci_count": len(gwas_loci),
            "genes": [g.to_dict() for g in self.genes[:100]],  # Top 100
            "quality_gate": self.quality_gates["A2"]
        }

        # Save phase results
        with open(self.block_dir / "A2_genes.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def phase_A3_pathway_discovery(self) -> Dict[str, Any]:
        """
        Phase A3: Crosstalk-Aware Pathway Discovery

        Identifies disease-relevant pathways with crosstalk analysis.
        """
        logger.info("Phase A3: Crosstalk-Aware Pathway Discovery")

        discovered_pathways: Dict[str, Pathway] = {}

        # Get pathways from KEGG disease
        if "KEGG" in self.ontology_mappings:
            disease_id = self.ontology_mappings["KEGG"]
            disease_info = self.kegg.get_disease_info(disease_id)

            if disease_info and "pathways" in disease_info:
                for pathway_id in disease_info["pathways"]:
                    pathway_info = self.kegg.get_pathway_info(pathway_id)
                    if pathway_info:
                        discovered_pathways[pathway_id] = Pathway(
                            id=pathway_id,
                            name=pathway_info.get("name", ""),
                            source="KEGG",
                            genes=pathway_info.get("genes", [])
                        )

        # Get pathways from gene list (gene → pathway mapping)
        gene_symbols = [g.symbol for g in self.genes[:50]]  # Top 50 genes
        for symbol in gene_symbols:
            gene_pathways = self.kegg.get_pathways_for_gene(symbol)
            for pathway_id, pathway_name in gene_pathways.items():
                if pathway_id not in discovered_pathways:
                    discovered_pathways[pathway_id] = Pathway(
                        id=pathway_id,
                        name=pathway_name,
                        source="KEGG",
                        genes=[symbol]
                    )
                else:
                    if symbol not in discovered_pathways[pathway_id].genes:
                        discovered_pathways[pathway_id].genes.append(symbol)

        # Calculate pathway relevance (number of disease genes in pathway)
        for pathway in discovered_pathways.values():
            pathway.relevance_score = len(pathway.genes) / max(1, len(gene_symbols))

        # Sort by relevance
        self.pathways = sorted(
            discovered_pathways.values(),
            key=lambda p: p.relevance_score,
            reverse=True
        )

        # Quality Gate A3
        pathway_count = len(self.pathways)
        self.quality_gates["A3"] = {
            "criterion": "pathway_count",
            "value": pathway_count,
            "threshold": 10,
            "passed": pathway_count >= 10,
            "severity": "WARNING"
        }

        result = {
            "phase": "A3",
            "name": "Crosstalk-Aware Pathway Discovery",
            "total_pathways": pathway_count,
            "top_pathways": [
                {"id": p.id, "name": p.name, "gene_count": len(p.genes)}
                for p in self.pathways[:20]
            ],
            "quality_gate": self.quality_gates["A3"]
        }

        # Save phase results
        with open(self.block_dir / "A3_pathways.json", "w") as f:
            json.dump(result, f, indent=2)

        return result

    def _identify_affected_tissues(self) -> List[str]:
        """Identify tissues affected by the disease."""
        # Common disease-tissue mappings
        disease_tissue_map = {
            "parkinson": ["brain", "substantia nigra", "striatum"],
            "alzheimer": ["brain", "hippocampus", "cortex"],
            "diabetes": ["pancreas", "liver", "adipose", "muscle"],
            "chronic kidney disease": ["kidney", "blood"],
            "ckd": ["kidney", "blood"],
            "nafld": ["liver", "adipose"],
            "nash": ["liver", "adipose"],
            "heart failure": ["heart", "blood"],
            "cancer": ["varies"],
            "liver": ["liver"],
            "kidney": ["kidney"],
            "lung": ["lung"],
        }

        disease_lower = self.disease_name.lower()
        for key, tissues in disease_tissue_map.items():
            if key in disease_lower:
                return tissues

        return ["blood"]  # Default to blood

    def _generate_summary(self) -> str:
        """Generate block summary for context management."""
        qg_status = "PASSED" if all(
            qg["passed"] for qg in self.quality_gates.values()
        ) else "WARNING"

        return f"""
BLOCK A SUMMARY - Disease Resolution
====================================
Disease: {self.disease_name}
Ontologies mapped: {len(self.ontology_mappings)} ({', '.join(self.ontology_mappings.keys())})
Affected tissues: {', '.join(self.affected_tissues)}
Genes discovered: {len(self.genes)}
Pathways identified: {len(self.pathways)}
Quality Gates: {qg_status}
Top pathways: {', '.join(p.name for p in self.pathways[:5])}
"""

    def _save_results(self, results: Dict):
        """Save block results to JSON."""
        with open(self.block_dir / "block_a_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)

        # Save summary
        with open(self.block_dir / "block_a_summary.md", "w") as f:
            f.write(results["summary"])


def execute_block_a(run_dir: Path, disease_name: str) -> Dict[str, Any]:
    """Execute Block A and return results."""
    block = BlockADiseaseResolution(run_dir, disease_name)
    return block.execute()

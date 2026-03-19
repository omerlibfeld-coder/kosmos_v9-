"""
Entity Models for KOSMOS V9
===========================

Dataclasses for biological entities discovered during the pipeline.

Entity Types:
- Gene: Disease-associated gene
- Protein: Gene product
- Metabolite: Small molecule biomarker candidate
- Pathway: Biological pathway
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class EntityType(Enum):
    """Types of biological entities."""
    GENE = "gene"
    PROTEIN = "protein"
    METABOLITE = "metabolite"
    PATHWAY = "pathway"
    REACTION = "reaction"
    DISEASE = "disease"


@dataclass
class Entity:
    """Base class for all entities."""
    id: str
    name: str
    entity_type: EntityType
    source: str = ""  # Database source (e.g., "KEGG", "HMDB")
    properties: Dict[str, Any] = field(default_factory=dict)
    discovery_phase: str = ""  # Phase where discovered

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.entity_type.value,
            "source": self.source,
            "properties": self.properties,
            "discovery_phase": self.discovery_phase
        }


@dataclass
class Gene(Entity):
    """Gene entity."""
    symbol: str = ""
    ensembl_id: str = ""
    entrez_id: str = ""
    chromosome: str = ""
    association_score: float = 0.0
    gwas_pvalue: Optional[float] = None

    def __post_init__(self):
        self.entity_type = EntityType.GENE

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d.update({
            "symbol": self.symbol,
            "ensembl_id": self.ensembl_id,
            "entrez_id": self.entrez_id,
            "chromosome": self.chromosome,
            "association_score": self.association_score,
            "gwas_pvalue": self.gwas_pvalue
        })
        return d


@dataclass
class Protein(Entity):
    """Protein entity."""
    uniprot_id: str = ""
    gene_symbol: str = ""
    function: str = ""
    subcellular_location: List[str] = field(default_factory=list)
    is_transporter: bool = False
    transporter_family: str = ""

    def __post_init__(self):
        self.entity_type = EntityType.PROTEIN

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d.update({
            "uniprot_id": self.uniprot_id,
            "gene_symbol": self.gene_symbol,
            "function": self.function,
            "subcellular_location": self.subcellular_location,
            "is_transporter": self.is_transporter,
            "transporter_family": self.transporter_family
        })
        return d


@dataclass
class Metabolite(Entity):
    """Metabolite entity - biomarker candidate."""
    kegg_id: str = ""
    hmdb_id: str = ""
    chebi_id: str = ""
    pubchem_id: str = ""

    # Chemical properties
    formula: str = ""
    molecular_weight: float = 0.0
    smiles: str = ""

    # Blood detectability (Block E)
    blood_detectable: bool = False
    biofluids: List[str] = field(default_factory=list)
    normal_concentration: str = ""
    detection_method: str = ""

    # Origin classification
    origin: str = "UNKNOWN"  # HOST_ONLY, MICROBIOME_ONLY, SHARED, UNKNOWN

    # Metabolic context
    pathways: List[str] = field(default_factory=list)
    enzymes: List[str] = field(default_factory=list)
    reactions: List[str] = field(default_factory=list)

    # V9 scores
    butterfly_score: float = 0.0  # FBA sensitivity
    observability_score: float = 0.0  # Block C
    causal_class: str = "UNKNOWN"  # Block D

    def __post_init__(self):
        self.entity_type = EntityType.METABOLITE

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d.update({
            "kegg_id": self.kegg_id,
            "hmdb_id": self.hmdb_id,
            "chebi_id": self.chebi_id,
            "pubchem_id": self.pubchem_id,
            "formula": self.formula,
            "molecular_weight": self.molecular_weight,
            "blood_detectable": self.blood_detectable,
            "biofluids": self.biofluids,
            "origin": self.origin,
            "pathways": self.pathways,
            "butterfly_score": self.butterfly_score,
            "observability_score": self.observability_score,
            "causal_class": self.causal_class
        })
        return d

    @property
    def is_blood_biomarker(self) -> bool:
        """Check if metabolite is a valid blood biomarker."""
        return self.blood_detectable and any(
            bf in self.biofluids
            for bf in ["Blood", "Serum", "Plasma"]
        )


@dataclass
class Pathway(Entity):
    """Pathway entity."""
    kegg_id: str = ""
    reactome_id: str = ""

    # Pathway content
    genes: List[str] = field(default_factory=list)
    compounds: List[str] = field(default_factory=list)
    reactions: List[str] = field(default_factory=list)

    # Enrichment scores
    enrichment_pvalue: float = 1.0
    enrichment_fdr: float = 1.0
    dysregulation_score: float = 0.0

    # Crosstalk
    crosstalk_partners: List[str] = field(default_factory=list)
    crosstalk_score: float = 0.0

    def __post_init__(self):
        self.entity_type = EntityType.PATHWAY

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d.update({
            "kegg_id": self.kegg_id,
            "reactome_id": self.reactome_id,
            "n_genes": len(self.genes),
            "n_compounds": len(self.compounds),
            "enrichment_pvalue": self.enrichment_pvalue,
            "enrichment_fdr": self.enrichment_fdr,
            "dysregulation_score": self.dysregulation_score,
            "crosstalk_score": self.crosstalk_score,
            "crosstalk_partners": self.crosstalk_partners
        })
        return d

    @property
    def is_significant(self) -> bool:
        """Check if pathway is significantly enriched."""
        return self.enrichment_fdr < 0.05


# Factory functions

def create_gene(symbol: str, **kwargs) -> Gene:
    """Create gene entity from symbol."""
    return Gene(
        id=kwargs.get("ensembl_id", symbol),
        name=kwargs.get("name", symbol),
        symbol=symbol,
        entity_type=EntityType.GENE,
        **{k: v for k, v in kwargs.items() if k not in ["name"]}
    )


def create_metabolite(name: str, **kwargs) -> Metabolite:
    """Create metabolite entity."""
    return Metabolite(
        id=kwargs.get("kegg_id") or kwargs.get("hmdb_id") or name,
        name=name,
        entity_type=EntityType.METABOLITE,
        **{k: v for k, v in kwargs.items() if k not in ["name"]}
    )


def create_pathway(name: str, **kwargs) -> Pathway:
    """Create pathway entity."""
    return Pathway(
        id=kwargs.get("kegg_id") or kwargs.get("reactome_id") or name,
        name=name,
        entity_type=EntityType.PATHWAY,
        **{k: v for k, v in kwargs.items() if k not in ["name"]}
    )

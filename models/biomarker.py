"""
Biomarker Models for KOSMOS V9
==============================

Scored biomarker candidate with V9 seven-factor evidence.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum


class BiomarkerTier(Enum):
    """Biomarker confidence tiers."""
    VALIDATED = "VALIDATED"  # >= 80
    HIGH = "HIGH"            # >= 60
    MEDIUM = "MEDIUM"        # >= 40
    LOW = "LOW"              # >= 20
    NOVEL = "NOVEL"          # < 20


class CausalClass(Enum):
    """Causal classification from Block D."""
    CAUSAL = "CAUSAL"
    EFFECT = "EFFECT"
    BIDIRECTIONAL = "BIDIRECTIONAL"
    CONFOUNDED = "CONFOUNDED"
    INDEPENDENT = "INDEPENDENT"
    UNKNOWN = "UNKNOWN"


@dataclass
class EvidenceScores:
    """V9 Seven-Factor Evidence Scores (0-100 each)."""
    computational: float = 0.0  # FBA, network analysis
    literature: float = 0.0     # Publication evidence
    experimental: float = 0.0   # Validation studies
    genetic: float = 0.0        # GWAS evidence
    clinical: float = 0.0       # Assay availability
    observability: float = 0.0  # V9 NEW: Control theory
    causality: float = 0.0      # V9 NEW: Causal classification

    def to_dict(self) -> Dict[str, float]:
        return {
            "computational": self.computational,
            "literature": self.literature,
            "experimental": self.experimental,
            "genetic": self.genetic,
            "clinical": self.clinical,
            "observability": self.observability,
            "causality": self.causality
        }


@dataclass
class BiomarkerScore:
    """Complete V9 score for a biomarker."""
    raw_score: float
    penalties: Dict[str, float]
    final_score: float
    tier: BiomarkerTier
    confidence_interval: Tuple[float, float] = (0.0, 0.0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "raw_score": self.raw_score,
            "penalties": self.penalties,
            "final_score": self.final_score,
            "tier": self.tier.value,
            "confidence_interval": self.confidence_interval
        }


@dataclass
class Biomarker:
    """
    Complete biomarker candidate with V9 scoring.

    Represents a fully characterized biomarker candidate including:
    - Identity (IDs, names)
    - Chemical properties
    - Blood detectability
    - V9 seven-factor evidence
    - Causal classification
    - Clinical utility assessment
    """
    # Identity
    id: str
    name: str
    kegg_id: str = ""
    hmdb_id: str = ""
    chebi_id: str = ""

    # Chemical properties
    molecular_type: str = "small_molecule"  # small_molecule, protein, lipid
    formula: str = ""
    molecular_weight: float = 0.0

    # Blood detectability
    blood_detectable: bool = False
    biofluids: List[str] = field(default_factory=list)
    normal_range: str = ""
    detection_method: str = ""
    assay_available: bool = False

    # Origin
    origin: str = "UNKNOWN"  # HOST_ONLY, GUT_DERIVED, SHARED, UNKNOWN
    transport_mechanism: Optional[str] = None

    # Metabolic context
    pathways: List[str] = field(default_factory=list)
    related_genes: List[str] = field(default_factory=list)

    # V9 scores
    evidence_scores: EvidenceScores = field(default_factory=EvidenceScores)
    score: Optional[BiomarkerScore] = None

    # Block C: Control Theory
    is_sensor_node: bool = False
    observability_score: float = 0.0
    observability_rank: int = 0

    # Block D: Causal Inference
    causal_class: CausalClass = CausalClass.UNKNOWN
    mr_pvalue: Optional[float] = None
    mr_direction: str = ""

    # Ranking
    rank: int = 0

    # Clinical utility
    clinical_utility: str = ""
    interpretation: str = ""

    def __post_init__(self):
        """Initialize computed fields."""
        if self.evidence_scores is None:
            self.evidence_scores = EvidenceScores()

    @property
    def final_score(self) -> float:
        """Get final V9 score."""
        if self.score:
            return self.score.final_score
        return 0.0

    @property
    def tier(self) -> BiomarkerTier:
        """Get biomarker tier."""
        if self.score:
            return self.score.tier
        return BiomarkerTier.NOVEL

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "rank": self.rank,
            "kegg_id": self.kegg_id,
            "hmdb_id": self.hmdb_id,
            "molecular_type": self.molecular_type,
            "formula": self.formula,
            "blood_detectable": self.blood_detectable,
            "biofluids": self.biofluids,
            "origin": self.origin,
            "transport_mechanism": self.transport_mechanism,
            "pathways": self.pathways,
            "evidence_scores": self.evidence_scores.to_dict(),
            "score": self.score.to_dict() if self.score else None,
            "is_sensor_node": self.is_sensor_node,
            "observability_score": self.observability_score,
            "causal_class": self.causal_class.value,
            "mr_pvalue": self.mr_pvalue,
            "clinical_utility": self.clinical_utility,
            "interpretation": self.interpretation
        }

    def to_summary(self) -> str:
        """Generate human-readable summary."""
        lines = [
            f"**{self.name}** (Rank #{self.rank})",
            f"- V9 Score: {self.final_score:.1f} ({self.tier.value})",
            f"- Causal Class: {self.causal_class.value}",
            f"- Observability: {self.observability_score:.2f}",
            f"- Blood Detectable: {'Yes' if self.blood_detectable else 'No'}",
        ]
        if self.clinical_utility:
            lines.append(f"- Clinical Utility: {self.clinical_utility}")
        return "\n".join(lines)


# Factory function
def create_biomarker(name: str, **kwargs) -> Biomarker:
    """Create biomarker from name and properties."""
    # Handle evidence scores
    evidence = kwargs.pop("evidence", {})
    evidence_scores = EvidenceScores(
        computational=evidence.get("computational", 0),
        literature=evidence.get("literature", 0),
        experimental=evidence.get("experimental", 0),
        genetic=evidence.get("genetic", 0),
        clinical=evidence.get("clinical", 0),
        observability=evidence.get("observability", 0),
        causality=evidence.get("causality", 0)
    )

    # Handle causal class
    causal_str = kwargs.pop("causal_class", "UNKNOWN")
    if isinstance(causal_str, str):
        try:
            causal_class = CausalClass[causal_str]
        except KeyError:
            causal_class = CausalClass.UNKNOWN
    else:
        causal_class = causal_str

    return Biomarker(
        id=kwargs.get("id") or kwargs.get("kegg_id") or kwargs.get("hmdb_id") or name,
        name=name,
        evidence_scores=evidence_scores,
        causal_class=causal_class,
        **{k: v for k, v in kwargs.items() if k not in ["id", "evidence"]}
    )

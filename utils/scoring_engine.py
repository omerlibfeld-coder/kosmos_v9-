"""
Seven-Factor Scoring Engine for KOSMOS V9
=========================================

V9 ENHANCED: Adds Observability (20%) and Causality (10%) weights

Scoring Formula:
V9_SCORE = C×0.15 + L×0.20 + E×0.15 + G×0.10 + Cl×0.10 + O×0.20 + Ca×0.10

Where:
- C  = Computational (15%) - FBA predictions, network analysis
- L  = Literature (20%) - Publication evidence
- E  = Experimental (15%) - Validation studies
- G  = Genetic (10%) - GWAS evidence
- Cl = Clinical (10%) - Existing assays
- O  = Observability (20%) - V9 NEW: Control theory
- Ca = Causality (10%) - V9 NEW: Causal classification

Penalties:
- Confounded: -20 points
- Microbiome-only: -10 points
- No transport: -15 points
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import json


class BiomarkerTier(Enum):
    """Biomarker confidence tiers."""
    VALIDATED = "VALIDATED"  # >= 80
    HIGH = "HIGH"            # >= 60
    MEDIUM = "MEDIUM"        # >= 40
    LOW = "LOW"              # >= 20
    NOVEL = "NOVEL"          # < 20


@dataclass
class ScoreComponents:
    """Individual score components."""
    computational: float = 0.0
    literature: float = 0.0
    experimental: float = 0.0
    genetic: float = 0.0
    clinical: float = 0.0
    observability: float = 0.0  # V9 NEW
    causality: float = 0.0      # V9 NEW


@dataclass
class BiomarkerScore:
    """Complete scored biomarker."""
    biomarker_id: str
    biomarker_name: str
    components: ScoreComponents
    raw_score: float
    penalties: Dict[str, float]
    final_score: float
    tier: BiomarkerTier
    rank: int = 0
    causal_class: str = "UNKNOWN"
    confidence_interval: Tuple[float, float] = (0.0, 0.0)


class SevenFactorScorer:
    """
    V9 Seven-Factor Evidence Scoring Engine.

    Computes weighted scores with penalties for confounding,
    microbiome origin, and missing transport mechanisms.
    """

    # V9 Weights
    WEIGHTS = {
        "computational": 0.15,
        "literature": 0.20,
        "experimental": 0.15,
        "genetic": 0.10,
        "clinical": 0.10,
        "observability": 0.20,  # V9 NEW
        "causality": 0.10       # V9 NEW
    }

    # Penalties
    PENALTIES = {
        "confounded": -20,
        "microbiome_only": -10,
        "no_transport": -15,
        "high_uncertainty": -10
    }

    # Tier boundaries
    TIER_BOUNDARIES = {
        BiomarkerTier.VALIDATED: 80,
        BiomarkerTier.HIGH: 60,
        BiomarkerTier.MEDIUM: 40,
        BiomarkerTier.LOW: 20,
        BiomarkerTier.NOVEL: 0
    }

    def __init__(self, custom_weights: Optional[Dict[str, float]] = None):
        """
        Initialize scorer.

        Args:
            custom_weights: Optional custom weights (must sum to 1.0)
        """
        if custom_weights:
            total = sum(custom_weights.values())
            if abs(total - 1.0) > 0.01:
                raise ValueError(f"Weights must sum to 1.0, got {total}")
            self.weights = custom_weights
        else:
            self.weights = self.WEIGHTS.copy()

    # =========================================================================
    # SCORE CALCULATION
    # =========================================================================

    def calculate_score(self, biomarker_id: str, biomarker_name: str,
                        evidence: Dict[str, Any]) -> BiomarkerScore:
        """
        Calculate V9 score for a biomarker.

        Args:
            biomarker_id: Unique identifier
            biomarker_name: Human-readable name
            evidence: Dictionary with evidence for each factor:
                - computational: FBA flux, butterfly score, etc.
                - literature: publication count, citations
                - experimental: validation studies
                - genetic: GWAS associations
                - clinical: assay availability
                - observability: V9 sensor node score
                - causality: V9 causal classification
                - causal_class: "CAUSAL", "EFFECT", "CONFOUNDED", etc.
                - origin: "HOST_ONLY", "MICROBIOME_ONLY", "SHARED"
                - transport_mechanism: transporter info or None

        Returns:
            BiomarkerScore with final score and tier
        """
        # Extract and normalize component scores (0-100 scale)
        components = ScoreComponents(
            computational=self._normalize_score(evidence.get("computational", 0)),
            literature=self._normalize_score(evidence.get("literature", 0)),
            experimental=self._normalize_score(evidence.get("experimental", 0)),
            genetic=self._normalize_score(evidence.get("genetic", 0)),
            clinical=self._normalize_score(evidence.get("clinical", 0)),
            observability=self._normalize_score(evidence.get("observability", 0)),
            causality=self._normalize_causality(evidence.get("causal_class", "UNKNOWN"))
        )

        # Calculate weighted raw score
        raw_score = (
            components.computational * self.weights["computational"] +
            components.literature * self.weights["literature"] +
            components.experimental * self.weights["experimental"] +
            components.genetic * self.weights["genetic"] +
            components.clinical * self.weights["clinical"] +
            components.observability * self.weights["observability"] +
            components.causality * self.weights["causality"]
        )

        # Apply penalties
        penalties = self._calculate_penalties(evidence)
        total_penalty = sum(penalties.values())
        final_score = max(0, raw_score + total_penalty)

        # Assign tier
        tier = self._assign_tier(final_score)

        # Calculate confidence interval (bootstrap approximation)
        ci = self._estimate_confidence_interval(components)

        return BiomarkerScore(
            biomarker_id=biomarker_id,
            biomarker_name=biomarker_name,
            components=components,
            raw_score=round(raw_score, 2),
            penalties=penalties,
            final_score=round(final_score, 2),
            tier=tier,
            causal_class=evidence.get("causal_class", "UNKNOWN"),
            confidence_interval=ci
        )

    def _normalize_score(self, value: Any, max_val: float = 100) -> float:
        """Normalize score to 0-100 range."""
        if value is None:
            return 0.0

        if isinstance(value, (int, float)):
            return min(max(float(value), 0), max_val)

        if isinstance(value, dict):
            # Handle structured evidence
            return min(value.get("score", 0) * 100, 100)

        return 0.0

    def _normalize_causality(self, causal_class: str) -> float:
        """Convert causal classification to score."""
        scores = {
            "CAUSAL": 100,        # Best: causes disease, intervention target
            "BIDIRECTIONAL": 70,  # Good: feedback loop, still meaningful
            "EFFECT": 50,         # Moderate: pure biomarker
            "CONFOUNDED": 20,     # Poor: spurious association
            "INDEPENDENT": 10,    # Minimal: no relationship
            "UNKNOWN": 30         # Default
        }
        return scores.get(causal_class, 30)

    def _calculate_penalties(self, evidence: Dict) -> Dict[str, float]:
        """Calculate applicable penalties."""
        penalties = {}

        # Confounding penalty
        if evidence.get("causal_class") == "CONFOUNDED":
            penalties["confounded"] = self.PENALTIES["confounded"]

        # Microbiome origin penalty
        if evidence.get("origin") == "MICROBIOME_ONLY":
            penalties["microbiome_only"] = self.PENALTIES["microbiome_only"]

        # No transport mechanism penalty
        if evidence.get("transport_mechanism") is None and \
           evidence.get("blood_detectable", True):
            penalties["no_transport"] = self.PENALTIES["no_transport"]

        # High uncertainty penalty
        uncertainty = evidence.get("uncertainty", 0)
        if uncertainty > 0.3:
            penalties["high_uncertainty"] = self.PENALTIES["high_uncertainty"] * uncertainty

        return penalties

    def _assign_tier(self, score: float) -> BiomarkerTier:
        """Assign biomarker tier based on score."""
        if score >= self.TIER_BOUNDARIES[BiomarkerTier.VALIDATED]:
            return BiomarkerTier.VALIDATED
        elif score >= self.TIER_BOUNDARIES[BiomarkerTier.HIGH]:
            return BiomarkerTier.HIGH
        elif score >= self.TIER_BOUNDARIES[BiomarkerTier.MEDIUM]:
            return BiomarkerTier.MEDIUM
        elif score >= self.TIER_BOUNDARIES[BiomarkerTier.LOW]:
            return BiomarkerTier.LOW
        else:
            return BiomarkerTier.NOVEL

    def _estimate_confidence_interval(self, components: ScoreComponents,
                                       alpha: float = 0.05) -> Tuple[float, float]:
        """
        Estimate confidence interval for score.

        Simplified bootstrap approximation based on component variance.
        """
        scores = [
            components.computational,
            components.literature,
            components.experimental,
            components.genetic,
            components.clinical,
            components.observability,
            components.causality
        ]

        # Simple approximation: use standard deviation
        n = len(scores)
        mean = sum(scores) / n
        variance = sum((s - mean) ** 2 for s in scores) / n
        std = variance ** 0.5

        # 95% CI approximation
        margin = 1.96 * std / (n ** 0.5)

        # Apply to weighted score
        weighted_mean = sum(
            s * w for s, w in zip(scores, self.weights.values())
        )

        return (
            round(max(0, weighted_mean - margin), 2),
            round(min(100, weighted_mean + margin), 2)
        )

    # =========================================================================
    # BATCH SCORING
    # =========================================================================

    def score_all(self, biomarkers: List[Dict[str, Any]]) -> List[BiomarkerScore]:
        """
        Score multiple biomarkers and rank them.

        Args:
            biomarkers: List of biomarker evidence dictionaries
                Each should have: id, name, and evidence fields

        Returns:
            List of BiomarkerScore, sorted by final_score descending
        """
        scores = []

        for biomarker in biomarkers:
            score = self.calculate_score(
                biomarker_id=biomarker.get("id", ""),
                biomarker_name=biomarker.get("name", ""),
                evidence=biomarker.get("evidence", biomarker)
            )
            scores.append(score)

        # Sort by score descending
        scores.sort(key=lambda x: x.final_score, reverse=True)

        # Assign ranks
        for i, score in enumerate(scores):
            score.rank = i + 1

        return scores

    def get_tier_summary(self, scores: List[BiomarkerScore]) -> Dict[str, int]:
        """Get count of biomarkers per tier."""
        summary = {tier.value: 0 for tier in BiomarkerTier}
        for score in scores:
            summary[score.tier.value] += 1
        return summary

    # =========================================================================
    # PANEL OPTIMIZATION
    # =========================================================================

    def optimize_panel(self, scores: List[BiomarkerScore],
                       panel_type: str = "comprehensive",
                       max_size: int = 10,
                       min_tier: BiomarkerTier = BiomarkerTier.HIGH) -> List[BiomarkerScore]:
        """
        Optimize biomarker panel for specific use case.

        Args:
            scores: List of scored biomarkers
            panel_type: "screening", "diagnostic", "monitoring", "comprehensive"
            max_size: Maximum panel size
            min_tier: Minimum tier to include

        Returns:
            Optimized panel subset
        """
        # Filter by minimum tier
        tier_values = {
            BiomarkerTier.VALIDATED: 5,
            BiomarkerTier.HIGH: 4,
            BiomarkerTier.MEDIUM: 3,
            BiomarkerTier.LOW: 2,
            BiomarkerTier.NOVEL: 1
        }
        min_tier_value = tier_values.get(min_tier, 3)

        eligible = [
            s for s in scores
            if tier_values.get(s.tier, 0) >= min_tier_value
        ]

        # Apply panel-type-specific selection
        if panel_type == "screening":
            # Prioritize high sensitivity (EFFECT markers)
            eligible.sort(key=lambda x: (
                x.causal_class == "EFFECT",
                x.final_score
            ), reverse=True)

        elif panel_type == "diagnostic":
            # Prioritize specificity and validated tier
            eligible.sort(key=lambda x: (
                x.tier == BiomarkerTier.VALIDATED,
                x.components.clinical,
                x.final_score
            ), reverse=True)

        elif panel_type == "monitoring":
            # Prioritize observability and EFFECT markers
            eligible.sort(key=lambda x: (
                x.components.observability,
                x.causal_class == "EFFECT",
                x.final_score
            ), reverse=True)

        else:  # comprehensive
            # Use overall score
            eligible.sort(key=lambda x: x.final_score, reverse=True)

        # Ensure diversity in causal classes
        panel = []
        causal_counts = {}

        for score in eligible:
            if len(panel) >= max_size:
                break

            # Limit each causal class to 40% of panel
            causal = score.causal_class
            if causal_counts.get(causal, 0) >= max_size * 0.4:
                continue

            panel.append(score)
            causal_counts[causal] = causal_counts.get(causal, 0) + 1

        return panel

    # =========================================================================
    # SERIALIZATION
    # =========================================================================

    def to_json(self, scores: List[BiomarkerScore]) -> str:
        """Convert scores to JSON string."""
        return json.dumps([
            {
                "rank": s.rank,
                "biomarker_id": s.biomarker_id,
                "biomarker_name": s.biomarker_name,
                "final_score": s.final_score,
                "tier": s.tier.value,
                "causal_class": s.causal_class,
                "components": {
                    "computational": s.components.computational,
                    "literature": s.components.literature,
                    "experimental": s.components.experimental,
                    "genetic": s.components.genetic,
                    "clinical": s.components.clinical,
                    "observability": s.components.observability,
                    "causality": s.components.causality
                },
                "penalties": s.penalties,
                "confidence_interval": s.confidence_interval
            }
            for s in scores
        ], indent=2)

    def to_table(self, scores: List[BiomarkerScore], top_n: int = 20) -> str:
        """Generate markdown table of top scores."""
        lines = [
            "| Rank | Biomarker | Score | Tier | Causal Class |",
            "|------|-----------|-------|------|--------------|"
        ]

        for s in scores[:top_n]:
            lines.append(
                f"| {s.rank} | {s.biomarker_name} | {s.final_score} | {s.tier.value} | {s.causal_class} |"
            )

        return "\n".join(lines)


# Convenience function
def calculate_v9_score(evidence: Dict[str, Any]) -> float:
    """
    Quick V9 score calculation.

    Args:
        evidence: Dictionary with score components

    Returns:
        Final V9 score (0-100)
    """
    scorer = SevenFactorScorer()
    result = scorer.calculate_score("", "", evidence)
    return result.final_score

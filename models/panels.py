"""
Clinical Panel Models for KOSMOS V9
===================================

Biomarker panels optimized for clinical use.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class PanelType(Enum):
    """Types of clinical biomarker panels."""
    SCREENING = "screening"           # High sensitivity for population screening
    DIAGNOSTIC = "diagnostic"         # High specificity for diagnosis
    MONITORING = "monitoring"         # Longitudinal disease monitoring
    PROGNOSTIC = "prognostic"         # Outcome prediction
    COMPREHENSIVE = "comprehensive"   # Research/full panel
    CKD_MBD = "ckd_mbd"              # CKD-specific mineral bone panel
    CARDIORENAL = "cardiorenal"       # Cardiovascular-renal risk


@dataclass
class PanelMetrics:
    """Performance metrics for a biomarker panel."""
    sensitivity: float = 0.0
    specificity: float = 0.0
    ppv: float = 0.0  # Positive predictive value
    npv: float = 0.0  # Negative predictive value
    auc: float = 0.0  # Area under ROC curve
    nri: float = 0.0  # Net reclassification improvement
    cost_estimate: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sensitivity": f"{self.sensitivity:.0%}" if self.sensitivity else "",
            "specificity": f"{self.specificity:.0%}" if self.specificity else "",
            "ppv": f"{self.ppv:.0%}" if self.ppv else "",
            "npv": f"{self.npv:.0%}" if self.npv else "",
            "auc": f"{self.auc:.2f}" if self.auc else "",
            "cost_estimate": self.cost_estimate
        }


@dataclass
class ClinicalPanel:
    """
    Optimized biomarker panel for clinical use.

    Contains:
    - Panel composition (biomarker list)
    - Panel type and purpose
    - Performance metrics
    - Clinical interpretation guidelines
    """
    name: str
    panel_type: PanelType
    biomarkers: List[str]  # List of biomarker names/IDs
    description: str = ""

    # Metrics
    metrics: PanelMetrics = field(default_factory=PanelMetrics)

    # Observability (V9)
    total_observability: float = 0.0  # Combined network observability

    # Clinical context
    target_population: str = ""
    indication: str = ""
    interpretation_guide: Dict[str, str] = field(default_factory=dict)
    limitations: List[str] = field(default_factory=list)

    # Cost
    estimated_cost_range: str = ""

    @property
    def size(self) -> int:
        """Number of biomarkers in panel."""
        return len(self.biomarkers)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "panel_type": self.panel_type.value,
            "biomarkers": self.biomarkers,
            "size": self.size,
            "description": self.description,
            "metrics": self.metrics.to_dict(),
            "total_observability": f"{self.total_observability:.0%}",
            "target_population": self.target_population,
            "indication": self.indication,
            "interpretation_guide": self.interpretation_guide,
            "limitations": self.limitations,
            "estimated_cost_range": self.estimated_cost_range
        }

    def to_markdown(self) -> str:
        """Generate markdown description."""
        lines = [
            f"### {self.name}",
            f"**Type:** {self.panel_type.value.title()}",
            f"**Size:** {self.size} biomarkers",
            "",
            "**Biomarkers:**"
        ]

        for i, biomarker in enumerate(self.biomarkers, 1):
            lines.append(f"{i}. {biomarker}")

        lines.extend([
            "",
            "**Performance:**",
            f"- Sensitivity: {self.metrics.sensitivity:.0%}" if self.metrics.sensitivity else "",
            f"- Specificity: {self.metrics.specificity:.0%}" if self.metrics.specificity else "",
            f"- Observability: {self.total_observability:.0%}",
            f"- Cost: {self.estimated_cost_range}" if self.estimated_cost_range else ""
        ])

        if self.limitations:
            lines.extend([
                "",
                "**Limitations:**"
            ])
            for limitation in self.limitations:
                lines.append(f"- {limitation}")

        return "\n".join(line for line in lines if line or line == "")


# Pre-defined panel templates

def create_screening_panel(biomarkers: List[str], disease: str) -> ClinicalPanel:
    """Create a screening panel template."""
    return ClinicalPanel(
        name=f"{disease} Screening Panel",
        panel_type=PanelType.SCREENING,
        biomarkers=biomarkers[:3],  # Screening panels are typically small
        description="High-sensitivity panel for population screening",
        target_population="General population or at-risk individuals",
        indication="Early detection screening",
        estimated_cost_range="$50-100",
        metrics=PanelMetrics(sensitivity=0.95, specificity=0.80),
        limitations=["May require confirmatory testing", "Cost-effectiveness depends on prevalence"]
    )


def create_diagnostic_panel(biomarkers: List[str], disease: str) -> ClinicalPanel:
    """Create a diagnostic panel template."""
    return ClinicalPanel(
        name=f"{disease} Diagnostic Panel",
        panel_type=PanelType.DIAGNOSTIC,
        biomarkers=biomarkers[:5],
        description="High-specificity panel for diagnostic confirmation",
        target_population="Patients with suspected disease",
        indication="Diagnostic confirmation",
        estimated_cost_range="$150-300",
        metrics=PanelMetrics(sensitivity=0.90, specificity=0.95),
        limitations=["Requires clinical context interpretation"]
    )


def create_monitoring_panel(biomarkers: List[str], disease: str) -> ClinicalPanel:
    """Create a monitoring panel template."""
    return ClinicalPanel(
        name=f"{disease} Monitoring Panel",
        panel_type=PanelType.MONITORING,
        biomarkers=biomarkers[:5],
        description="Panel for longitudinal disease monitoring",
        target_population="Patients with confirmed diagnosis",
        indication="Treatment response and disease progression monitoring",
        estimated_cost_range="$100-200",
        limitations=["Requires baseline measurement", "Interpret trends, not single values"]
    )


def create_comprehensive_panel(biomarkers: List[str], disease: str) -> ClinicalPanel:
    """Create a comprehensive research panel."""
    return ClinicalPanel(
        name=f"{disease} Comprehensive Panel",
        panel_type=PanelType.COMPREHENSIVE,
        biomarkers=biomarkers[:15],
        description="Comprehensive panel for research and deep phenotyping",
        target_population="Clinical trials and research studies",
        indication="Research, biomarker discovery validation",
        estimated_cost_range="$500-2000",
        limitations=["Research use only", "Not for clinical decision-making without validation"]
    )


def create_panel_set(disease: str, ranked_biomarkers: List[str]) -> Dict[str, ClinicalPanel]:
    """
    Create a complete set of clinical panels from ranked biomarkers.

    Args:
        disease: Disease name
        ranked_biomarkers: List of biomarker names, ranked by V9 score

    Returns:
        Dictionary of panel type -> ClinicalPanel
    """
    return {
        "screening": create_screening_panel(ranked_biomarkers, disease),
        "diagnostic": create_diagnostic_panel(ranked_biomarkers, disease),
        "monitoring": create_monitoring_panel(ranked_biomarkers, disease),
        "comprehensive": create_comprehensive_panel(ranked_biomarkers, disease)
    }

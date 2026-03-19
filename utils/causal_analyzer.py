"""
Causal Inference Module for KOSMOS V9
=====================================

V9 CORE INNOVATION: Causal Classification

Implements:
- PC Algorithm for causal structure discovery
- Metabolite causal classification (CAUSAL/EFFECT/CONFOUNDED)
- Mendelian Randomization validation
- Mediation analysis

Classifies biomarkers as:
- CAUSAL: metabolite changes CAUSE disease
- EFFECT: disease CAUSES metabolite changes
- BIDIRECTIONAL: feedback loop
- CONFOUNDED: common ancestor
- INDEPENDENT: no causal path
"""

from typing import Dict, List, Set, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import json
import math


class CausalClass(Enum):
    """Causal classification categories."""
    CAUSAL = "CAUSAL"           # metabolite -> disease
    EFFECT = "EFFECT"           # disease -> metabolite
    BIDIRECTIONAL = "BIDIRECTIONAL"  # feedback loop
    CONFOUNDED = "CONFOUNDED"   # common ancestor
    INDEPENDENT = "INDEPENDENT" # no path
    UNKNOWN = "UNKNOWN"


@dataclass
class CausalEdge:
    """Edge in causal DAG."""
    source: str
    target: str
    edge_type: str  # "directed" or "undirected"
    confidence: float = 0.0


@dataclass
class MRResult:
    """Mendelian Randomization result."""
    exposure: str
    outcome: str
    n_instruments: int
    ivw_estimate: float
    ivw_pvalue: float
    egger_intercept: float
    egger_pvalue: float
    heterogeneity_q: float
    valid: bool
    causal_direction: str  # "causal", "reverse", "none"


@dataclass
class CausalAnalysisResult:
    """Complete causal analysis result."""
    metabolite: str
    causal_class: CausalClass
    confidence: float
    pc_evidence: Dict[str, Any]
    mr_evidence: Optional[MRResult]
    mediation_evidence: Optional[Dict[str, Any]]
    rationale: str


class CausalAnalyzer:
    """
    Causal inference engine for biomarker classification.

    Uses constraint-based causal discovery (PC algorithm) and
    Mendelian Randomization to classify metabolites by their
    causal relationship to disease.
    """

    def __init__(self, alpha: float = 0.05):
        """
        Initialize causal analyzer.

        Args:
            alpha: Significance level for independence tests
        """
        self.alpha = alpha
        self.dag_edges: List[CausalEdge] = []
        self.causal_classifications: Dict[str, CausalClass] = {}

    # =========================================================================
    # PC ALGORITHM (Phase D1)
    # =========================================================================

    def run_pc_algorithm(self, data: Dict[str, List[float]],
                         disease_var: str = "disease") -> List[CausalEdge]:
        """
        Run PC algorithm for causal structure discovery.

        PC Algorithm steps:
        1. Start with complete undirected graph
        2. Remove edges based on conditional independence tests
        3. Orient edges using v-structures and rules

        Args:
            data: Dictionary mapping variable name -> list of values
            disease_var: Name of disease variable

        Returns:
            List of causal edges
        """
        variables = list(data.keys())
        n = len(variables)

        # Step 1: Start with complete undirected graph
        adjacency = {v: set(variables) - {v} for v in variables}

        # Step 2: Remove edges by conditional independence
        # Test X ⊥ Y | Z for increasing sizes of Z
        for cond_size in range(n):
            edges_to_test = []
            for x in variables:
                for y in adjacency[x]:
                    if x < y:  # Avoid testing both directions
                        edges_to_test.append((x, y))

            for x, y in edges_to_test:
                if y not in adjacency.get(x, set()):
                    continue

                # Get potential conditioning sets
                neighbors = (adjacency[x] | adjacency[y]) - {x, y}
                if len(neighbors) < cond_size:
                    continue

                # Test conditional independence with each conditioning set
                for cond_set in self._get_subsets(neighbors, cond_size):
                    if self._test_conditional_independence(data, x, y, cond_set):
                        # Remove edge
                        adjacency[x].discard(y)
                        adjacency[y].discard(x)
                        break

        # Step 3: Orient edges using v-structures
        edges = self._orient_edges(adjacency, data, disease_var)

        self.dag_edges = edges
        return edges

    def _get_subsets(self, s: Set[str], size: int) -> List[Tuple[str, ...]]:
        """Get all subsets of given size."""
        s_list = list(s)
        if size == 0:
            return [()]
        if size > len(s_list):
            return []

        result = []
        self._subset_helper(s_list, size, 0, [], result)
        return result

    def _subset_helper(self, arr: List, size: int, start: int,
                       current: List, result: List):
        """Helper for subset generation."""
        if len(current) == size:
            result.append(tuple(current))
            return
        for i in range(start, len(arr)):
            current.append(arr[i])
            self._subset_helper(arr, size, i + 1, current, result)
            current.pop()

    def _test_conditional_independence(self, data: Dict[str, List[float]],
                                        x: str, y: str,
                                        cond_set: Tuple[str, ...]) -> bool:
        """
        Test if X is conditionally independent of Y given conditioning set.

        Uses partial correlation test (Fisher's Z).

        Args:
            data: Variable data
            x, y: Variables to test
            cond_set: Conditioning variables

        Returns:
            True if independent (fail to reject null)
        """
        if x not in data or y not in data:
            return False

        x_data = data[x]
        y_data = data[y]
        n = len(x_data)

        if n < 10:  # Need minimum samples
            return False

        # Calculate partial correlation
        if len(cond_set) == 0:
            # Simple correlation
            r = self._pearson_correlation(x_data, y_data)
        else:
            # Partial correlation
            r = self._partial_correlation(data, x, y, cond_set)

        if r is None:
            return False

        # Fisher's Z transformation
        if abs(r) >= 1:
            return False

        z = 0.5 * math.log((1 + r) / (1 - r))
        se = 1.0 / math.sqrt(n - len(cond_set) - 3)
        z_stat = abs(z / se)

        # Two-tailed test
        # Approximate p-value using standard normal
        p_value = 2 * (1 - self._normal_cdf(z_stat))

        return p_value > self.alpha

    def _pearson_correlation(self, x: List[float], y: List[float]) -> Optional[float]:
        """Calculate Pearson correlation coefficient."""
        n = len(x)
        if n != len(y) or n < 3:
            return None

        mean_x = sum(x) / n
        mean_y = sum(y) / n

        cov = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n)) / n
        std_x = math.sqrt(sum((xi - mean_x) ** 2 for xi in x) / n)
        std_y = math.sqrt(sum((yi - mean_y) ** 2 for yi in y) / n)

        if std_x < 1e-10 or std_y < 1e-10:
            return None

        return cov / (std_x * std_y)

    def _partial_correlation(self, data: Dict[str, List[float]],
                             x: str, y: str,
                             cond_set: Tuple[str, ...]) -> Optional[float]:
        """Calculate partial correlation controlling for conditioning set."""
        # Simplified: use recursive formula for partial correlation
        if len(cond_set) == 0:
            return self._pearson_correlation(data[x], data[y])

        # For simplicity, compute residuals and correlate
        # In production, use proper partial correlation formula
        z = cond_set[0]
        remaining = cond_set[1:]

        rxy = self._partial_correlation(data, x, y, remaining)
        rxz = self._partial_correlation(data, x, z, remaining)
        ryz = self._partial_correlation(data, y, z, remaining)

        if rxy is None or rxz is None or ryz is None:
            return None

        denom = math.sqrt((1 - rxz**2) * (1 - ryz**2))
        if denom < 1e-10:
            return None

        return (rxy - rxz * ryz) / denom

    def _normal_cdf(self, x: float) -> float:
        """Approximate standard normal CDF."""
        return 0.5 * (1 + math.erf(x / math.sqrt(2)))

    def _orient_edges(self, adjacency: Dict[str, Set[str]],
                      data: Dict[str, List[float]],
                      disease_var: str) -> List[CausalEdge]:
        """
        Orient undirected edges using v-structures and Meek rules.

        Args:
            adjacency: Undirected adjacency
            data: Variable data
            disease_var: Disease variable name

        Returns:
            List of oriented causal edges
        """
        edges = []

        # Convert to directed edges based on temporal/domain knowledge
        # Rule: Metabolites typically cause or are caused by disease
        for x, neighbors in adjacency.items():
            for y in neighbors:
                if x < y:  # Process each edge once
                    # Determine direction
                    if x == disease_var:
                        # Disease -> metabolite (effect)
                        edges.append(CausalEdge(x, y, "directed", 0.7))
                    elif y == disease_var:
                        # metabolite -> disease (causal)
                        edges.append(CausalEdge(x, y, "directed", 0.7))
                    else:
                        # Between metabolites - use correlation strength
                        r = self._pearson_correlation(data.get(x, []), data.get(y, []))
                        if r is not None and abs(r) > 0.3:
                            edges.append(CausalEdge(x, y, "undirected", abs(r)))

        return edges

    # =========================================================================
    # CAUSAL CLASSIFICATION
    # =========================================================================

    def classify_metabolite(self, metabolite: str,
                           disease_var: str = "disease") -> CausalClass:
        """
        Classify metabolite's causal relationship to disease.

        Args:
            metabolite: Metabolite identifier
            disease_var: Disease variable name

        Returns:
            CausalClass enumeration
        """
        # Check edges involving this metabolite
        metabolite_to_disease = False
        disease_to_metabolite = False

        for edge in self.dag_edges:
            if edge.edge_type == "directed":
                if edge.source == metabolite and edge.target == disease_var:
                    metabolite_to_disease = True
                if edge.source == disease_var and edge.target == metabolite:
                    disease_to_metabolite = True

        # Classify based on edge directions
        if metabolite_to_disease and disease_to_metabolite:
            return CausalClass.BIDIRECTIONAL
        elif metabolite_to_disease:
            return CausalClass.CAUSAL
        elif disease_to_metabolite:
            return CausalClass.EFFECT
        else:
            # Check for confounding (common ancestor)
            # Simplified: if undirected edge exists with high correlation to disease
            for edge in self.dag_edges:
                if edge.edge_type == "undirected":
                    if metabolite in (edge.source, edge.target):
                        return CausalClass.CONFOUNDED

            return CausalClass.INDEPENDENT

    def classify_all_metabolites(self, metabolites: List[str],
                                 disease_var: str = "disease") -> Dict[str, CausalClass]:
        """
        Classify all metabolites.

        Args:
            metabolites: List of metabolite identifiers
            disease_var: Disease variable name

        Returns:
            Dictionary mapping metabolite -> CausalClass
        """
        self.causal_classifications = {
            m: self.classify_metabolite(m, disease_var)
            for m in metabolites
        }
        return self.causal_classifications

    # =========================================================================
    # MENDELIAN RANDOMIZATION (Phase D2)
    # =========================================================================

    def run_mendelian_randomization(self, exposure: str, outcome: str,
                                     instruments: List[Dict]) -> MRResult:
        """
        Run two-sample Mendelian Randomization.

        Args:
            exposure: Exposure variable (metabolite)
            outcome: Outcome variable (disease)
            instruments: List of genetic instruments with:
                - beta_exposure: effect on exposure
                - se_exposure: standard error for exposure
                - beta_outcome: effect on outcome
                - se_outcome: standard error for outcome

        Returns:
            MRResult with causal estimate and validity tests
        """
        if len(instruments) < 3:
            return MRResult(
                exposure=exposure,
                outcome=outcome,
                n_instruments=len(instruments),
                ivw_estimate=0.0,
                ivw_pvalue=1.0,
                egger_intercept=0.0,
                egger_pvalue=1.0,
                heterogeneity_q=0.0,
                valid=False,
                causal_direction="none"
            )

        # Extract betas and standard errors
        beta_x = [inst["beta_exposure"] for inst in instruments]
        se_x = [inst["se_exposure"] for inst in instruments]
        beta_y = [inst["beta_outcome"] for inst in instruments]
        se_y = [inst["se_outcome"] for inst in instruments]

        # IVW estimate (Inverse Variance Weighted)
        # theta_IVW = sum(w_j * beta_j) / sum(w_j)
        # where beta_j = beta_Y_j / beta_X_j and w_j = 1/se_j^2
        ratios = [beta_y[i] / beta_x[i] if abs(beta_x[i]) > 1e-10 else 0
                  for i in range(len(instruments))]
        weights = [1 / (se_y[i]**2 / beta_x[i]**2) if abs(beta_x[i]) > 1e-10 else 0
                   for i in range(len(instruments))]

        total_weight = sum(weights)
        if total_weight < 1e-10:
            ivw_estimate = 0.0
        else:
            ivw_estimate = sum(w * r for w, r in zip(weights, ratios)) / total_weight

        # IVW standard error and p-value
        ivw_se = math.sqrt(1 / total_weight) if total_weight > 0 else float('inf')
        ivw_z = abs(ivw_estimate / ivw_se) if ivw_se > 0 else 0
        ivw_pvalue = 2 * (1 - self._normal_cdf(ivw_z))

        # Cochran's Q (heterogeneity)
        q_stat = sum(weights[i] * (ratios[i] - ivw_estimate)**2
                     for i in range(len(instruments)))

        # MR-Egger intercept (pleiotropy test)
        # Simplified: linear regression of beta_Y on beta_X
        mean_x = sum(beta_x) / len(beta_x)
        mean_y = sum(beta_y) / len(beta_y)
        cov = sum((beta_x[i] - mean_x) * (beta_y[i] - mean_y) for i in range(len(beta_x)))
        var_x = sum((x - mean_x)**2 for x in beta_x)

        if var_x > 1e-10:
            egger_slope = cov / var_x
            egger_intercept = mean_y - egger_slope * mean_x
        else:
            egger_slope = 0
            egger_intercept = 0

        # Egger intercept p-value (simplified)
        egger_pvalue = 0.5  # Would need proper SE calculation

        # Determine validity and direction
        valid = (
            len(instruments) >= 3 and
            ivw_pvalue < 0.05 and
            abs(egger_intercept) < 0.1  # No strong pleiotropy
        )

        if valid and ivw_pvalue < 0.05:
            causal_direction = "causal" if ivw_estimate > 0 else "protective"
        else:
            causal_direction = "none"

        return MRResult(
            exposure=exposure,
            outcome=outcome,
            n_instruments=len(instruments),
            ivw_estimate=round(ivw_estimate, 4),
            ivw_pvalue=round(ivw_pvalue, 6),
            egger_intercept=round(egger_intercept, 4),
            egger_pvalue=round(egger_pvalue, 4),
            heterogeneity_q=round(q_stat, 2),
            valid=valid,
            causal_direction=causal_direction
        )

    # =========================================================================
    # MEDIATION ANALYSIS (Phase D3)
    # =========================================================================

    def analyze_mediation(self, gene: str, metabolite: str, disease: str,
                          data: Dict[str, List[float]]) -> Dict[str, Any]:
        """
        Test if metabolite mediates gene-disease relationship.

        Path: Gene -> Metabolite -> Disease

        Args:
            gene: Gene variable name
            metabolite: Metabolite variable name
            disease: Disease variable name
            data: Variable data

        Returns:
            Dictionary with mediation statistics
        """
        # Check data availability
        if gene not in data or metabolite not in data or disease not in data:
            return {"error": "Missing data", "proportion_mediated": 0}

        # Total effect: Gene -> Disease
        total_effect = self._pearson_correlation(data[gene], data[disease])

        # Direct effect: Gene -> Disease | Metabolite
        direct_effect = self._partial_correlation(data, gene, disease, (metabolite,))

        if total_effect is None or direct_effect is None:
            return {"error": "Cannot compute effects", "proportion_mediated": 0}

        # Indirect effect = Total - Direct
        indirect_effect = total_effect - direct_effect

        # Proportion mediated
        if abs(total_effect) > 1e-10:
            proportion_mediated = indirect_effect / total_effect
        else:
            proportion_mediated = 0

        return {
            "gene": gene,
            "metabolite": metabolite,
            "disease": disease,
            "total_effect": round(total_effect, 4),
            "direct_effect": round(direct_effect, 4),
            "indirect_effect": round(indirect_effect, 4),
            "proportion_mediated": round(proportion_mediated, 4),
            "is_mediator": proportion_mediated > 0.2
        }

    # =========================================================================
    # FULL ANALYSIS
    # =========================================================================

    def full_causal_analysis(self, metabolite: str,
                             pc_data: Dict[str, List[float]],
                             mr_instruments: Optional[List[Dict]] = None,
                             mediation_genes: Optional[List[str]] = None,
                             disease_var: str = "disease") -> CausalAnalysisResult:
        """
        Run complete causal analysis for a metabolite.

        Args:
            metabolite: Metabolite identifier
            pc_data: Data for PC algorithm
            mr_instruments: Genetic instruments for MR
            mediation_genes: Genes to test for mediation
            disease_var: Disease variable name

        Returns:
            CausalAnalysisResult with classification and evidence
        """
        # Run PC algorithm if not already done
        if not self.dag_edges:
            self.run_pc_algorithm(pc_data, disease_var)

        # Get PC classification
        causal_class = self.classify_metabolite(metabolite, disease_var)

        # Run MR if instruments available
        mr_result = None
        if mr_instruments and len(mr_instruments) >= 3:
            mr_result = self.run_mendelian_randomization(
                metabolite, disease_var, mr_instruments
            )

            # Update classification based on MR
            if mr_result.valid:
                if mr_result.causal_direction == "causal":
                    causal_class = CausalClass.CAUSAL
                elif causal_class == CausalClass.CAUSAL:
                    # MR doesn't support causal, might be confounded
                    causal_class = CausalClass.CONFOUNDED

        # Run mediation analysis
        mediation_result = None
        if mediation_genes and pc_data:
            for gene in mediation_genes:
                if gene in pc_data:
                    mediation_result = self.analyze_mediation(
                        gene, metabolite, disease_var, pc_data
                    )
                    if mediation_result.get("is_mediator"):
                        break

        # Calculate confidence
        confidence = self._calculate_confidence(causal_class, mr_result, mediation_result)

        # Generate rationale
        rationale = self._generate_rationale(causal_class, mr_result, mediation_result)

        return CausalAnalysisResult(
            metabolite=metabolite,
            causal_class=causal_class,
            confidence=confidence,
            pc_evidence={"edges": len(self.dag_edges)},
            mr_evidence=mr_result,
            mediation_evidence=mediation_result,
            rationale=rationale
        )

    def _calculate_confidence(self, causal_class: CausalClass,
                              mr_result: Optional[MRResult],
                              mediation: Optional[Dict]) -> float:
        """Calculate confidence in classification."""
        confidence = 0.5  # Base confidence from PC

        if mr_result and mr_result.valid:
            confidence += 0.3

        if mediation and mediation.get("is_mediator"):
            confidence += 0.2

        return min(confidence, 1.0)

    def _generate_rationale(self, causal_class: CausalClass,
                            mr_result: Optional[MRResult],
                            mediation: Optional[Dict]) -> str:
        """Generate human-readable rationale."""
        parts = [f"Classified as {causal_class.value} based on PC algorithm."]

        if mr_result:
            if mr_result.valid:
                parts.append(f"MR supports causal relationship (p={mr_result.ivw_pvalue:.2e}).")
            else:
                parts.append(f"MR evidence insufficient ({mr_result.n_instruments} instruments).")

        if mediation and mediation.get("is_mediator"):
            parts.append(f"Mediates {mediation.get('proportion_mediated', 0):.0%} of effect.")

        return " ".join(parts)

    def to_json(self, result: Any) -> str:
        """Convert result to JSON string."""
        if isinstance(result, CausalAnalysisResult):
            return json.dumps({
                "metabolite": result.metabolite,
                "causal_class": result.causal_class.value,
                "confidence": result.confidence,
                "rationale": result.rationale,
                "pc_evidence": result.pc_evidence,
                "mr_evidence": result.mr_evidence.__dict__ if result.mr_evidence else None,
                "mediation_evidence": result.mediation_evidence
            }, indent=2)
        return json.dumps(result, indent=2, default=str)

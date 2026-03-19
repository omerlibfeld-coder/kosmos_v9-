"""
Control Theory Module for KOSMOS V9
===================================

V9 CORE INNOVATION: Observability Analysis

Implements:
- Network Controllability (Liu et al. Nature 2011)
- Network Observability (dual of controllability)
- Observability Gramian computation
- Optimal sensor panel design

Key insight: Observability is the dual of controllability.
Sensor nodes = driver nodes of transposed network.
"""

from typing import Dict, List, Set, Tuple, Optional, Any
from dataclasses import dataclass, field
import json


@dataclass
class ControlAnalysisResult:
    """Result of controllability analysis."""
    driver_nodes: List[str]
    driver_fraction: float
    control_centrality: Dict[str, float]
    network_stats: Dict[str, Any]


@dataclass
class ObservabilityResult:
    """Result of observability analysis."""
    sensor_nodes: List[str]
    sensor_fraction: float
    observability_scores: Dict[str, float]
    optimal_panel: List[str]
    panel_observability: float
    gramian_eigenvalues: Optional[List[float]] = None


class ControlTheoryAnalyzer:
    """
    Control-theoretic biomarker selection.

    Uses structural controllability (Liu et al. Nature 2011) to find:
    - Driver nodes: nodes needed to control the network
    - Sensor nodes: nodes that can observe the network state

    The key V9 innovation is using observability analysis to identify
    metabolites that best reveal the disease state.
    """

    def __init__(self):
        """Initialize the analyzer."""
        self.network = None
        self.nodes = []
        self.edges = []

    def build_network_from_reactions(self, reactions: List[Dict]) -> None:
        """
        Build directed graph from metabolic reactions.

        Args:
            reactions: List of reaction dictionaries with:
                - substrates: list of metabolite IDs
                - products: list of metabolite IDs
                - reversible: bool
        """
        nodes = set()
        edges = []

        for reaction in reactions:
            substrates = reaction.get("substrates", [])
            products = reaction.get("products", [])
            reversible = reaction.get("reversible", False)

            nodes.update(substrates)
            nodes.update(products)

            # Add edges from substrates to products
            for s in substrates:
                for p in products:
                    edges.append((s, p))

            # Add reverse edges if reversible
            if reversible:
                for p in products:
                    for s in substrates:
                        edges.append((p, s))

        self.nodes = list(nodes)
        self.edges = edges
        self.network = {
            "nodes": self.nodes,
            "edges": self.edges,
            "n_nodes": len(self.nodes),
            "n_edges": len(self.edges)
        }

    def build_network_from_adjacency(self, adjacency: Dict[str, List[str]]) -> None:
        """
        Build network from adjacency list.

        Args:
            adjacency: Dictionary mapping node -> list of neighbors
        """
        nodes = set()
        edges = []

        for source, targets in adjacency.items():
            nodes.add(source)
            for target in targets:
                nodes.add(target)
                edges.append((source, target))

        self.nodes = list(nodes)
        self.edges = edges
        self.network = {
            "nodes": self.nodes,
            "edges": self.edges,
            "n_nodes": len(self.nodes),
            "n_edges": len(self.edges)
        }

    # =========================================================================
    # CONTROLLABILITY ANALYSIS (Phase C1)
    # =========================================================================

    def analyze_controllability(self) -> ControlAnalysisResult:
        """
        Find driver nodes using structural controllability.

        Algorithm (Liu et al. Nature 2011):
        1. Create bipartite graph representation
        2. Find maximum bipartite matching
        3. Unmatched nodes = driver nodes

        Returns:
            ControlAnalysisResult with driver nodes and control centrality
        """
        if not self.nodes:
            raise ValueError("Network not built. Call build_network_* first.")

        # Build bipartite graph for matching
        # Left nodes: sources, Right nodes: targets
        left_nodes = set()
        right_nodes = set()
        bipartite_edges = []

        for source, target in self.edges:
            left_id = f"L_{source}"
            right_id = f"R_{target}"
            left_nodes.add(left_id)
            right_nodes.add(right_id)
            bipartite_edges.append((left_id, right_id))

        # Find maximum matching using greedy algorithm
        # (In production, use Hopcroft-Karp for efficiency)
        matching = self._maximum_matching(left_nodes, right_nodes, bipartite_edges)

        # Matched right nodes
        matched_right = set(matching.values())

        # Driver nodes = nodes whose corresponding right node is unmatched
        # A node is a driver if we can't control it via an incoming edge
        all_right_for_nodes = {f"R_{node}" for node in self.nodes}
        unmatched_right = all_right_for_nodes - matched_right

        driver_nodes = [node for node in self.nodes if f"R_{node}" in unmatched_right]

        # Compute control centrality
        control_centrality = self._compute_control_centrality(driver_nodes)

        driver_fraction = len(driver_nodes) / len(self.nodes) if self.nodes else 0

        return ControlAnalysisResult(
            driver_nodes=driver_nodes,
            driver_fraction=round(driver_fraction, 4),
            control_centrality=control_centrality,
            network_stats={
                "n_nodes": len(self.nodes),
                "n_edges": len(self.edges),
                "n_drivers": len(driver_nodes)
            }
        )

    def _maximum_matching(self, left: Set[str], right: Set[str],
                          edges: List[Tuple[str, str]]) -> Dict[str, str]:
        """
        Find maximum bipartite matching using greedy algorithm.

        Args:
            left: Set of left nodes
            right: Set of right nodes
            edges: List of (left, right) edges

        Returns:
            Dictionary mapping left node -> matched right node
        """
        # Build adjacency list
        adj = {l: [] for l in left}
        for l, r in edges:
            if l in adj:
                adj[l].append(r)

        matching = {}  # left -> right
        reverse_matching = {}  # right -> left

        for left_node in left:
            # Try to find augmenting path
            visited = set()
            if self._dfs_augment(left_node, adj, matching, reverse_matching, visited):
                pass  # Matching updated in DFS

        return matching

    def _dfs_augment(self, node: str, adj: Dict, matching: Dict,
                     reverse_matching: Dict, visited: Set) -> bool:
        """DFS to find augmenting path."""
        for neighbor in adj.get(node, []):
            if neighbor in visited:
                continue
            visited.add(neighbor)

            # If neighbor is unmatched, or we can find augmenting path
            if neighbor not in reverse_matching or \
               self._dfs_augment(reverse_matching[neighbor], adj, matching, reverse_matching, visited):
                matching[node] = neighbor
                reverse_matching[neighbor] = node
                return True

        return False

    def _compute_control_centrality(self, driver_nodes: List[str]) -> Dict[str, float]:
        """
        Compute control centrality for each node.

        Control centrality = change in driver set size if node is removed.
        """
        centrality = {}
        base_drivers = len(driver_nodes)

        for node in self.nodes:
            # Approximate: nodes that are drivers have high centrality
            # Nodes connected to many drivers also have high centrality
            if node in driver_nodes:
                centrality[node] = 1.0
            else:
                # Count connections to driver nodes
                driver_connections = sum(
                    1 for s, t in self.edges
                    if (s == node and t in driver_nodes) or (t == node and s in driver_nodes)
                )
                centrality[node] = min(driver_connections / max(base_drivers, 1), 0.9)

        return centrality

    # =========================================================================
    # OBSERVABILITY ANALYSIS (Phase C2) - V9 CORE INNOVATION
    # =========================================================================

    def analyze_observability(self) -> ObservabilityResult:
        """
        Find sensor nodes using observability analysis.

        Key insight: Observability is the DUAL of controllability.
        Sensor nodes in original network = driver nodes of transposed network.

        Returns:
            ObservabilityResult with sensor nodes and observability scores
        """
        if not self.nodes:
            raise ValueError("Network not built. Call build_network_* first.")

        # Transpose the network (reverse all edges)
        transposed_edges = [(t, s) for s, t in self.edges]

        # Save original edges
        original_edges = self.edges

        # Apply controllability to transposed network
        self.edges = transposed_edges
        control_result = self.analyze_controllability()

        # Restore original edges
        self.edges = original_edges

        # Sensor nodes = driver nodes of transposed network
        sensor_nodes = control_result.driver_nodes

        # Compute observability scores (based on control centrality in transposed)
        observability_scores = control_result.control_centrality

        # Normalize scores to 0-1 range
        if observability_scores:
            max_score = max(observability_scores.values())
            if max_score > 0:
                observability_scores = {
                    k: round(v / max_score, 4) for k, v in observability_scores.items()
                }

        sensor_fraction = len(sensor_nodes) / len(self.nodes) if self.nodes else 0

        return ObservabilityResult(
            sensor_nodes=sensor_nodes,
            sensor_fraction=round(sensor_fraction, 4),
            observability_scores=observability_scores,
            optimal_panel=[],  # Will be set by design_optimal_panel
            panel_observability=0.0
        )

    def compute_observability_gramian(self, A_matrix: Optional[List[List[float]]] = None,
                                       C_matrix: Optional[List[List[float]]] = None) -> List[float]:
        """
        Compute observability Gramian eigenvalues.

        The observability Gramian W_o satisfies:
        A^T * W_o + W_o * A + C^T * C = 0

        Eigenvalues indicate how well each state can be observed.

        Note: This requires numerical matrices. If not provided,
        returns approximate scores based on network structure.

        Args:
            A_matrix: System dynamics matrix
            C_matrix: Output matrix

        Returns:
            List of eigenvalues (observability measures)
        """
        # If matrices not provided, use structural approximation
        if A_matrix is None or C_matrix is None:
            # Approximate using in-degree as observability proxy
            in_degree = {node: 0 for node in self.nodes}
            for s, t in self.edges:
                in_degree[t] = in_degree.get(t, 0) + 1

            max_degree = max(in_degree.values()) if in_degree else 1
            return [in_degree.get(node, 0) / max_degree for node in self.nodes]

        # With matrices, solve Lyapunov equation
        # A^T * W + W * A = -C^T * C
        try:
            import numpy as np
            from scipy.linalg import solve_continuous_lyapunov

            A = np.array(A_matrix)
            C = np.array(C_matrix)

            # Solve Lyapunov equation
            Q = -C.T @ C
            W_o = solve_continuous_lyapunov(A.T, Q)

            # Return eigenvalues
            eigenvalues = np.linalg.eigvals(W_o)
            return [float(np.real(e)) for e in eigenvalues]

        except ImportError:
            # Fall back to structural approximation
            return self.compute_observability_gramian(None, None)

    # =========================================================================
    # OPTIMAL PANEL DESIGN
    # =========================================================================

    def design_optimal_panel(self, observability_scores: Dict[str, float],
                             blood_detectable: Set[str],
                             target_observability: float = 0.95,
                             max_panel_size: int = 15) -> Tuple[List[str], float]:
        """
        Design optimal sensor panel using greedy selection.

        Selects metabolites that maximize network observability
        while constraining to blood-detectable markers.

        Args:
            observability_scores: Dict mapping metabolite -> observability score
            blood_detectable: Set of blood-detectable metabolite IDs
            target_observability: Target total observability (0-1)
            max_panel_size: Maximum panel size

        Returns:
            Tuple of (panel metabolites, achieved observability)
        """
        # Filter to blood-detectable only
        candidates = {
            m: score for m, score in observability_scores.items()
            if m in blood_detectable
        }

        if not candidates:
            # Fall back to all candidates if no blood-detectable filter match
            candidates = observability_scores

        # Sort by observability score (descending)
        sorted_candidates = sorted(candidates.items(), key=lambda x: x[1], reverse=True)

        # Greedy selection
        panel = []
        current_observability = 0.0

        for metabolite, score in sorted_candidates:
            if len(panel) >= max_panel_size:
                break

            # Add metabolite to panel
            panel.append(metabolite)

            # Update observability (simplified: use max of scores as proxy)
            # In production, would compute actual observability from Gramian
            current_observability = self._compute_panel_observability(panel, observability_scores)

            if current_observability >= target_observability:
                break

        return panel, round(current_observability, 4)

    def _compute_panel_observability(self, panel: List[str],
                                     scores: Dict[str, float]) -> float:
        """
        Compute total observability for a panel.

        Simplified model: observability increases with diminishing returns
        as more sensors are added.
        """
        if not panel:
            return 0.0

        # Get scores for panel members
        panel_scores = [scores.get(m, 0) for m in panel]

        # Model: total observability with diminishing returns
        # First sensor contributes fully, subsequent ones contribute less
        total = 0.0
        for i, score in enumerate(sorted(panel_scores, reverse=True)):
            # Diminishing returns: each additional sensor contributes less
            weight = 1.0 / (i + 1)
            total += score * weight

        # Normalize to 0-1 range (asymptotic to 1)
        return min(total / (1 + 0.5 * len(panel)), 1.0)

    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================

    def get_sensor_rankings(self, obs_result: ObservabilityResult,
                           top_n: int = 20) -> List[Dict]:
        """
        Get ranked list of sensor nodes.

        Args:
            obs_result: ObservabilityResult from analyze_observability
            top_n: Number of top sensors to return

        Returns:
            List of dictionaries with sensor node details
        """
        scores = obs_result.observability_scores
        sorted_sensors = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

        return [
            {
                "rank": i + 1,
                "metabolite": m,
                "observability_score": score,
                "is_sensor_node": m in obs_result.sensor_nodes
            }
            for i, (m, score) in enumerate(sorted_sensors)
        ]

    def to_json(self, result: Any) -> str:
        """Convert result to JSON string."""
        if hasattr(result, '__dict__'):
            return json.dumps(result.__dict__, indent=2)
        return json.dumps(result, indent=2)

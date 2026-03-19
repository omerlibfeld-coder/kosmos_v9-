"""
Network Builder Module for KOSMOS V9
====================================

Constructs metabolic and pathway networks for analysis.

Features:
- Build networks from KEGG pathways
- Build networks from metabolic reactions
- Calculate network statistics
- Export for visualization
"""

from typing import Dict, List, Set, Tuple, Optional, Any
from dataclasses import dataclass
import json


@dataclass
class NetworkNode:
    """Node in biological network."""
    id: str
    name: str
    node_type: str  # "metabolite", "gene", "protein", "pathway"
    properties: Dict[str, Any] = None

    def __post_init__(self):
        if self.properties is None:
            self.properties = {}


@dataclass
class NetworkEdge:
    """Edge in biological network."""
    source: str
    target: str
    edge_type: str  # "reaction", "interaction", "regulation", "crosstalk"
    weight: float = 1.0
    properties: Dict[str, Any] = None

    def __post_init__(self):
        if self.properties is None:
            self.properties = {}


@dataclass
class Network:
    """Complete biological network."""
    nodes: List[NetworkNode]
    edges: List[NetworkEdge]
    metadata: Dict[str, Any]

    @property
    def n_nodes(self) -> int:
        return len(self.nodes)

    @property
    def n_edges(self) -> int:
        return len(self.edges)

    def get_adjacency(self) -> Dict[str, List[str]]:
        """Get adjacency list representation."""
        adj = {node.id: [] for node in self.nodes}
        for edge in self.edges:
            if edge.source in adj:
                adj[edge.source].append(edge.target)
        return adj


class NetworkBuilder:
    """
    Builds biological networks from various data sources.
    """

    def __init__(self):
        """Initialize network builder."""
        self.nodes: Dict[str, NetworkNode] = {}
        self.edges: List[NetworkEdge] = []
        self.metadata: Dict[str, Any] = {}

    def clear(self):
        """Clear current network."""
        self.nodes = {}
        self.edges = []
        self.metadata = {}

    # =========================================================================
    # BUILD FROM KEGG
    # =========================================================================

    def build_from_kegg_pathways(self, pathways: List[Dict],
                                  include_genes: bool = True) -> Network:
        """
        Build network from KEGG pathway data.

        Args:
            pathways: List of pathway dictionaries with:
                - pathway_id: KEGG pathway ID
                - name: Pathway name
                - genes: List of gene IDs
                - compounds: List of compound IDs
            include_genes: Whether to include gene nodes

        Returns:
            Network with pathway and compound nodes
        """
        self.clear()

        # Add pathway nodes
        for pathway in pathways:
            pathway_id = pathway.get("pathway_id", pathway.get("id", ""))
            self._add_node(
                node_id=pathway_id,
                name=pathway.get("name", pathway_id),
                node_type="pathway",
                properties={"genes": pathway.get("genes", [])}
            )

            # Add compound nodes and edges
            for compound in pathway.get("compounds", []):
                self._add_node(
                    node_id=compound,
                    name=compound,
                    node_type="metabolite"
                )
                self._add_edge(
                    source=pathway_id,
                    target=compound,
                    edge_type="contains"
                )

            # Add gene nodes if requested
            if include_genes:
                for gene in pathway.get("genes", []):
                    self._add_node(
                        node_id=gene,
                        name=gene,
                        node_type="gene"
                    )
                    self._add_edge(
                        source=pathway_id,
                        target=gene,
                        edge_type="contains"
                    )

        # Add crosstalk edges between pathways
        self._add_pathway_crosstalk(pathways)

        self.metadata = {
            "source": "KEGG",
            "n_pathways": len(pathways),
            "include_genes": include_genes
        }

        return self.build()

    def _add_pathway_crosstalk(self, pathways: List[Dict]):
        """Add edges between pathways that share genes/compounds."""
        pathway_ids = [p.get("pathway_id", p.get("id", "")) for p in pathways]

        for i, p1 in enumerate(pathways):
            for p2 in pathways[i+1:]:
                p1_id = p1.get("pathway_id", p1.get("id", ""))
                p2_id = p2.get("pathway_id", p2.get("id", ""))

                # Check shared genes
                genes1 = set(p1.get("genes", []))
                genes2 = set(p2.get("genes", []))
                shared_genes = genes1 & genes2

                # Check shared compounds
                compounds1 = set(p1.get("compounds", []))
                compounds2 = set(p2.get("compounds", []))
                shared_compounds = compounds1 & compounds2

                if shared_genes or shared_compounds:
                    weight = len(shared_genes) * 2 + len(shared_compounds)
                    self._add_edge(
                        source=p1_id,
                        target=p2_id,
                        edge_type="crosstalk",
                        weight=float(weight),
                        properties={
                            "shared_genes": list(shared_genes),
                            "shared_compounds": list(shared_compounds)
                        }
                    )

    # =========================================================================
    # BUILD FROM REACTIONS
    # =========================================================================

    def build_from_reactions(self, reactions: List[Dict]) -> Network:
        """
        Build metabolic network from reactions.

        Args:
            reactions: List of reaction dictionaries with:
                - reaction_id: Reaction identifier
                - substrates: List of substrate metabolite IDs
                - products: List of product metabolite IDs
                - enzymes: List of enzyme gene IDs (optional)
                - reversible: Boolean (optional)

        Returns:
            Network with metabolites as nodes and reactions as edges
        """
        self.clear()

        for reaction in reactions:
            rxn_id = reaction.get("reaction_id", reaction.get("id", ""))
            substrates = reaction.get("substrates", [])
            products = reaction.get("products", [])
            reversible = reaction.get("reversible", False)

            # Add metabolite nodes
            for metabolite in substrates + products:
                self._add_node(
                    node_id=metabolite,
                    name=metabolite,
                    node_type="metabolite"
                )

            # Add reaction edges (substrate -> product)
            for substrate in substrates:
                for product in products:
                    self._add_edge(
                        source=substrate,
                        target=product,
                        edge_type="reaction",
                        properties={"reaction_id": rxn_id}
                    )

                    # Add reverse edge if reversible
                    if reversible:
                        self._add_edge(
                            source=product,
                            target=substrate,
                            edge_type="reaction",
                            properties={"reaction_id": rxn_id, "reverse": True}
                        )

        self.metadata = {
            "source": "reactions",
            "n_reactions": len(reactions)
        }

        return self.build()

    # =========================================================================
    # BUILD FROM PPI
    # =========================================================================

    def build_from_ppi(self, interactions: List[Dict]) -> Network:
        """
        Build protein-protein interaction network.

        Args:
            interactions: List of interaction dictionaries with:
                - protein_a: First protein
                - protein_b: Second protein
                - score: Interaction confidence (optional)

        Returns:
            Network with proteins as nodes
        """
        self.clear()

        for interaction in interactions:
            protein_a = interaction.get("protein_a", "")
            protein_b = interaction.get("protein_b", "")
            score = interaction.get("score", 1.0)

            if not protein_a or not protein_b:
                continue

            self._add_node(node_id=protein_a, name=protein_a, node_type="protein")
            self._add_node(node_id=protein_b, name=protein_b, node_type="protein")

            self._add_edge(
                source=protein_a,
                target=protein_b,
                edge_type="interaction",
                weight=float(score) if isinstance(score, (int, float)) else 1.0
            )

        self.metadata = {
            "source": "PPI",
            "n_interactions": len(interactions)
        }

        return self.build()

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    def _add_node(self, node_id: str, name: str, node_type: str,
                  properties: Dict = None):
        """Add node if not exists."""
        if node_id not in self.nodes:
            self.nodes[node_id] = NetworkNode(
                id=node_id,
                name=name,
                node_type=node_type,
                properties=properties or {}
            )

    def _add_edge(self, source: str, target: str, edge_type: str,
                  weight: float = 1.0, properties: Dict = None):
        """Add edge."""
        self.edges.append(NetworkEdge(
            source=source,
            target=target,
            edge_type=edge_type,
            weight=weight,
            properties=properties or {}
        ))

    def build(self) -> Network:
        """Build and return the network."""
        return Network(
            nodes=list(self.nodes.values()),
            edges=self.edges,
            metadata=self.metadata
        )

    # =========================================================================
    # NETWORK STATISTICS
    # =========================================================================

    def calculate_statistics(self, network: Network) -> Dict[str, Any]:
        """
        Calculate network statistics.

        Args:
            network: Network to analyze

        Returns:
            Dictionary with network statistics
        """
        # Build adjacency for analysis
        adj = network.get_adjacency()

        # Calculate degrees
        out_degree = {node: len(neighbors) for node, neighbors in adj.items()}
        in_degree = {node: 0 for node in adj}
        for neighbors in adj.values():
            for neighbor in neighbors:
                if neighbor in in_degree:
                    in_degree[neighbor] += 1

        total_degree = {node: out_degree.get(node, 0) + in_degree.get(node, 0)
                       for node in adj}

        # Statistics
        n = network.n_nodes
        m = network.n_edges

        avg_degree = sum(total_degree.values()) / n if n > 0 else 0
        max_degree = max(total_degree.values()) if total_degree else 0
        density = m / (n * (n - 1)) if n > 1 else 0

        # Hub nodes (top 10% by degree)
        sorted_nodes = sorted(total_degree.items(), key=lambda x: x[1], reverse=True)
        n_hubs = max(1, n // 10)
        hubs = [node for node, _ in sorted_nodes[:n_hubs]]

        return {
            "n_nodes": n,
            "n_edges": m,
            "avg_degree": round(avg_degree, 2),
            "max_degree": max_degree,
            "density": round(density, 4),
            "hub_nodes": hubs,
            "degree_distribution": total_degree
        }

    # =========================================================================
    # EXPORT
    # =========================================================================

    def to_json(self, network: Network) -> str:
        """Export network to JSON."""
        return json.dumps({
            "nodes": [
                {
                    "id": n.id,
                    "name": n.name,
                    "type": n.node_type,
                    "properties": n.properties
                }
                for n in network.nodes
            ],
            "edges": [
                {
                    "source": e.source,
                    "target": e.target,
                    "type": e.edge_type,
                    "weight": e.weight,
                    "properties": e.properties
                }
                for e in network.edges
            ],
            "metadata": network.metadata
        }, indent=2)

    def to_adjacency_list(self, network: Network) -> Dict[str, List[str]]:
        """Export as adjacency list."""
        return network.get_adjacency()

    def to_edge_list(self, network: Network) -> List[Tuple[str, str, float]]:
        """Export as edge list with weights."""
        return [(e.source, e.target, e.weight) for e in network.edges]

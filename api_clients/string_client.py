"""
STRING API Client for KOSMOS V9
===============================

Queries STRING database for:
- Protein-protein interactions
- Interaction networks
- Functional enrichment

STRING API: https://string-db.org/help/api/
"""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient, APIResponse


class STRINGClient(BaseAPIClient):
    """
    Client for STRING protein-protein interaction database.

    Used for pathway crosstalk analysis (Block A) and network analysis.
    """

    BASE_URL = "https://string-db.org/api"
    RATE_LIMIT = 0.5

    # =========================================================================
    # INTERACTION QUERIES
    # =========================================================================

    def get_interactions(self, proteins: List[str], species: int = 9606,
                        required_score: int = 400) -> APIResponse:
        """
        Get protein-protein interactions.

        Args:
            proteins: List of protein identifiers (gene symbols or STRING IDs)
            species: NCBI taxonomy ID (9606 = human)
            required_score: Minimum interaction score (0-1000)

        Returns:
            APIResponse with interaction network
        """
        params = {
            "identifiers": "%0d".join(proteins),  # URL-encoded newline
            "species": species,
            "required_score": required_score,
            "caller_identity": "kosmos_v9"
        }

        response = self._get("/json/network", params=params)

        if response.success and response.data:
            try:
                interactions = []
                for item in response.data:
                    interactions.append({
                        "protein_a": item.get("preferredName_A"),
                        "protein_b": item.get("preferredName_B"),
                        "string_id_a": item.get("stringId_A"),
                        "string_id_b": item.get("stringId_B"),
                        "combined_score": item.get("score"),
                        "nscore": item.get("nscore"),
                        "fscore": item.get("fscore"),
                        "pscore": item.get("pscore"),
                        "ascore": item.get("ascore"),
                        "escore": item.get("escore"),
                        "dscore": item.get("dscore"),
                        "tscore": item.get("tscore")
                    })
                response.data = {
                    "proteins": proteins,
                    "species": species,
                    "interaction_count": len(interactions),
                    "interactions": interactions
                }
            except Exception as e:
                response.data = {"raw": response.data, "parse_error": str(e)}

        return response

    def get_interaction_partners(self, protein: str, species: int = 9606,
                                 limit: int = 50, required_score: int = 400) -> APIResponse:
        """
        Get interaction partners for a single protein.

        Args:
            protein: Protein identifier
            species: NCBI taxonomy ID
            limit: Maximum number of partners
            required_score: Minimum interaction score

        Returns:
            APIResponse with interaction partners
        """
        params = {
            "identifiers": protein,
            "species": species,
            "limit": limit,
            "required_score": required_score,
            "caller_identity": "kosmos_v9"
        }

        response = self._get("/json/interaction_partners", params=params)

        if response.success and response.data:
            try:
                partners = []
                for item in response.data:
                    partners.append({
                        "protein": item.get("preferredName_B") if item.get("preferredName_A") == protein else item.get("preferredName_A"),
                        "score": item.get("score")
                    })
                response.data = {
                    "query_protein": protein,
                    "partner_count": len(partners),
                    "partners": partners
                }
            except Exception as e:
                response.data = {"raw": response.data, "parse_error": str(e)}

        return response

    # =========================================================================
    # IDENTIFIER MAPPING
    # =========================================================================

    def resolve_identifiers(self, identifiers: List[str], species: int = 9606) -> APIResponse:
        """
        Map identifiers to STRING IDs.

        Args:
            identifiers: List of gene symbols or other IDs
            species: NCBI taxonomy ID

        Returns:
            APIResponse with STRING ID mappings
        """
        params = {
            "identifiers": "%0d".join(identifiers),
            "species": species,
            "caller_identity": "kosmos_v9"
        }

        response = self._get("/json/get_string_ids", params=params)

        if response.success and response.data:
            try:
                mappings = {}
                for item in response.data:
                    query = item.get("queryItem")
                    mappings[query] = {
                        "string_id": item.get("stringId"),
                        "preferred_name": item.get("preferredName"),
                        "annotation": item.get("annotation")
                    }
                response.data = mappings
            except Exception as e:
                response.data = {"raw": response.data, "parse_error": str(e)}

        return response

    # =========================================================================
    # ENRICHMENT ANALYSIS
    # =========================================================================

    def get_enrichment(self, proteins: List[str], species: int = 9606) -> APIResponse:
        """
        Get functional enrichment for a set of proteins.

        Args:
            proteins: List of protein identifiers
            species: NCBI taxonomy ID

        Returns:
            APIResponse with enrichment results (GO, KEGG, etc.)
        """
        params = {
            "identifiers": "%0d".join(proteins),
            "species": species,
            "caller_identity": "kosmos_v9"
        }

        response = self._get("/json/enrichment", params=params)

        if response.success and response.data:
            try:
                enrichments = {
                    "GO_Process": [],
                    "GO_Function": [],
                    "GO_Component": [],
                    "KEGG": [],
                    "Reactome": [],
                    "other": []
                }

                for item in response.data:
                    category = item.get("category", "other")
                    entry = {
                        "term": item.get("term"),
                        "description": item.get("description"),
                        "p_value": item.get("p_value"),
                        "fdr": item.get("fdr"),
                        "gene_count": item.get("number_of_genes"),
                        "genes": item.get("inputGenes", "").split(",") if item.get("inputGenes") else []
                    }

                    if category == "Process":
                        enrichments["GO_Process"].append(entry)
                    elif category == "Function":
                        enrichments["GO_Function"].append(entry)
                    elif category == "Component":
                        enrichments["GO_Component"].append(entry)
                    elif category == "KEGG":
                        enrichments["KEGG"].append(entry)
                    elif category == "Reactome":
                        enrichments["Reactome"].append(entry)
                    else:
                        enrichments["other"].append(entry)

                response.data = enrichments
            except Exception as e:
                response.data = {"raw": response.data, "parse_error": str(e)}

        return response

    # =========================================================================
    # NETWORK ANALYSIS
    # =========================================================================

    def get_network_image(self, proteins: List[str], species: int = 9606) -> str:
        """
        Get URL for network visualization image.

        Args:
            proteins: List of protein identifiers
            species: NCBI taxonomy ID

        Returns:
            URL to network image
        """
        identifiers = "%0d".join(proteins)
        return f"{self.BASE_URL}/image/network?identifiers={identifiers}&species={species}"

    def calculate_network_stats(self, proteins: List[str], species: int = 9606) -> APIResponse:
        """
        Calculate network statistics for a protein set.

        Args:
            proteins: List of protein identifiers
            species: NCBI taxonomy ID

        Returns:
            APIResponse with network statistics
        """
        response = self.get_interactions(proteins, species)

        if response.success and isinstance(response.data, dict):
            interactions = response.data.get("interactions", [])
            proteins_in_network = set()

            for interaction in interactions:
                proteins_in_network.add(interaction.get("protein_a"))
                proteins_in_network.add(interaction.get("protein_b"))

            # Calculate basic stats
            n_nodes = len(proteins_in_network)
            n_edges = len(interactions)
            density = 2 * n_edges / (n_nodes * (n_nodes - 1)) if n_nodes > 1 else 0

            response.data["network_stats"] = {
                "nodes": n_nodes,
                "edges": n_edges,
                "density": round(density, 4),
                "avg_degree": round(2 * n_edges / n_nodes, 2) if n_nodes > 0 else 0
            }

        return response

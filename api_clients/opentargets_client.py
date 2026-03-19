"""
OpenTargets API Client for KOSMOS V9
====================================

Queries OpenTargets Platform GraphQL API for:
- Gene-disease associations
- Drug targets
- Evidence scores

OpenTargets API: https://platform.opentargets.org/api
"""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient, APIResponse


class OpenTargetsClient(BaseAPIClient):
    """
    Client for OpenTargets Platform.

    Uses GraphQL API for gene-disease associations.
    """

    BASE_URL = "https://api.platform.opentargets.org/api/v4/graphql"
    RATE_LIMIT = 0.2  # OpenTargets is fast

    def _graphql_query(self, query: str, variables: Optional[Dict] = None) -> APIResponse:
        """
        Execute a GraphQL query.

        Args:
            query: GraphQL query string
            variables: Query variables

        Returns:
            APIResponse with query results
        """
        return self._post("", data={
            "query": query,
            "variables": variables or {}
        })

    # =========================================================================
    # DISEASE QUERIES
    # =========================================================================

    def search_disease(self, disease_name: str, size: int = 10) -> APIResponse:
        """
        Search for diseases by name.

        Args:
            disease_name: Disease name to search
            size: Maximum number of results

        Returns:
            APIResponse with matching diseases
        """
        query = """
        query searchDisease($queryString: String!, $size: Int!) {
            search(queryString: $queryString, entityNames: ["disease"], page: {size: $size, index: 0}) {
                total
                hits {
                    id
                    name
                    description
                }
            }
        }
        """
        return self._graphql_query(query, {"queryString": disease_name, "size": size})

    def get_disease(self, disease_id: str) -> APIResponse:
        """
        Get disease details by EFO ID.

        Args:
            disease_id: EFO disease ID (e.g., "EFO_0000311")

        Returns:
            APIResponse with disease details
        """
        query = """
        query getDisease($efoId: String!) {
            disease(efoId: $efoId) {
                id
                name
                description
                synonyms
                therapeuticAreas {
                    id
                    name
                }
            }
        }
        """
        return self._graphql_query(query, {"efoId": disease_id})

    # =========================================================================
    # GENE-DISEASE ASSOCIATIONS
    # =========================================================================

    def get_disease_targets(self, disease_id: str, size: int = 100) -> APIResponse:
        """
        Get gene targets associated with a disease.

        Args:
            disease_id: EFO disease ID
            size: Maximum number of results

        Returns:
            APIResponse with associated genes and scores
        """
        query = """
        query diseaseTargets($efoId: String!, $size: Int!) {
            disease(efoId: $efoId) {
                id
                name
                associatedTargets(page: {size: $size, index: 0}) {
                    count
                    rows {
                        target {
                            id
                            approvedSymbol
                            approvedName
                            biotype
                        }
                        score
                        datatypeScores {
                            id
                            score
                        }
                    }
                }
            }
        }
        """
        response = self._graphql_query(query, {"efoId": disease_id, "size": size})

        if response.success and response.data:
            # Extract and format targets
            try:
                data = response.data.get("data", {}).get("disease", {})
                targets = []
                for row in data.get("associatedTargets", {}).get("rows", []):
                    target = row.get("target", {})
                    targets.append({
                        "gene_id": target.get("id"),
                        "symbol": target.get("approvedSymbol"),
                        "name": target.get("approvedName"),
                        "biotype": target.get("biotype"),
                        "association_score": row.get("score"),
                        "datatype_scores": row.get("datatypeScores", [])
                    })
                response.data = {
                    "disease_id": disease_id,
                    "disease_name": data.get("name"),
                    "total_targets": data.get("associatedTargets", {}).get("count", 0),
                    "targets": targets
                }
            except Exception as e:
                response.data = {"raw": response.data, "parse_error": str(e)}

        return response

    def get_target_diseases(self, gene_id: str, size: int = 100) -> APIResponse:
        """
        Get diseases associated with a gene target.

        Args:
            gene_id: Ensembl gene ID
            size: Maximum number of results

        Returns:
            APIResponse with associated diseases and scores
        """
        query = """
        query targetDiseases($ensemblId: String!, $size: Int!) {
            target(ensemblId: $ensemblId) {
                id
                approvedSymbol
                associatedDiseases(page: {size: $size, index: 0}) {
                    count
                    rows {
                        disease {
                            id
                            name
                        }
                        score
                        datatypeScores {
                            id
                            score
                        }
                    }
                }
            }
        }
        """
        return self._graphql_query(query, {"ensemblId": gene_id, "size": size})

    # =========================================================================
    # GENE QUERIES
    # =========================================================================

    def search_gene(self, gene_name: str, size: int = 10) -> APIResponse:
        """
        Search for genes by name or symbol.

        Args:
            gene_name: Gene name or symbol
            size: Maximum number of results

        Returns:
            APIResponse with matching genes
        """
        query = """
        query searchTarget($queryString: String!, $size: Int!) {
            search(queryString: $queryString, entityNames: ["target"], page: {size: $size, index: 0}) {
                total
                hits {
                    id
                    name
                    description
                }
            }
        }
        """
        return self._graphql_query(query, {"queryString": gene_name, "size": size})

    def get_gene(self, gene_id: str) -> APIResponse:
        """
        Get gene details by Ensembl ID.

        Args:
            gene_id: Ensembl gene ID

        Returns:
            APIResponse with gene details
        """
        query = """
        query getTarget($ensemblId: String!) {
            target(ensemblId: $ensemblId) {
                id
                approvedSymbol
                approvedName
                biotype
                functionDescriptions
                synonyms
                proteinAnnotations {
                    id
                    accessions
                }
            }
        }
        """
        return self._graphql_query(query, {"ensemblId": gene_id})

    # =========================================================================
    # EVIDENCE QUERIES
    # =========================================================================

    def get_evidence(self, gene_id: str, disease_id: str, size: int = 50) -> APIResponse:
        """
        Get evidence for a gene-disease association.

        Args:
            gene_id: Ensembl gene ID
            disease_id: EFO disease ID
            size: Maximum number of evidence items

        Returns:
            APIResponse with evidence items
        """
        query = """
        query getEvidence($ensemblId: String!, $efoId: String!, $size: Int!) {
            disease(efoId: $efoId) {
                evidences(ensemblIds: [$ensemblId], page: {size: $size, index: 0}) {
                    count
                    rows {
                        id
                        score
                        datasourceId
                        datatypeId
                    }
                }
            }
        }
        """
        return self._graphql_query(query, {
            "ensemblId": gene_id,
            "efoId": disease_id,
            "size": size
        })

    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================

    def get_top_disease_genes(self, disease_id: str, top_n: int = 50, min_score: float = 0.1) -> List[Dict]:
        """
        Get top genes for a disease above a score threshold.

        Args:
            disease_id: EFO disease ID
            top_n: Maximum number of genes
            min_score: Minimum association score

        Returns:
            List of gene dictionaries with scores
        """
        response = self.get_disease_targets(disease_id, size=top_n * 2)

        if response.success and isinstance(response.data, dict):
            targets = response.data.get("targets", [])
            return [t for t in targets if t.get("association_score", 0) >= min_score][:top_n]

        return []

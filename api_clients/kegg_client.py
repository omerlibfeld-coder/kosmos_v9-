"""
KEGG API Client for KOSMOS V9
=============================

Queries KEGG REST API for:
- Disease information
- Pathway data
- Compound/metabolite data
- Enzyme information
- Gene data

KEGG REST API: https://rest.kegg.jp/
"""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient, APIResponse


class KEGGClient(BaseAPIClient):
    """
    Client for KEGG (Kyoto Encyclopedia of Genes and Genomes).

    Provides access to disease, pathway, compound, and gene data.
    """

    BASE_URL = "https://rest.kegg.jp"
    RATE_LIMIT = 0.5  # KEGG rate limit: ~3 requests/second

    # =========================================================================
    # DISEASE QUERIES
    # =========================================================================

    def search_disease(self, disease_name: str) -> APIResponse:
        """
        Search for disease by name.

        Args:
            disease_name: Disease name to search

        Returns:
            APIResponse with list of matching disease IDs and names
        """
        response = self._get(f"/find/disease/{disease_name}")

        if response.success and response.data:
            # Parse KEGG list format: "ds:H00001\tDisease name"
            diseases = []
            for line in response.data.strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        diseases.append({
                            "id": parts[0].replace("ds:", ""),
                            "name": parts[1]
                        })
            response.data = diseases

        return response

    def get_disease(self, disease_id: str) -> APIResponse:
        """
        Get detailed disease information.

        Args:
            disease_id: KEGG disease ID (e.g., "H00001")

        Returns:
            APIResponse with disease details including genes, pathways
        """
        response = self._get(f"/get/ds:{disease_id}")

        if response.success and response.data:
            # Parse KEGG flat file format
            disease = self._parse_kegg_entry(response.data)
            response.data = disease

        return response

    def get_disease_genes(self, disease_id: str) -> APIResponse:
        """
        Get genes associated with a disease.

        Args:
            disease_id: KEGG disease ID

        Returns:
            APIResponse with list of gene IDs
        """
        response = self._get(f"/link/hsa/ds:{disease_id}")

        if response.success and response.data:
            genes = []
            for line in response.data.strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        genes.append(parts[1].replace("hsa:", ""))
            response.data = genes

        return response

    # =========================================================================
    # PATHWAY QUERIES
    # =========================================================================

    def search_pathway(self, query: str) -> APIResponse:
        """
        Search for pathways by keyword.

        Args:
            query: Search term

        Returns:
            APIResponse with list of matching pathways
        """
        response = self._get(f"/find/pathway/{query}")

        if response.success and response.data:
            pathways = []
            for line in response.data.strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        pathways.append({
                            "id": parts[0].replace("path:", ""),
                            "name": parts[1]
                        })
            response.data = pathways

        return response

    def get_pathway(self, pathway_id: str) -> APIResponse:
        """
        Get detailed pathway information.

        Args:
            pathway_id: KEGG pathway ID (e.g., "hsa00010")

        Returns:
            APIResponse with pathway details
        """
        response = self._get(f"/get/path:{pathway_id}")

        if response.success and response.data:
            pathway = self._parse_kegg_entry(response.data)
            response.data = pathway

        return response

    def get_pathway_genes(self, pathway_id: str) -> APIResponse:
        """
        Get genes in a pathway.

        Args:
            pathway_id: KEGG pathway ID

        Returns:
            APIResponse with list of gene IDs
        """
        response = self._get(f"/link/hsa/path:{pathway_id}")

        if response.success and response.data:
            genes = []
            for line in response.data.strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        genes.append(parts[1].replace("hsa:", ""))
            response.data = genes

        return response

    def get_pathway_compounds(self, pathway_id: str) -> APIResponse:
        """
        Get compounds in a pathway.

        Args:
            pathway_id: KEGG pathway ID

        Returns:
            APIResponse with list of compound IDs
        """
        response = self._get(f"/link/compound/path:{pathway_id}")

        if response.success and response.data:
            compounds = []
            for line in response.data.strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        compounds.append(parts[1].replace("cpd:", ""))
            response.data = compounds

        return response

    # =========================================================================
    # COMPOUND QUERIES
    # =========================================================================

    def search_compound(self, compound_name: str) -> APIResponse:
        """
        Search for compounds by name.

        Args:
            compound_name: Compound name to search

        Returns:
            APIResponse with list of matching compounds
        """
        response = self._get(f"/find/compound/{compound_name}")

        if response.success and response.data:
            compounds = []
            for line in response.data.strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        compounds.append({
                            "id": parts[0].replace("cpd:", ""),
                            "name": parts[1]
                        })
            response.data = compounds

        return response

    def get_compound(self, compound_id: str) -> APIResponse:
        """
        Get detailed compound information.

        Args:
            compound_id: KEGG compound ID (e.g., "C00001")

        Returns:
            APIResponse with compound details
        """
        response = self._get(f"/get/cpd:{compound_id}")

        if response.success and response.data:
            compound = self._parse_kegg_entry(response.data)
            response.data = compound

        return response

    # =========================================================================
    # ENZYME QUERIES
    # =========================================================================

    def get_enzyme(self, enzyme_id: str) -> APIResponse:
        """
        Get enzyme information.

        Args:
            enzyme_id: EC number (e.g., "1.1.1.1")

        Returns:
            APIResponse with enzyme details
        """
        response = self._get(f"/get/ec:{enzyme_id}")

        if response.success and response.data:
            enzyme = self._parse_kegg_entry(response.data)
            response.data = enzyme

        return response

    def get_enzyme_genes(self, enzyme_id: str) -> APIResponse:
        """
        Get genes encoding an enzyme.

        Args:
            enzyme_id: EC number

        Returns:
            APIResponse with list of gene IDs
        """
        response = self._get(f"/link/hsa/ec:{enzyme_id}")

        if response.success and response.data:
            genes = []
            for line in response.data.strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        genes.append(parts[1].replace("hsa:", ""))
            response.data = genes

        return response

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    def _parse_kegg_entry(self, text: str) -> Dict[str, Any]:
        """
        Parse KEGG flat file format into dictionary.

        Args:
            text: Raw KEGG entry text

        Returns:
            Dictionary with parsed fields
        """
        entry = {}
        current_key = None
        current_value = []

        for line in text.strip().split('\n'):
            if line.startswith(' '):
                # Continuation of previous field
                if current_key:
                    current_value.append(line.strip())
            else:
                # New field
                if current_key:
                    entry[current_key] = '\n'.join(current_value) if len(current_value) > 1 else current_value[0] if current_value else ""

                parts = line.split(None, 1)
                if parts:
                    current_key = parts[0].lower()
                    current_value = [parts[1]] if len(parts) > 1 else []

        # Don't forget the last field
        if current_key:
            entry[current_key] = '\n'.join(current_value) if len(current_value) > 1 else current_value[0] if current_value else ""

        return entry

    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================

    def get_disease_pathways(self, disease_id: str) -> APIResponse:
        """
        Get pathways associated with a disease.

        Args:
            disease_id: KEGG disease ID

        Returns:
            APIResponse with list of pathway IDs
        """
        response = self._get(f"/link/pathway/ds:{disease_id}")

        if response.success and response.data:
            pathways = []
            for line in response.data.strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        pathways.append(parts[1].replace("path:", ""))
            response.data = pathways

        return response

"""
UniProt API Client for KOSMOS V9
================================

Queries UniProt for:
- Protein information
- Gene-protein mapping
- Transporter annotations
- Functional data

UniProt API: https://www.uniprot.org/help/api
"""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient, APIResponse


class UniProtClient(BaseAPIClient):
    """
    Client for UniProt protein database.

    Used for protein annotations and transporter identification (Block E).
    """

    BASE_URL = "https://rest.uniprot.org"
    RATE_LIMIT = 0.5

    # =========================================================================
    # SEARCH QUERIES
    # =========================================================================

    def search(self, query: str, fields: Optional[List[str]] = None,
               size: int = 100, organism: str = "9606") -> APIResponse:
        """
        Search UniProt entries.

        Args:
            query: Search query (supports UniProt query syntax)
            fields: Fields to return (default: standard set)
            size: Maximum number of results
            organism: Taxonomy ID filter (9606 = human)

        Returns:
            APIResponse with matching entries
        """
        if fields is None:
            fields = [
                "accession", "id", "gene_names", "protein_name",
                "organism_name", "length", "cc_function", "cc_subcellular_location"
            ]

        params = {
            "query": f"({query}) AND (organism_id:{organism})",
            "fields": ",".join(fields),
            "format": "json",
            "size": size
        }

        response = self._get("/uniprotkb/search", params=params)

        if response.success and response.data:
            try:
                results = response.data.get("results", [])
                entries = []
                for item in results:
                    entries.append(self._parse_entry(item))
                response.data = {
                    "count": len(entries),
                    "entries": entries
                }
            except Exception as e:
                response.data = {"raw": response.data, "parse_error": str(e)}

        return response

    def get_entry(self, accession: str) -> APIResponse:
        """
        Get detailed entry by accession.

        Args:
            accession: UniProt accession (e.g., "P12345")

        Returns:
            APIResponse with entry details
        """
        response = self._get(f"/uniprotkb/{accession}.json")

        if response.success and response.data:
            try:
                response.data = self._parse_entry(response.data)
            except Exception as e:
                response.data = {"accession": accession, "parse_error": str(e)}

        return response

    # =========================================================================
    # GENE MAPPING
    # =========================================================================

    def get_protein_by_gene(self, gene_symbol: str, organism: str = "9606") -> APIResponse:
        """
        Get protein entry by gene symbol.

        Args:
            gene_symbol: Gene symbol (e.g., "TP53")
            organism: Taxonomy ID

        Returns:
            APIResponse with matching protein entry
        """
        query = f"gene:{gene_symbol}"
        return self.search(query, organism=organism, size=1)

    def map_genes_to_proteins(self, gene_symbols: List[str], organism: str = "9606") -> APIResponse:
        """
        Map multiple gene symbols to UniProt accessions.

        Args:
            gene_symbols: List of gene symbols
            organism: Taxonomy ID

        Returns:
            APIResponse with gene-to-protein mapping
        """
        mappings = {}
        for gene in gene_symbols:
            response = self.get_protein_by_gene(gene, organism)
            if response.success and isinstance(response.data, dict):
                entries = response.data.get("entries", [])
                if entries:
                    mappings[gene] = entries[0].get("accession")
                else:
                    mappings[gene] = None
            else:
                mappings[gene] = None

        return APIResponse(
            success=True,
            data={"mappings": mappings, "mapped_count": sum(1 for v in mappings.values() if v)}
        )

    # =========================================================================
    # TRANSPORTER QUERIES
    # =========================================================================

    def get_transporters(self, metabolite_name: str = None, organism: str = "9606") -> APIResponse:
        """
        Get transporter proteins (SLC and ABC families).

        Args:
            metabolite_name: Optional - filter by transported substrate
            organism: Taxonomy ID

        Returns:
            APIResponse with transporter entries
        """
        # Query for SLC and ABC transporter families
        query = "(family:SLC OR family:ABC)"
        if metabolite_name:
            query += f" AND ({metabolite_name})"

        return self.search(query, organism=organism, size=500)

    def is_transporter(self, accession: str) -> APIResponse:
        """
        Check if a protein is a transporter.

        Args:
            accession: UniProt accession

        Returns:
            APIResponse with transporter classification
        """
        response = self.get_entry(accession)

        if response.success and isinstance(response.data, dict):
            keywords = response.data.get("keywords", [])
            function = response.data.get("function", "").lower()

            is_transporter = (
                "transport" in keywords or
                "transporter" in function or
                "slc" in response.data.get("gene_name", "").lower() or
                "abc" in response.data.get("gene_name", "").lower()
            )

            response.data = {
                "accession": accession,
                "is_transporter": is_transporter,
                "transporter_type": self._classify_transporter(response.data)
            }

        return response

    # =========================================================================
    # ID MAPPING
    # =========================================================================

    def map_ids(self, ids: List[str], from_db: str, to_db: str) -> APIResponse:
        """
        Map identifiers between databases.

        Args:
            ids: List of identifiers
            from_db: Source database (e.g., "Gene_Name", "Ensembl")
            to_db: Target database (e.g., "UniProtKB")

        Returns:
            APIResponse with ID mappings
        """
        # UniProt ID mapping service
        data = {
            "from": from_db,
            "to": to_db,
            "ids": ",".join(ids)
        }

        response = self._post("/idmapping/run", data=data)
        return response

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    def _parse_entry(self, entry: Dict) -> Dict[str, Any]:
        """Parse UniProt entry JSON."""

        def get_nested(d, *keys, default=None):
            for key in keys:
                if isinstance(d, dict):
                    d = d.get(key, default)
                else:
                    return default
            return d

        # Extract gene name
        genes = entry.get("genes", [])
        gene_name = genes[0].get("geneName", {}).get("value") if genes else None

        # Extract function
        comments = entry.get("comments", [])
        function = None
        subcellular = []
        for comment in comments:
            if comment.get("commentType") == "FUNCTION":
                texts = comment.get("texts", [])
                if texts:
                    function = texts[0].get("value")
            elif comment.get("commentType") == "SUBCELLULAR LOCATION":
                locs = comment.get("subcellularLocations", [])
                for loc in locs:
                    location = loc.get("location", {}).get("value")
                    if location:
                        subcellular.append(location)

        # Extract keywords
        keywords = [kw.get("name") for kw in entry.get("keywords", [])]

        return {
            "accession": entry.get("primaryAccession"),
            "entry_name": entry.get("uniProtkbId"),
            "gene_name": gene_name,
            "protein_name": get_nested(entry, "proteinDescription", "recommendedName", "fullName", "value"),
            "organism": get_nested(entry, "organism", "scientificName"),
            "length": entry.get("sequence", {}).get("length"),
            "function": function,
            "subcellular_location": subcellular,
            "keywords": keywords
        }

    def _classify_transporter(self, entry: Dict) -> Optional[str]:
        """Classify transporter type from entry data."""
        gene_name = entry.get("gene_name", "") or ""
        keywords = entry.get("keywords", [])

        if "SLC" in gene_name.upper():
            return "SLC_transporter"
        elif "ABC" in gene_name.upper():
            return "ABC_transporter"
        elif "transport" in keywords:
            return "other_transporter"
        return None

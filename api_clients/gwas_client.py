"""
GWAS Catalog API Client for KOSMOS V9
=====================================

Queries NHGRI-EBI GWAS Catalog for:
- SNP-trait associations
- Disease-associated loci
- Genetic variants
- Study metadata

GWAS Catalog API: https://www.ebi.ac.uk/gwas/docs/api
"""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient, APIResponse


class GWASClient(BaseAPIClient):
    """
    Client for NHGRI-EBI GWAS Catalog.

    Used for genetic evidence (Block A gene discovery).
    """

    BASE_URL = "https://www.ebi.ac.uk/gwas/rest/api"
    RATE_LIMIT = 0.5

    # =========================================================================
    # ASSOCIATION QUERIES
    # =========================================================================

    def get_disease_associations(self, disease_name: str, size: int = 100) -> APIResponse:
        """
        Get GWAS associations for a disease/trait.

        Args:
            disease_name: Disease or trait name
            size: Maximum number of results

        Returns:
            APIResponse with SNP-trait associations
        """
        params = {
            "q": disease_name,
            "max": size
        }

        response = self._get("/associations/search/findByDiseaseTrait", params=params)

        if response.success and response.data:
            try:
                associations = self._parse_associations(response.data)
                response.data = {
                    "disease": disease_name,
                    "n_associations": len(associations),
                    "associations": associations
                }
            except Exception as e:
                response.data = {"disease": disease_name, "parse_error": str(e)}

        return response

    def get_gene_associations(self, gene_symbol: str, size: int = 100) -> APIResponse:
        """
        Get GWAS associations for a gene.

        Args:
            gene_symbol: Gene symbol (e.g., "TP53")
            size: Maximum number of results

        Returns:
            APIResponse with associations for the gene
        """
        params = {
            "q": gene_symbol,
            "max": size
        }

        response = self._get("/associations/search/findByGene", params=params)

        if response.success and response.data:
            try:
                associations = self._parse_associations(response.data)
                response.data = {
                    "gene": gene_symbol,
                    "n_associations": len(associations),
                    "associations": associations
                }
            except Exception as e:
                response.data = {"gene": gene_symbol, "parse_error": str(e)}

        return response

    # =========================================================================
    # SNP QUERIES
    # =========================================================================

    def get_snp(self, rsid: str) -> APIResponse:
        """
        Get information for a SNP by rsID.

        Args:
            rsid: SNP rsID (e.g., "rs12345")

        Returns:
            APIResponse with SNP details and associations
        """
        # Remove 'rs' prefix if present
        rsid = rsid.replace("rs", "")

        response = self._get(f"/singleNucleotidePolymorphisms/rs{rsid}")

        if response.success and response.data:
            try:
                snp = self._parse_snp(response.data)
                response.data = snp
            except Exception as e:
                response.data = {"rsid": f"rs{rsid}", "parse_error": str(e)}

        return response

    def get_snp_associations(self, rsid: str) -> APIResponse:
        """
        Get all associations for a SNP.

        Args:
            rsid: SNP rsID

        Returns:
            APIResponse with all trait associations
        """
        rsid = rsid.replace("rs", "")

        response = self._get(f"/singleNucleotidePolymorphisms/rs{rsid}/associations")

        if response.success and response.data:
            try:
                associations = self._parse_associations(response.data)
                response.data = {
                    "rsid": f"rs{rsid}",
                    "n_associations": len(associations),
                    "associations": associations
                }
            except Exception as e:
                response.data = {"rsid": f"rs{rsid}", "parse_error": str(e)}

        return response

    # =========================================================================
    # STUDY QUERIES
    # =========================================================================

    def search_studies(self, query: str, size: int = 50) -> APIResponse:
        """
        Search GWAS studies.

        Args:
            query: Search query
            size: Maximum number of results

        Returns:
            APIResponse with matching studies
        """
        params = {
            "q": query,
            "max": size
        }

        response = self._get("/studies/search/findByPublicationIdOrTitle", params=params)

        if response.success and response.data:
            try:
                studies = self._parse_studies(response.data)
                response.data = {
                    "query": query,
                    "n_studies": len(studies),
                    "studies": studies
                }
            except Exception as e:
                response.data = {"query": query, "parse_error": str(e)}

        return response

    # =========================================================================
    # TRAIT QUERIES
    # =========================================================================

    def get_trait(self, efo_id: str) -> APIResponse:
        """
        Get trait information by EFO ID.

        Args:
            efo_id: EFO trait ID (e.g., "EFO_0000311")

        Returns:
            APIResponse with trait details
        """
        response = self._get(f"/efoTraits/{efo_id}")

        if response.success and response.data:
            try:
                trait = {
                    "efo_id": response.data.get("shortForm"),
                    "trait": response.data.get("trait"),
                    "uri": response.data.get("uri")
                }
                response.data = trait
            except Exception as e:
                response.data = {"efo_id": efo_id, "parse_error": str(e)}

        return response

    def search_traits(self, query: str, size: int = 50) -> APIResponse:
        """
        Search traits/diseases.

        Args:
            query: Search query
            size: Maximum number of results

        Returns:
            APIResponse with matching traits
        """
        params = {
            "q": query,
            "max": size
        }

        response = self._get("/efoTraits/search/findByTrait", params=params)

        if response.success and response.data:
            try:
                embedded = response.data.get("_embedded", {})
                traits = []
                for item in embedded.get("efoTraits", []):
                    traits.append({
                        "efo_id": item.get("shortForm"),
                        "trait": item.get("trait"),
                        "uri": item.get("uri")
                    })
                response.data = {
                    "query": query,
                    "n_traits": len(traits),
                    "traits": traits
                }
            except Exception as e:
                response.data = {"query": query, "parse_error": str(e)}

        return response

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    def _parse_associations(self, data: Any) -> List[Dict]:
        """Parse associations from API response."""
        associations = []

        embedded = data.get("_embedded", data) if isinstance(data, dict) else {}
        items = embedded.get("associations", [])

        for item in items:
            # Extract p-value
            p_value = item.get("pvalue")
            if p_value:
                try:
                    p_value = float(p_value)
                except (ValueError, TypeError):
                    p_value = None

            # Extract risk allele frequency
            raf = None
            risk_alleles = item.get("riskAlleles", [])
            if risk_alleles:
                raf = risk_alleles[0].get("riskFrequency")

            # Extract genes
            genes = []
            loci = item.get("loci", [])
            for locus in loci:
                for gene in locus.get("authorReportedGenes", []):
                    gene_name = gene.get("geneName")
                    if gene_name:
                        genes.append(gene_name)

            associations.append({
                "association_id": item.get("id"),
                "p_value": p_value,
                "p_value_text": item.get("pvalueDescription"),
                "risk_allele_frequency": raf,
                "genes": genes,
                "trait": item.get("traitName"),
                "study_id": item.get("studyId"),
                "snps": [ra.get("snp", {}).get("rsId") for ra in risk_alleles if ra.get("snp")]
            })

        return associations

    def _parse_snp(self, data: Dict) -> Dict:
        """Parse SNP data from API response."""
        return {
            "rsid": data.get("rsId"),
            "chromosome": data.get("chromosomeName"),
            "position": data.get("chromosomePosition"),
            "merged": data.get("merged"),
            "functional_class": data.get("functionalClass"),
            "last_update": data.get("lastUpdateDate")
        }

    def _parse_studies(self, data: Any) -> List[Dict]:
        """Parse studies from API response."""
        studies = []

        embedded = data.get("_embedded", data) if isinstance(data, dict) else {}
        items = embedded.get("studies", [])

        for item in items:
            studies.append({
                "study_id": item.get("accessionId"),
                "title": item.get("title"),
                "publication": item.get("publicationInfo", {}).get("title"),
                "pubmed_id": item.get("publicationInfo", {}).get("pubmedId"),
                "initial_sample_size": item.get("initialSampleSize"),
                "replication_sample_size": item.get("replicationSampleSize")
            })

        return studies

    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================

    def get_significant_loci(self, disease_name: str,
                             p_threshold: float = 5e-8) -> List[Dict]:
        """
        Get genome-wide significant loci for a disease.

        Args:
            disease_name: Disease name
            p_threshold: P-value threshold (default: 5e-8)

        Returns:
            List of significant loci with gene annotations
        """
        response = self.get_disease_associations(disease_name, size=500)

        if response.success and isinstance(response.data, dict):
            associations = response.data.get("associations", [])
            significant = [
                a for a in associations
                if a.get("p_value") and a.get("p_value") < p_threshold
            ]
            return sorted(significant, key=lambda x: x.get("p_value", 1))

        return []

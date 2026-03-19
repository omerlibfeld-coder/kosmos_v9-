"""
GTEx API Client for KOSMOS V9
=============================

Queries GTEx Portal for:
- Tissue-specific gene expression
- Expression quantification
- eQTL data

GTEx Portal: https://gtexportal.org/
"""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient, APIResponse


class GTExClient(BaseAPIClient):
    """
    Client for GTEx (Genotype-Tissue Expression) Portal.

    Used for tissue expression data (Block B model extraction).
    """

    BASE_URL = "https://gtexportal.org/api/v2"
    RATE_LIMIT = 0.5

    # =========================================================================
    # GENE EXPRESSION
    # =========================================================================

    def get_gene_expression(self, gene_id: str, tissues: Optional[List[str]] = None) -> APIResponse:
        """
        Get tissue-specific gene expression.

        Args:
            gene_id: Ensembl gene ID (e.g., "ENSG00000141510")
            tissues: Optional list of tissue IDs to filter

        Returns:
            APIResponse with expression data per tissue
        """
        params = {
            "geneId": gene_id,
            "datasetId": "gtex_v8"
        }

        if tissues:
            params["tissueSiteDetailId"] = ",".join(tissues)

        response = self._get("/expression/geneExpression", params=params)

        if response.success and response.data:
            try:
                expression = self._parse_expression(response.data)
                response.data = expression
            except Exception as e:
                response.data = {"gene_id": gene_id, "parse_error": str(e)}

        return response

    def get_median_expression(self, gene_id: str) -> APIResponse:
        """
        Get median gene expression across all tissues.

        Args:
            gene_id: Ensembl gene ID

        Returns:
            APIResponse with median TPM per tissue
        """
        params = {
            "geneId": gene_id,
            "datasetId": "gtex_v8"
        }

        response = self._get("/expression/medianGeneExpression", params=params)

        if response.success and response.data:
            try:
                data = response.data.get("data", response.data)
                tissues = {}
                for item in data:
                    tissue = item.get("tissueSiteDetailId")
                    tpm = item.get("median")
                    if tissue and tpm is not None:
                        tissues[tissue] = {
                            "median_tpm": tpm,
                            "tissue_name": item.get("tissueSiteDetail", tissue)
                        }
                response.data = {
                    "gene_id": gene_id,
                    "tissue_expression": tissues,
                    "n_tissues": len(tissues)
                }
            except Exception as e:
                response.data = {"gene_id": gene_id, "parse_error": str(e)}

        return response

    def get_top_expressed_tissues(self, gene_id: str, top_n: int = 10) -> APIResponse:
        """
        Get top N tissues by expression level.

        Args:
            gene_id: Ensembl gene ID
            top_n: Number of top tissues to return

        Returns:
            APIResponse with ranked tissue list
        """
        response = self.get_median_expression(gene_id)

        if response.success and isinstance(response.data, dict):
            tissues = response.data.get("tissue_expression", {})
            sorted_tissues = sorted(
                tissues.items(),
                key=lambda x: x[1].get("median_tpm", 0),
                reverse=True
            )[:top_n]

            response.data = {
                "gene_id": gene_id,
                "top_tissues": [
                    {"tissue_id": t[0], **t[1]} for t in sorted_tissues
                ]
            }

        return response

    # =========================================================================
    # TISSUE QUERIES
    # =========================================================================

    def get_tissues(self) -> APIResponse:
        """
        Get list of all available tissues.

        Returns:
            APIResponse with tissue metadata
        """
        response = self._get("/dataset/tissueSiteDetail")

        if response.success and response.data:
            try:
                data = response.data.get("data", response.data)
                tissues = []
                for item in data:
                    tissues.append({
                        "tissue_id": item.get("tissueSiteDetailId"),
                        "tissue_name": item.get("tissueSiteDetail"),
                        "tissue_group": item.get("tissueSite"),
                        "sample_count": item.get("rnaSeqSampleCount", 0)
                    })
                response.data = {
                    "tissues": tissues,
                    "n_tissues": len(tissues)
                }
            except Exception as e:
                response.data = {"parse_error": str(e)}

        return response

    def get_kidney_tissues(self) -> List[str]:
        """Get tissue IDs for kidney-related tissues."""
        return [
            "Kidney_Cortex",
            "Kidney_Medulla"
        ]

    def get_brain_tissues(self) -> List[str]:
        """Get tissue IDs for brain-related tissues."""
        return [
            "Brain_Amygdala",
            "Brain_Anterior_cingulate_cortex_BA24",
            "Brain_Caudate_basal_ganglia",
            "Brain_Cerebellar_Hemisphere",
            "Brain_Cerebellum",
            "Brain_Cortex",
            "Brain_Frontal_Cortex_BA9",
            "Brain_Hippocampus",
            "Brain_Hypothalamus",
            "Brain_Nucleus_accumbens_basal_ganglia",
            "Brain_Putamen_basal_ganglia",
            "Brain_Spinal_cord_cervical_c-1",
            "Brain_Substantia_nigra"
        ]

    # =========================================================================
    # eQTL QUERIES
    # =========================================================================

    def get_eqtls(self, gene_id: str, tissue_id: str) -> APIResponse:
        """
        Get eQTLs for a gene in a specific tissue.

        Args:
            gene_id: Ensembl gene ID
            tissue_id: GTEx tissue ID

        Returns:
            APIResponse with eQTL data
        """
        params = {
            "geneId": gene_id,
            "tissueSiteDetailId": tissue_id,
            "datasetId": "gtex_v8"
        }

        response = self._get("/association/singleTissueEqtl", params=params)

        if response.success and response.data:
            try:
                data = response.data.get("data", response.data)
                eqtls = []
                for item in data:
                    eqtls.append({
                        "variant_id": item.get("variantId"),
                        "rs_id": item.get("snpId"),
                        "p_value": item.get("pValue"),
                        "nes": item.get("nes"),  # Normalized effect size
                        "maf": item.get("maf")
                    })
                response.data = {
                    "gene_id": gene_id,
                    "tissue_id": tissue_id,
                    "eqtls": sorted(eqtls, key=lambda x: x.get("p_value", 1)),
                    "n_eqtls": len(eqtls)
                }
            except Exception as e:
                response.data = {"gene_id": gene_id, "tissue_id": tissue_id, "parse_error": str(e)}

        return response

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    def _parse_expression(self, data: Any) -> Dict:
        """Parse expression data response."""
        if isinstance(data, dict):
            data = data.get("data", data)

        if not isinstance(data, list):
            return {"error": "Unexpected data format", "raw": data}

        expression = {}
        for item in data:
            tissue = item.get("tissueSiteDetailId")
            if tissue:
                expression[tissue] = {
                    "median_tpm": item.get("median"),
                    "n_samples": item.get("numSamples"),
                    "tissue_name": item.get("tissueSiteDetail", tissue)
                }

        return {
            "tissue_expression": expression,
            "n_tissues": len(expression)
        }

    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================

    def is_expressed_in_tissue(self, gene_id: str, tissue_id: str,
                               min_tpm: float = 1.0) -> bool:
        """
        Check if gene is expressed above threshold in a tissue.

        Args:
            gene_id: Ensembl gene ID
            tissue_id: GTEx tissue ID
            min_tpm: Minimum TPM threshold

        Returns:
            True if gene is expressed above threshold
        """
        response = self.get_median_expression(gene_id)

        if response.success and isinstance(response.data, dict):
            tissues = response.data.get("tissue_expression", {})
            tissue_data = tissues.get(tissue_id, {})
            tpm = tissue_data.get("median_tpm", 0)
            return tpm >= min_tpm

        return False

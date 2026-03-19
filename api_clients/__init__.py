"""
KOSMOS V9 API Clients
=====================

Self-contained, simplified API clients for biomarker discovery.
All clients use synchronous requests with built-in caching.

Available Clients:
- KEGGClient: Disease, pathway, compound queries
- HMDBClient: Metabolite data, blood detectability
- OpenTargetsClient: Gene-disease associations
- PubMedClient: Literature search
- STRINGClient: Protein interactions
- UniProtClient: Protein data
- GTExClient: Tissue expression
- GWASClient: SNP-trait associations
"""

from .base_client import BaseAPIClient
from .kegg_client import KEGGClient
from .hmdb_client import HMDBClient
from .opentargets_client import OpenTargetsClient
from .pubmed_client import PubMedClient
from .string_client import STRINGClient
from .uniprot_client import UniProtClient
from .gtex_client import GTExClient
from .gwas_client import GWASClient

__all__ = [
    "BaseAPIClient",
    "KEGGClient",
    "HMDBClient",
    "OpenTargetsClient",
    "PubMedClient",
    "STRINGClient",
    "UniProtClient",
    "GTExClient",
    "GWASClient",
]

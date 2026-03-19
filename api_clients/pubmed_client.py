"""
PubMed API Client for KOSMOS V9
===============================

Queries NCBI PubMed E-utilities for:
- Literature search
- Publication counts
- Citation information
- Co-occurrence analysis

PubMed E-utilities: https://www.ncbi.nlm.nih.gov/books/NBK25501/
"""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient, APIResponse
import xml.etree.ElementTree as ET


class PubMedClient(BaseAPIClient):
    """
    Client for PubMed/NCBI E-utilities.

    Used for literature evidence mining (Block F).
    """

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    RATE_LIMIT = 0.34  # NCBI limit: 3 requests/second without API key

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        """
        Initialize PubMed client.

        Args:
            api_key: NCBI API key (optional, increases rate limit to 10/sec)
        """
        super().__init__(**kwargs)
        self.api_key = api_key
        if api_key:
            self.RATE_LIMIT = 0.1  # 10 requests/second with API key

    def _add_api_key(self, params: Dict) -> Dict:
        """Add API key to request params if available."""
        if self.api_key:
            params["api_key"] = self.api_key
        return params

    # =========================================================================
    # SEARCH QUERIES
    # =========================================================================

    def search(self, query: str, max_results: int = 100, sort: str = "relevance") -> APIResponse:
        """
        Search PubMed for articles.

        Args:
            query: Search query (supports PubMed syntax)
            max_results: Maximum number of results
            sort: Sort order ("relevance" or "pub_date")

        Returns:
            APIResponse with PMIDs and search statistics
        """
        params = self._add_api_key({
            "db": "pubmed",
            "term": query,
            "retmax": max_results,
            "sort": sort,
            "retmode": "json"
        })

        response = self._get("/esearch.fcgi", params=params)

        if response.success and response.data:
            try:
                result = response.data.get("esearchresult", {})
                response.data = {
                    "count": int(result.get("count", 0)),
                    "pmids": result.get("idlist", []),
                    "query_translation": result.get("querytranslation", "")
                }
            except Exception as e:
                response.data = {"raw": response.data, "parse_error": str(e)}

        return response

    def get_article(self, pmid: str) -> APIResponse:
        """
        Get detailed article information.

        Args:
            pmid: PubMed ID

        Returns:
            APIResponse with article details
        """
        params = self._add_api_key({
            "db": "pubmed",
            "id": pmid,
            "retmode": "xml"
        })

        response = self._get("/efetch.fcgi", params=params)

        if response.success and response.data:
            try:
                article = self._parse_article_xml(response.data)
                response.data = article
            except Exception as e:
                response.data = {"pmid": pmid, "parse_error": str(e)}

        return response

    def get_articles(self, pmids: List[str]) -> APIResponse:
        """
        Get details for multiple articles.

        Args:
            pmids: List of PubMed IDs

        Returns:
            APIResponse with list of article details
        """
        params = self._add_api_key({
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml"
        })

        response = self._get("/efetch.fcgi", params=params)

        if response.success and response.data:
            try:
                articles = self._parse_articles_xml(response.data)
                response.data = articles
            except Exception as e:
                response.data = {"pmids": pmids, "parse_error": str(e)}

        return response

    # =========================================================================
    # CITATION QUERIES
    # =========================================================================

    def get_citation_count(self, pmid: str) -> APIResponse:
        """
        Get citation count for an article using eLink.

        Args:
            pmid: PubMed ID

        Returns:
            APIResponse with citation count
        """
        params = self._add_api_key({
            "dbfrom": "pubmed",
            "db": "pubmed",
            "id": pmid,
            "linkname": "pubmed_pubmed_citedin",
            "retmode": "json"
        })

        response = self._get("/elink.fcgi", params=params)

        if response.success and response.data:
            try:
                linksets = response.data.get("linksets", [])
                if linksets:
                    links = linksets[0].get("linksetdbs", [])
                    if links:
                        citing_ids = links[0].get("links", [])
                        response.data = {
                            "pmid": pmid,
                            "citation_count": len(citing_ids),
                            "citing_pmids": citing_ids[:50]  # Return first 50
                        }
                    else:
                        response.data = {"pmid": pmid, "citation_count": 0}
                else:
                    response.data = {"pmid": pmid, "citation_count": 0}
            except Exception as e:
                response.data = {"pmid": pmid, "parse_error": str(e)}

        return response

    # =========================================================================
    # CO-OCCURRENCE ANALYSIS
    # =========================================================================

    def count_cooccurrence(self, term1: str, term2: str) -> APIResponse:
        """
        Count publications mentioning both terms.

        Args:
            term1: First term (e.g., metabolite name)
            term2: Second term (e.g., disease name)

        Returns:
            APIResponse with co-occurrence count
        """
        query = f'("{term1}"[All Fields]) AND ("{term2}"[All Fields])'
        response = self.search(query, max_results=0)

        if response.success and isinstance(response.data, dict):
            response.data = {
                "term1": term1,
                "term2": term2,
                "cooccurrence_count": response.data.get("count", 0),
                "query": query
            }

        return response

    def literature_score(self, metabolite: str, disease: str) -> APIResponse:
        """
        Calculate literature evidence score for metabolite-disease pair.

        Args:
            metabolite: Metabolite name
            disease: Disease name

        Returns:
            APIResponse with literature score components
        """
        # Get co-occurrence count
        cooc_response = self.count_cooccurrence(metabolite, disease)

        # Get total publications for metabolite
        met_response = self.search(f'"{metabolite}"[All Fields]', max_results=0)

        # Get total publications for disease
        dis_response = self.search(f'"{disease}"[All Fields]', max_results=0)

        if all([cooc_response.success, met_response.success, dis_response.success]):
            cooc = cooc_response.data.get("cooccurrence_count", 0)
            met_total = met_response.data.get("count", 1)
            dis_total = dis_response.data.get("count", 1)

            # Calculate normalized score (Jaccard-like)
            union_estimate = met_total + dis_total - cooc
            score = cooc / max(union_estimate, 1) * 100

            return APIResponse(
                success=True,
                data={
                    "metabolite": metabolite,
                    "disease": disease,
                    "cooccurrence_count": cooc,
                    "metabolite_publications": met_total,
                    "disease_publications": dis_total,
                    "literature_score": round(score, 2)
                }
            )

        return APIResponse(
            success=False,
            data=None,
            error="Failed to calculate literature score"
        )

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    def _parse_article_xml(self, xml_text: str) -> Dict[str, Any]:
        """Parse single article XML."""
        root = ET.fromstring(xml_text)
        article_elem = root.find(".//PubmedArticle")

        if article_elem is None:
            return {"error": "No article found"}

        return self._extract_article_data(article_elem)

    def _parse_articles_xml(self, xml_text: str) -> List[Dict[str, Any]]:
        """Parse multiple articles XML."""
        root = ET.fromstring(xml_text)
        articles = []

        for article_elem in root.findall(".//PubmedArticle"):
            articles.append(self._extract_article_data(article_elem))

        return articles

    def _extract_article_data(self, article_elem: ET.Element) -> Dict[str, Any]:
        """Extract data from PubmedArticle element."""
        def get_text(elem, path):
            found = elem.find(path)
            return found.text if found is not None else None

        medline = article_elem.find("MedlineCitation")
        article = medline.find("Article") if medline is not None else None

        if article is None:
            return {"error": "Malformed article"}

        # Extract authors
        authors = []
        author_list = article.find("AuthorList")
        if author_list is not None:
            for author in author_list.findall("Author"):
                last_name = get_text(author, "LastName")
                fore_name = get_text(author, "ForeName")
                if last_name:
                    authors.append(f"{last_name}, {fore_name}" if fore_name else last_name)

        # Extract date
        pub_date = article.find(".//PubDate")
        year = get_text(pub_date, "Year") if pub_date is not None else None

        return {
            "pmid": get_text(medline, "PMID"),
            "title": get_text(article, "ArticleTitle"),
            "abstract": get_text(article, ".//AbstractText"),
            "authors": authors,
            "journal": get_text(article, "Journal/Title"),
            "year": year,
            "doi": get_text(article, ".//ELocationID[@EIdType='doi']")
        }

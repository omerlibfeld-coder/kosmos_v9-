"""
HMDB API Client for KOSMOS V9
=============================

Queries Human Metabolome Database for:
- Metabolite information
- Blood detectability
- Normal concentration ranges
- Biofluid locations
- Disease associations

HMDB API: https://hmdb.ca/
"""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient, APIResponse
import xml.etree.ElementTree as ET


class HMDBClient(BaseAPIClient):
    """
    Client for HMDB (Human Metabolome Database).

    Critical for blood detectability validation (Block E).
    """

    BASE_URL = "https://hmdb.ca"
    RATE_LIMIT = 1.0  # HMDB is slower, be conservative

    # =========================================================================
    # METABOLITE QUERIES
    # =========================================================================

    def search_metabolite(self, query: str) -> APIResponse:
        """
        Search for metabolites by name or identifier.

        Args:
            query: Search term (name, HMDB ID, or other identifier)

        Returns:
            APIResponse with list of matching metabolites
        """
        response = self._get("/metabolites/search", params={"query": query})

        # HMDB returns HTML for search, we need to parse it
        # For simplicity, return raw response - Claude will interpret
        return response

    def get_metabolite(self, hmdb_id: str) -> APIResponse:
        """
        Get detailed metabolite information.

        Args:
            hmdb_id: HMDB accession (e.g., "HMDB0000001")

        Returns:
            APIResponse with metabolite details including:
            - name, description
            - chemical properties
            - biofluid locations
            - normal concentrations
            - disease associations
        """
        # Normalize HMDB ID format
        if not hmdb_id.startswith("HMDB"):
            hmdb_id = f"HMDB{hmdb_id.zfill(7)}"

        response = self._get(f"/metabolites/{hmdb_id}.xml")

        if response.success and response.data:
            try:
                metabolite = self._parse_metabolite_xml(response.data)
                response.data = metabolite
            except Exception as e:
                response.data = {"raw": response.data, "parse_error": str(e)}

        return response

    def is_blood_detectable(self, hmdb_id: str) -> APIResponse:
        """
        Check if metabolite is detectable in blood/serum/plasma.

        Args:
            hmdb_id: HMDB accession

        Returns:
            APIResponse with:
            - is_detectable: bool
            - biofluids: list of biofluids where detectable
            - concentration_range: normal range in blood
        """
        response = self.get_metabolite(hmdb_id)

        if response.success and isinstance(response.data, dict):
            biofluids = response.data.get("biofluid_locations", [])
            blood_fluids = ["Blood", "Serum", "Plasma"]

            is_detectable = any(bf in biofluids for bf in blood_fluids)

            response.data = {
                "hmdb_id": hmdb_id,
                "is_detectable": is_detectable,
                "biofluids": biofluids,
                "blood_biofluids": [bf for bf in biofluids if bf in blood_fluids],
                "normal_concentrations": response.data.get("normal_concentrations", [])
            }

        return response

    def get_disease_metabolites(self, disease_name: str) -> APIResponse:
        """
        Get metabolites associated with a disease.

        Args:
            disease_name: Disease name to search

        Returns:
            APIResponse with list of associated metabolites
        """
        response = self._get("/diseases/search", params={"query": disease_name})
        return response

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    def _parse_metabolite_xml(self, xml_text: str) -> Dict[str, Any]:
        """
        Parse HMDB metabolite XML into dictionary.

        Args:
            xml_text: Raw XML response

        Returns:
            Dictionary with parsed metabolite data
        """
        root = ET.fromstring(xml_text)

        # Define namespace (HMDB uses default namespace)
        ns = {'hmdb': 'http://www.hmdb.ca'}

        # Helper to get text from element
        def get_text(path: str) -> Optional[str]:
            elem = root.find(path, ns)
            return elem.text if elem is not None else None

        # Helper to get list of texts
        def get_list(path: str) -> List[str]:
            elems = root.findall(path, ns)
            return [e.text for e in elems if e.text]

        metabolite = {
            "accession": get_text(".//hmdb:accession") or get_text("accession"),
            "name": get_text(".//hmdb:name") or get_text("name"),
            "description": get_text(".//hmdb:description") or get_text("description"),
            "chemical_formula": get_text(".//hmdb:chemical_formula") or get_text("chemical_formula"),
            "average_molecular_weight": get_text(".//hmdb:average_molecular_weight") or get_text("average_molecular_weight"),
            "smiles": get_text(".//hmdb:smiles") or get_text("smiles"),
            "inchi": get_text(".//hmdb:inchi") or get_text("inchi"),
            "inchikey": get_text(".//hmdb:inchikey") or get_text("inchikey"),

            # Biofluid locations - critical for blood detectability
            "biofluid_locations": get_list(".//hmdb:biofluid_locations/hmdb:biofluid") or get_list("biofluid_locations/biofluid"),

            # Tissue locations
            "tissue_locations": get_list(".//hmdb:tissue_locations/hmdb:tissue") or get_list("tissue_locations/tissue"),

            # Normal concentrations
            "normal_concentrations": self._parse_concentrations(root, ns),

            # Disease associations
            "diseases": self._parse_diseases(root, ns),

            # External IDs
            "kegg_id": get_text(".//hmdb:kegg_id") or get_text("kegg_id"),
            "pubchem_compound_id": get_text(".//hmdb:pubchem_compound_id") or get_text("pubchem_compound_id"),
            "chebi_id": get_text(".//hmdb:chebi_id") or get_text("chebi_id"),
        }

        return metabolite

    def _parse_concentrations(self, root: ET.Element, ns: Dict) -> List[Dict]:
        """Parse normal concentration data."""
        concentrations = []

        # Try with namespace
        conc_elems = root.findall(".//hmdb:normal_concentrations/hmdb:concentration", ns)
        if not conc_elems:
            # Try without namespace
            conc_elems = root.findall("normal_concentrations/concentration")

        for conc in conc_elems:
            try:
                biofluid = conc.find("hmdb:biofluid", ns) or conc.find("biofluid")
                value = conc.find("hmdb:concentration_value", ns) or conc.find("concentration_value")
                units = conc.find("hmdb:concentration_units", ns) or conc.find("concentration_units")

                concentrations.append({
                    "biofluid": biofluid.text if biofluid is not None else None,
                    "value": value.text if value is not None else None,
                    "units": units.text if units is not None else None
                })
            except Exception:
                continue

        return concentrations

    def _parse_diseases(self, root: ET.Element, ns: Dict) -> List[Dict]:
        """Parse disease association data."""
        diseases = []

        disease_elems = root.findall(".//hmdb:diseases/hmdb:disease", ns)
        if not disease_elems:
            disease_elems = root.findall("diseases/disease")

        for disease in disease_elems:
            try:
                name = disease.find("hmdb:name", ns) or disease.find("name")
                omim = disease.find("hmdb:omim_id", ns) or disease.find("omim_id")

                diseases.append({
                    "name": name.text if name is not None else None,
                    "omim_id": omim.text if omim is not None else None
                })
            except Exception:
                continue

        return diseases

    # =========================================================================
    # BATCH OPERATIONS
    # =========================================================================

    def batch_check_blood_detectable(self, hmdb_ids: List[str]) -> Dict[str, bool]:
        """
        Check blood detectability for multiple metabolites.

        Args:
            hmdb_ids: List of HMDB accessions

        Returns:
            Dictionary mapping HMDB ID to detectability boolean
        """
        results = {}
        for hmdb_id in hmdb_ids:
            response = self.is_blood_detectable(hmdb_id)
            if response.success and isinstance(response.data, dict):
                results[hmdb_id] = response.data.get("is_detectable", False)
            else:
                results[hmdb_id] = False
        return results

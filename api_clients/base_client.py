"""
Base API Client for KOSMOS V9
=============================

Provides common functionality for all API clients:
- HTTP requests with retry logic
- Built-in caching
- Rate limiting
- Error handling
"""

import json
import time
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta

try:
    import requests
except ImportError:
    requests = None


@dataclass
class APIResponse:
    """Standardized API response."""
    success: bool
    data: Any
    error: Optional[str] = None
    cached: bool = False
    response_time: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class SimpleCache:
    """Simple file-based cache for API responses."""

    def __init__(self, cache_dir: str = ".cache", ttl_hours: int = 24):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = timedelta(hours=ttl_hours)

    def _get_key(self, endpoint: str, params: Dict) -> str:
        """Generate cache key from endpoint and params."""
        content = f"{endpoint}:{json.dumps(params, sort_keys=True)}"
        return hashlib.md5(content.encode()).hexdigest()

    def get(self, endpoint: str, params: Dict) -> Optional[Any]:
        """Get cached response if exists and not expired."""
        key = self._get_key(endpoint, params)
        cache_file = self.cache_dir / f"{key}.json"

        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    cached = json.load(f)

                # Check expiration
                cached_time = datetime.fromisoformat(cached["timestamp"])
                if datetime.now() - cached_time < self.ttl:
                    return cached["data"]
            except (json.JSONDecodeError, KeyError):
                pass

        return None

    def set(self, endpoint: str, params: Dict, data: Any) -> None:
        """Cache response data."""
        key = self._get_key(endpoint, params)
        cache_file = self.cache_dir / f"{key}.json"

        with open(cache_file, 'w') as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "endpoint": endpoint,
                "params": params,
                "data": data
            }, f)


class BaseAPIClient:
    """
    Base class for all KOSMOS V9 API clients.

    Features:
    - Automatic retry with exponential backoff
    - Built-in caching
    - Rate limiting
    - Standardized response format

    Usage:
        class MyClient(BaseAPIClient):
            BASE_URL = "https://api.example.com"

            def get_data(self, id):
                return self._get(f"/data/{id}")
    """

    BASE_URL: str = ""
    RATE_LIMIT: float = 0.5  # seconds between requests
    MAX_RETRIES: int = 3
    TIMEOUT: int = 30

    def __init__(self, cache_enabled: bool = True, cache_dir: str = ".cache"):
        """
        Initialize the API client.

        Args:
            cache_enabled: Whether to cache responses
            cache_dir: Directory for cache files
        """
        if requests is None:
            raise ImportError("requests library required. Install with: pip install requests")

        self.cache_enabled = cache_enabled
        self.cache = SimpleCache(cache_dir) if cache_enabled else None
        self._last_request_time = 0

    def _rate_limit(self) -> None:
        """Enforce rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.RATE_LIMIT:
            time.sleep(self.RATE_LIMIT - elapsed)
        self._last_request_time = time.time()

    def _get(self, endpoint: str, params: Optional[Dict] = None) -> APIResponse:
        """
        Make a GET request with caching and retry logic.

        Args:
            endpoint: API endpoint (will be appended to BASE_URL)
            params: Query parameters

        Returns:
            APIResponse with data or error
        """
        params = params or {}
        url = f"{self.BASE_URL}{endpoint}"

        # Check cache first
        if self.cache_enabled:
            cached_data = self.cache.get(url, params)
            if cached_data is not None:
                return APIResponse(
                    success=True,
                    data=cached_data,
                    cached=True
                )

        # Make request with retry logic
        start_time = time.time()
        last_error = None

        for attempt in range(self.MAX_RETRIES):
            try:
                self._rate_limit()

                response = requests.get(
                    url,
                    params=params,
                    timeout=self.TIMEOUT,
                    headers={"User-Agent": "KOSMOS-V9/1.0"}
                )

                response.raise_for_status()

                # Parse response
                try:
                    data = response.json()
                except json.JSONDecodeError:
                    data = response.text

                # Cache successful response
                if self.cache_enabled:
                    self.cache.set(url, params, data)

                return APIResponse(
                    success=True,
                    data=data,
                    response_time=time.time() - start_time
                )

            except requests.exceptions.RequestException as e:
                last_error = str(e)
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                continue

        return APIResponse(
            success=False,
            data=None,
            error=last_error,
            response_time=time.time() - start_time
        )

    def _post(self, endpoint: str, data: Dict, params: Optional[Dict] = None) -> APIResponse:
        """
        Make a POST request.

        Args:
            endpoint: API endpoint
            data: Request body
            params: Query parameters

        Returns:
            APIResponse with data or error
        """
        params = params or {}
        url = f"{self.BASE_URL}{endpoint}"

        start_time = time.time()
        last_error = None

        for attempt in range(self.MAX_RETRIES):
            try:
                self._rate_limit()

                response = requests.post(
                    url,
                    json=data,
                    params=params,
                    timeout=self.TIMEOUT,
                    headers={
                        "User-Agent": "KOSMOS-V9/1.0",
                        "Content-Type": "application/json"
                    }
                )

                response.raise_for_status()

                try:
                    result = response.json()
                except json.JSONDecodeError:
                    result = response.text

                return APIResponse(
                    success=True,
                    data=result,
                    response_time=time.time() - start_time
                )

            except requests.exceptions.RequestException as e:
                last_error = str(e)
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)
                continue

        return APIResponse(
            success=False,
            data=None,
            error=last_error,
            response_time=time.time() - start_time
        )

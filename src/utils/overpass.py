"""
src/utils/overpass.py
=====================
Shared Overpass API helpers with automatic mirror fallback.
"""

from __future__ import annotations

from typing import Any

import httpx
import networkx as nx

from src.config.settings import settings
from src.utils.logger import get_logger

log = get_logger(__name__, component="overpass")

DEFAULT_USER_AGENT = "ISRO-Resilience-App/1.0 (Contact: demo@isro.gov.in)"


def overpass_base_url(interpreter_url: str) -> str:
    """Convert an Overpass interpreter URL into the base /api URL OSMnx expects."""
    url = interpreter_url.rstrip("/")
    if url.endswith("/interpreter"):
        url = url[: -len("/interpreter")]
    return url


def _is_valid_overpass_payload(data: Any) -> bool:
    """Reject Overpass HTTP 200 payloads that carry an error or empty remark failure."""
    if not isinstance(data, dict) or "error" in data:
        return False
    elements = data.get("elements")
    if not isinstance(elements, list):
        return False
    remark = str(data.get("remark", "")).lower()
    if not elements and ("error" in remark or "timeout" in remark):
        return False
    return True


async def fetch_overpass_json(
    query: str,
    timeout: float = 25.0,
) -> dict[str, Any] | None:
    """
    Execute an Overpass QL query across configured mirrors until one returns valid JSON.
    """
    headers = {"User-Agent": DEFAULT_USER_AGENT}
    async with httpx.AsyncClient(
        headers=headers,
        timeout=timeout,
        follow_redirects=True,
    ) as client:
        for url in settings.overpass_urls:
            try:
                resp = await client.post(url, data={"data": query})
                resp.raise_for_status()
                data = resp.json()
                if not _is_valid_overpass_payload(data):
                    detail = data.get("error") or data.get("remark") or "invalid payload"
                    log.warning("overpass_mirror_rejected", url=url, detail=str(detail)[:200])
                    continue
                return data
            except Exception as exc:
                log.warning("overpass_mirror_failed", url=url, error=str(exc))
    return None


def configure_osmnx_for_mirror(interpreter_url: str) -> None:
    """Configure OSMnx global settings for a specific Overpass mirror."""
    import osmnx as ox

    ox.settings.overpass_url = overpass_base_url(interpreter_url)
    ox.settings.overpass_rate_limit = settings.overpass_rate_limit
    ox.settings.requests_timeout = 25
    ox.settings.http_user_agent = DEFAULT_USER_AGENT
    ox.settings.http_referer = ""
    ox.settings.cache_folder = "/tmp/oxcache"


def fetch_osm_graph_bbox(
    bbox: tuple[float, float, float, float],
    network_type: str = "drive",
    simplify: bool = True,
) -> nx.MultiDiGraph:
    """
    Fetch an OSMnx MultiDiGraph for a bbox (west, south, east, north) using
    configured Overpass mirrors, returning an empty graph if all mirrors fail.
    """
    import osmnx as ox

    for url in settings.overpass_urls:
        try:
            configure_osmnx_for_mirror(url)
            return ox.graph_from_bbox(
                bbox=bbox,
                network_type=network_type,
                simplify=simplify,
            )
        except Exception as exc:
            log.warning("osmnx_bbox_mirror_failed", url=url, error=str(exc))
    return nx.MultiDiGraph()

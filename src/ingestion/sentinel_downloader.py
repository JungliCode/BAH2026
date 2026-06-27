"""
src/ingestion/sentinel_downloader.py
=====================================
Sentinel-2 downloader for CDSE (Copernicus Data Space Ecosystem)
Uses OData API and pure requests.
"""

import hashlib
import json
import time
import requests
from datetime import date, datetime
from pathlib import Path
from tqdm import tqdm

from src.config.constants import BENGALURU_BBOX, S2_MAX_CLOUD_COVER
from src.config.paths import PATHS
from src.config.settings import settings
from src.utils.logger import get_logger

log = get_logger(__name__, component="sentinel_downloader")

class SentinelDownloader:
    def __init__(self) -> None:
        self._out_dir: Path = PATHS.raw.sentinel2
        self._out_dir.mkdir(parents=True, exist_ok=True)
        self._manifest_path: Path = PATHS.data_manifest
        self._token: str | None = None
        self._token_expires: float = 0

    def _get_token(self) -> str:
        """Get or refresh Keycloak OAuth2 token for CDSE."""
        if self._token and time.time() < self._token_expires - 60:
            return self._token
            
        if not settings.copernicus_user or not settings.copernicus_password:
            raise EnvironmentError("COPERNICUS_USER and COPERNICUS_PASSWORD must be set in .env")
            
        log.info("authenticating_with_cdse", user=settings.copernicus_user)
        resp = requests.post(
            "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
            data={
                "client_id": "cdse-public",
                "username": settings.copernicus_user,
                "password": settings.copernicus_password,
                "grant_type": "password",
            }
        )
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._token_expires = time.time() + data["expires_in"]
        return self._token

    def query_bengaluru(self, start_date: date, end_date: date, min_cloud: float = 0.0, max_cloud: float = 20.0, limit: int = 2) -> list[dict]:
        w, s, e, n = BENGALURU_BBOX
        polygon = f"POLYGON(({w} {s}, {e} {s}, {e} {n}, {w} {n}, {w} {s}))"
        start_str = start_date.strftime("%Y-%m-%dT00:00:00.000Z")
        end_str = end_date.strftime("%Y-%m-%dT23:59:59.000Z")
        
        # We enforce T43PHQ which is the exact Sentinel-2 tile covering central Bengaluru
        filter_str = (
            f"OData.CSC.Intersects(area=geography'SRID=4326;{polygon}') and "
            f"ContentDate/Start ge {start_str} and "
            f"ContentDate/Start le {end_str} and "
            f"Attributes/OData.CSC.DoubleAttribute/any(att:att/Name eq 'cloudCover' and att/OData.CSC.DoubleAttribute/Value le {max_cloud}) and "
            f"Attributes/OData.CSC.DoubleAttribute/any(att:att/Name eq 'cloudCover' and att/OData.CSC.DoubleAttribute/Value ge {min_cloud}) and "
            f"Collection/Name eq 'SENTINEL-2' and "
            f"contains(Name, 'MSIL2A') and contains(Name, 'T43PHQ')" 
        )
        
        url = f"https://catalogue.dataspace.copernicus.eu/odata/v1/Products?$filter={filter_str}&$top={limit}"
        log.info("querying_cdse", start=start_str, end=end_str, limit=limit)
        
        resp = requests.get(url)
        resp.raise_for_status()
        return resp.json().get("value", [])

    def query_monsoon_aware(self, year: int) -> list[dict]:
        # 1. Get 2 CLEAR images (0-10% clouds) from Pre-Monsoon (Jan-May)
        clear_scenes = self.query_bengaluru(date(year, 1, 1), date(year, 5, 31), min_cloud=0.0, max_cloud=10.0, limit=2)
        
        # 2. Get 2 CLOUDY images (30-80% clouds) from Monsoon/Post-Monsoon (Jun-Dec) for Occlusion-Robustness
        cloudy_scenes = self.query_bengaluru(date(year, 6, 1), date(year, 12, 31), min_cloud=30.0, max_cloud=80.0, limit=2)
        
        combined = clear_scenes + cloudy_scenes
        log.info("monsoon_aware_optimized_query", clear_count=len(clear_scenes), cloudy_count=len(cloudy_scenes), total=len(combined))
        return combined

    def download(self, products: list[dict]) -> list[Path]:
        downloaded = []
        token = self._get_token()
        
        for prod in products:
            uuid = prod["Id"]
            title = prod["Name"]
            out_path = self._out_dir / f"{title}.zip"
            
            if out_path.exists():
                log.info("already_exists_skipping", title=title)
                downloaded.append(out_path)
                continue
                
            download_url = f"https://zipper.dataspace.copernicus.eu/odata/v1/Products({uuid})/$value"
            log.info("downloading_product", title=title)
            
            resp = requests.get(download_url, headers={"Authorization": f"Bearer {token}"}, stream=True)
            if resp.status_code == 404:
                log.error("product_not_online", title=title) # Likely moved to LTA
                continue
            resp.raise_for_status()
            
            total_size = int(resp.headers.get("content-length", 0))
            with open(out_path, "wb") as f, tqdm(
                desc=title[:20],
                total=total_size,
                unit="iB",
                unit_scale=True,
                unit_divisor=1024,
            ) as bar:
                for data in resp.iter_content(chunk_size=1024*1024):
                    size = f.write(data)
                    bar.update(size)
                    
            self._update_manifest(uuid, prod, out_path)
            downloaded.append(out_path)
            
        return downloaded

    def _update_manifest(self, uuid: str, prod: dict, path: Path) -> None:
        manifest: dict = {}
        if self._manifest_path.exists():
            with open(self._manifest_path) as f:
                manifest = json.load(f)
                
        manifest.setdefault("sentinel2", {})[uuid] = {
            "title": prod["Name"],
            "path": str(path),
            "date_downloaded": datetime.utcnow().isoformat()
        }
        with open(self._manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)

def download_bengaluru_scenes(year: int = 2023) -> list[Path]:
    downloader = SentinelDownloader()
    products = downloader.query_monsoon_aware(year)
    return downloader.download(products)

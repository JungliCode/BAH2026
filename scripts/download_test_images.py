import os
import requests
import math

def deg2num(lat_deg, lon_deg, zoom):
    lat_rad = math.radians(lat_deg)
    n = 2.0 ** zoom
    xtile = int((lon_deg + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return (xtile, ytile)

def download_tiles():
    # Key Bengaluru Locations (Roads + Flood-prone areas)
    locations = {
        "bengaluru_electronic_city":  (12.8399, 77.6770),  # IT Hub
        "bengaluru_silk_board":       (12.9166, 77.6233),  # Notorious flood junction
        "bengaluru_whitefield":       (12.9698, 77.7499),  # IT corridor
        "bengaluru_mg_road":          (12.9752, 77.6085),  # City center
        "bengaluru_bellandur_lake":   (12.9279, 77.6762),  # Flood-prone lake area
        "bengaluru_yelahanka":        (13.1007, 77.5963),  # North Bengaluru
        "bengaluru_koramangala":      (12.9352, 77.6245),  # Urban dense area
    }
    
    zoom = 15
    # Directory to save images
    SAVE_DIR = "data/road-resilience/raw/test_images"
    os.makedirs(SAVE_DIR, exist_ok=True)
    
    print(f"Downloading 7 Satellite Images of Bengaluru to {SAVE_DIR}...\n")
    
    for name, (lat, lon) in locations.items():
        x, y = deg2num(lat, lon, zoom)
        url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{y}/{x}"
        
        print(f"Downloading {name}...")
        try:
            response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
            if response.status_code == 200:
                with open(f"{out_dir}/{name}.jpg", 'wb') as f:
                    f.write(response.content)
                print(f"  -> Saved {name}.jpg")
            else:
                print(f"  -> Failed with status {response.status_code}")
        except Exception as e:
            print(f"  -> Error: {e}")

if __name__ == "__main__":
    download_tiles()

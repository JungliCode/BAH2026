# 🚀 ISRO Road Resilience Pipeline — Complete Documentation

Ye document hamare poore project ki architecture, har ek `.py` file ka kaam, aur next steps explain karta hai. Ye padhne ke baad aapko poora system samajh aa jayega.

---

## 🛠️ Folder Structure & Files Explanation

Project main 2 jagah divided hai: **`scripts/`** (testing ke liye) aur **`src/`** (main pipeline).

### 1. `scripts/` (Temporary & Testing Tools)
Ye files humne pipeline develop karne se pehle testing ke liye banayi thi.
*   **`scripts/download_test_images.py`**: ArcGIS se Bengaluru ke 7 critical zones (Silk Board, Electronic City, etc.) ke high-res `.jpg` tiles download karta hai.
*   **`scripts/direct_inference.py`**: Ye file pretrained SegFormer model (`segformer_sentinel_phase2.pth`) ko seedha kisi ek `.jpg` image par chalati hai. Ye image ko mask mein convert karti hai, usme se chhote blobs (buildings) hatati hai, aur 1-pixel thin skeleton banake 5-panel output (Original, Raw, Cleaned, Skeleton, Overlay) save karti hai.

### 2. `src/pipeline/` (The Core Engine)
Ye files hamari main end-to-end pipeline hain. Ise hum `python -m src.cli pipeline run --stage X` se chalate hain.

*   **`stage_01_ingest.py`**: Data Ingestion. Sentinel-2 satellite data, Bhuvan DEM (elevation data), aur OpenStreetMap (OSM) vector data download karta hai.
*   **`stage_02_preprocess.py`**: Tiling & Preprocessing. Bade satellite images (GeoTIFFs) ko 512x512 ke chhote `.npy` tiles mein todta hai. OSM data se "ground truth masks" (black & white road images) banata hai taaki AI train ho sake.
*   **`stage_03_train.py`**: Model Training (Phase 1 & 2). 
    *   *Phase 1:* DeepGlobe dataset par basic road extraction seekhta hai.
    *   *Phase 2:* Transfer learning use karke us model ko Sentinel-2 ke low-resolution, baadal/ped wale (occluded) images par fine-tune karta hai. Isme 80/20 train-validation split aur 30 epochs run hue the. Output `segformer_sentinel_phase2.pth` nikalta hai.
*   **`stage_05_postprocess.py`**: Morphological Cleaning & Vectorisation. Model ke output (blobs) ko saaf karta hai. `skimage.morphology` use karke unhe skeletonize (1px thin) karta hai. Phir ek custom algorithm use karke un pixels ko GIS-compatible **GeoJSON LineStrings** (vectors) mein convert karta hai. (Output: `roads_vectorised.geojson`)
*   **`stage_06_graph.py`**: Topology & Graph Construction. GeoJSON vectors ko leta hai aur `networkx` library use karke unhe mathematical **Nodes aur Edges** mein badalta hai. Har edge ki length nikalta hai aur OSM ground-truth ke saath accuracy validate karta hai. (Output: `bengaluru_road_graph.graphml`)
*   **`stage_07_analyse.py`**: Network Stress Testing. Graph par **Betweenness Centrality** run karke sabse critical chourahe (Gatekeepers) identify karta hai. Phir ek-ek karke un nodes ko network se hata kar dekhta hai ki city disconnect ("Fiedler value" drop) hoti hai ya nahi. (Output: `criticality_map.geojson`, `resilience_report.json`)

### 3. `src/analysis/` & `src/graph/` (Maths & Logic)
*   **`src/graph/builder.py`**: GeoJSON lines ko connect karke junction nodes banata hai.
*   **`src/analysis/centrality.py`**: Mathematical algorithms (Betweenness/Closeness centrality) jo batate hain ki kaunsa road sabse important hai.
*   **`src/analysis/simulator.py`**: "What-if" disaster simulation (agar ye road flood ho gayi toh kya hoga?).
*   **`src/analysis/gatekeeper.py`**: Sabse vulnerable nodes ki ranking karta hai.

---

## 🔄 Step-by-Step: Humne Kya Aur Kaise Kiya?

1.  **AI Training (Stage 2 & 3):** Humne Colab par `stage_03_train.py` run kiya. Model ne seekha ki satellite image mein kahan road hai. Resulting weights (`.pth`) ko local system mein wapas laaye.
2.  **Inference Testing (`direct_inference.py`):** Model output bahut "blobby" tha. Humne morphological operations (`remove_small_objects`, `skeletonize`) lagaye taaki roads clear hon.
3.  **Vectorisation (Stage 5):** AI ne jo white pixels diye, unhe `stage_05_postprocess.py` mein path-tracing algorithm likh kar asli GPS coordinates (GeoJSON lines) mein badla.
4.  **Graph Making (Stage 6):** Un lines ko `stage_06_graph.py` mein NetworkX MultiDiGraph mein joda taaki shortest-path aur routing calculations ho sakein.
5.  **Disaster Simulation (Stage 7):** Graph milne ke baad, `stage_07_analyse.py` ne mathematical stress tests run kiye aur ek `criticality_map.geojson` banaya jisme top vulnerable junctions hain.

---

## 🎯 Next Steps: Phase 3 (API) aur Phase 4 (Dashboard)

Ab hamare paas backend mein mathematical data ready hai. Hamein is data ko interactively display karna hai.

### 1. Backend FastAPI (Phase 3 Extension)
**Kya karna hai?** Ek API banani hai jo Frontend ko data bheje.
**Kaise karna hai?**
*   `src/api/main.py` aur `src/api/routes.py` (agar nahi hain toh banayenge) mein FastAPI server setup karenge.
*   Ye API `criticality_map.geojson` aur `resilience_report.json` ko frontend ke requests par serve karegi.
*   Command: `uvicorn src.api.main:app --reload` (ya hamara custom CLI `python -m src.cli serve`).

### 2. Streamlit GIS Dashboard (Phase 4)
**Kya karna hai?** ISRO-level professional, dark-themed interactive map frontend banana hai.
**Kaise karna hai?**
*   `src/dashboard/app.py` banayenge jisme **Streamlit** aur **Folium/Leaflet** maps use honge.
*   Dashboard mein 3 panels honge:
    1.  **Map View**: Jisme Satellite tile base layer hoga, uske upar hamara AI-extracted red road network overlay hoga, aur critical nodes orange/red dots se mark honge.
    2.  **Metrics Panel**: Total roads, Fiedler connectivity drop, aur vulnerability scores dikhayega.
    3.  **Simulation Panel**: Jahaan user kisi junction par click karke us road ko "Flood" kar payega, aur dashboard real-time mein naya routing map dikhayega.
*   **Run command**: `streamlit run src/dashboard/app.py`

Hum agle step mein seedha **Dashboard (Phase 4)** ki coding shuru kar sakte hain kyunki backend metrics file system mein already generate ho chuke hain!

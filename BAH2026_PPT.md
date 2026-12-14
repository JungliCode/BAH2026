---
marp: true
theme: default
paginate: true
---

# Route Resilience Intelligence Platform
## A Satellite-to-Resilience Road Network Analysis Pipeline
**Team:** JungliCode  
**Event:** ISRO Bharatiya Antariksha Hackathon (BAH) 2026  

---

## 2. Introduction / Background

- **Context:** Reliable road networks are the backbone of disaster management and urban planning.
- **The Challenge:** When floods or disasters strike, emergency responders need immediate, accurate maps of which routes are still viable.
- **Current Methods:** Heavy reliance on manual GIS surveys or outdated maps, which are slow and fail to reflect real-time ground realities.
- **The Shift:** Utilizing satellite imagery (Sentinel-2, Cartosat-3, Bhuvan DEM) combined with modern AI to dynamically map and assess road network resilience.

---

## 3. Problem Statement

Existing road extraction systems rely on legacy CNNs that suffer from **"Spectral Blindness"**—they fail when roads are occluded by clouds or dense tree canopies. 

Furthermore, these systems only output raw, disconnected pixels. They fail to mathematically connect these fragments into a **routable topological graph**, and they lack the ability to dynamically simulate disaster impact on the network's resilience.

---

## 4. Objectives

1. **Defeat Spectral Blindness:** Extract continuous road geometry despite visual obstructions using Vision Transformers.
2. **Topological Healing:** Convert raw AI pixel masks into fully closed, routable vector graphs.
3. **Quantify Resilience:** Calculate the global structural rigidity of the network using advanced graph theory metrics.
4. **Interactive Simulation:** Allow disaster management planners to simulate local disruptions (e.g., floods) and instantly visualize the global impact.

---

## 5. Literature Survey

- **Extraction:** Transitioning from U-Net/DeepLab (CNNs) to SegFormer (Vision Transformers) for better global context and occlusion handling (Xie et al., 2021).
- **Graph Healing:** Application of Minimum Spanning Trees (MST) and morphological skeletonization to bridge topological gaps.
- **Resilience Metrics:** Use of Betweenness Centrality for bottleneck identification (Newman, 2010) and Algebraic Connectivity / Fiedler Value (Fiedler, 1973) for total network robustness.

---

## 6. Existing System

- **Model Architecture:** Traditional CNN pixel-segmentation.
- **Outputs:** Fragmented pixel masks that cannot be used by routing algorithms (like Dijkstra's or A*).
- **Resilience Analysis:** Static, point-to-point distance checks. No dynamic recalculation.
- **User Interface:** Offline GIS software requiring specialized training, rather than accessible web dashboards.

---

## 7. Research Gap

1. **The Spectral Gap:** Inability of current models to 'hallucinate' or infer paths hidden under the Indian monsoon cloud cover or thick canopy.
2. **The Topological Gap:** A severe lack of algorithms that bridge the gap between computer vision (pixels) and graph theory (nodes/edges).
3. **The Simulation Gap:** No existing platform allows for real-time *Interactive Ablation*—clicking a node to "flood" it and immediately seeing the cascading failure and Fiedler score drop across the entire city grid.

---

## 8. Proposed System / Methodology

**Pipeline: Satellite Image → SegFormer Mask → Topological Skeleton → NetworkX Graph → Fiedler Resilience Score → React Dashboard**

1. **AI Engine:** SegFormer-B2 Vision Transformer extracts roads.
2. **Topological Healing:** MST + Disjoint Sets bridge fragmented segments into a closed graph.
3. **Resilience Engine:** Tracks the **Fiedler Eigenvalue (λ₂)** for global rigidity and generates **Gatekeeper Node Heatmaps**.
4. **Interactive UI:** A Glassmorphic React dashboard backed by an asynchronous FastAPI + Celery architecture for real-time ablation simulation.

---

## 9. Expected Outcome

- **Robust Road Maps:** Highly accurate road networks unaffected by typical visual occlusions.
- **Actionable Intelligence:** Identification of critical "Gatekeeper" junctions that, if flooded, would cause massive routing delays.
- **Real-Time Disaster Planning:** City planners can upload local imagery, simulate disasters, and pre-plan alternative emergency routes dynamically.
- **Scalable Architecture:** A production-ready, containerized platform capable of handling heavy ML workloads asynchronously.

---

## 10. References

1. Copernicus Sentinel-2 L2A & NRSC Bhuvan DEM Documentation.
2. Xie, E., et al. (2021). SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers.
3. Newman, M. E. J. (2010). Networks: An Introduction.
4. Fiedler, M. (1973). Algebraic connectivity of graphs.
5. NetworkX Documentation for Graph Algorithms and Fiedler Value Computation.

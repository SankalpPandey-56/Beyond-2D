<div align="center">

# BEYOND - 2D

**Turn 2D architectural floor plans into interactive 3D models in seconds.**

[![Live Demo](https://img.shields.io/badge/Live_Demo-beyond--2--d.vercel.app-6366f1?style=flat-square&logo=vercel&logoColor=white)](https://beyond-2-d.vercel.app)
[![CI](https://img.shields.io/github/actions/workflow/status/SankalpPandey-56/Beyond-2D/ci.yml?style=flat-square&label=CI)](https://github.com/SankalpPandey-56/Beyond-2D/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-30363d?style=flat-square)](LICENSE)

<br>

<img src="assets/demo.gif" alt="Beyond-2D 3D Floorplan Studio Demo" width="100%" />

</div>

<br>

## What It Does

Flat 2D floor plans are hard to read if you don't work with CAD every day. **BEYOND - 2D** takes a blueprint image (`PNG`, `JPG`, `WEBP`) and builds a watertight, navigable 3D model you can inspect in the browser or export as `.GLB`.

- **2D / 3D Split-Screen Compare** — Drag the slider to overlay the original blueprint directly against the extruded 3D model.
- **10 Built-In Floorplan Presets** — Switch between 10 tested layouts (`24 m²` micro pod to `210 m²` penthouse) with zero API setup required.
- **First-Person Walkthrough** — Drop to `1.65 m` eye level with WASD + mouse look and a live spatial mini-map.
- **Real-Time Sun & Materials** — Scrub solar time (`2800K`–`6500K`) for live shadows, toggle `CAD` vs. PBR finishes (oak, travertine, concrete, terrazzo), and adjust wall dimensions on the fly.
- **Export Anywhere** — Download binary `.GLB` 3D meshes (`THREE.GLTFExporter`) or a `2400×1600` presentation board.

---

## How the Pipeline Works

```text
  2D Blueprint (PNG/JPG/WEBP)
       │
       ▼
  1. OpenCV Preprocessing ──▶ Adaptive threshold, skew fix, 25×25 morphological wall closing
       │
       ▼
  2. Gemini Vision AI     ──▶ Dual-image pass (full plan + footprint) for room & door/window coords
       │
       ▼
  3. Shapely Topology     ──▶ Planar union for outer perimeter + partition slicing (no invalid doors)
       │
       ▼
  4. Three.js / Trimesh   ──▶ Extruded walls with lintels/sills, ACES tone-mapping, .GLB export
```

**Stack:** `Three.js` · `HTML/CSS/JS` · `Python` · `FastAPI` · `OpenCV` · `Shapely` · `Trimesh` · `Gemini Vision` · `Vercel`

---

## Run Locally

```bash
git clone https://github.com/SankalpPandey-56/Beyond-2D.git
cd Beyond-2D
```

**1. Backend (FastAPI + OpenCV)**
```bash
cp backend-python/.env.example backend-python/.env
# Add your GEMINI_API_KEY in backend-python/.env

cd backend-python
pip install -r requirements.txt
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

**2. Frontend (3D Studio)** — in a second terminal from repo root:
```bash
npm start
```
Open `http://localhost:3000` (API docs at `http://localhost:8001/docs`).

**Tests & Build**
```bash
PYTHONPATH=backend-python python3 -m unittest discover -s backend-python/tests -p "test_*.py"
npm run build
```

---

## Docs & License

- [Architecture Feasibility Report (PDF)](docs/Beyond-2D_Architecture_Feasibility_Report.pdf)
- [Python Architecture & Logic Guide (PDF)](docs/Beyond-2D_Python_Architecture_and_Logic_Guide.pdf)
- [Interactive Report](docs/report.html)
- Licensed under [MIT](LICENSE)

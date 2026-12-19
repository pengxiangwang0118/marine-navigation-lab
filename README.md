# Marine Navigation Lab

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=000)](https://react.dev/)

A consolidated, modular engineering monorepo bringing together marine navigation algorithms, electronic nautical chart (GIS) processing, ship motion modeling, and autonomous route planning tools.

## Table of Contents

- [Repository Architecture](#repository-architecture)
- [Subprojects](#subprojects)
  - [1. Route Planning & KT Simulation (`apps/route-planning-flask/`)](#1-route-planning--kt-simulation-appsroute-planning-flask)
  - [2. Ship System Web App (`apps/ship-system-web/`)](#2-ship-system-web-app-appsship-system-web)
  - [3. Electronic Chart & GIS (`modules/electronic-chart-gis/`)](#3-electronic-chart--gis-moduleselectronic-chart-gis)
  - [4. Ship Motion Modeling (`modules/ship-motion-modeling/`)](#4-ship-motion-modeling-modulesship-motion-modeling)
- [Consolidated Repository Notes](#consolidated-repository-notes)
- [License & Notices](#license--notices)

## Repository Architecture

```text
marine-navigation-lab/
├── README.md
├── LICENSE
├── THIRD_PARTY_NOTICES.md
├── .gitignore
├── .gitattributes
├── apps/
│   ├── route-planning-flask/          # A* path planning + nonlinear KT simulation
│   │   ├── main.py                    # End-to-end planning, simulation & rendering entry point
│   │   ├── requirements.txt           # numpy, opencv-python, matplotlib, scipy
│   │   ├── src/                       # astar.py, map_processor.py, path_planner.py
│   │   ├── data/                      # map_cache.png, map_meta.json
│   │   ├── docs/report.md             # Technical report
│   │   ├── archive/                   # Historical prototypes (v0–v5)
│   │   ├── output/                    # animation.gif, result*.png
│   │   └── screenshot_*.png           # Overview, grid, motion & summary captures
│   └── ship-system-web/               # Full-stack React/Vite/Express navigation UI
│       ├── server.ts                  # Express backend with RBush spatial indexing
│       ├── package.json               # React 19, Vite 6, Tailwind v4, Leaflet, tsx
│       ├── index.html, vite.config.ts, tsconfig.json
│       ├── land.geojson, land_10m.geojson, land_fixed.geojson
│       ├── src/                       # App.tsx, main.tsx, index.css
│       │   └── components/            # Controls.tsx, Map.tsx, Telemetry.tsx
│       └── *.js / *.cjs / *.ts        # GeoJSON download/check & RBush test utilities
└── modules/
    ├── electronic-chart-gis/          # Coastline/berth detection & dual-source GIS checks
    │   ├── main.py                    # Baseline geometric berth-to-coastline check
    │   ├── test1.py – test5.py        # ShipXY API & OpenStreetMap dual-source prototypes
    │   ├── demo_visualization.py      # Generates flowchart and comparison figures
    │   └── docs/images/               # 4 visualization figures
    └── ship-motion-modeling/          # Classical ship dynamics & heading controllers
        ├── KT.py, MMG.py              # Nomoto (KT) & 3-DOF MMG hydrodynamic models
        ├── PIDKT.py, PID_course.py    # PID heading control & course-keeping scripts
        ├── test.py, test0615.py       # Turning circle & Abkowitz simulations
        ├── fuzzycontroller.m          # MATLAB fuzzy heading controller
        ├── sllookuptable.slx          # Simulink lookup-table model
        └── docs/images/               # 4 canonical simulation figures
```

## Subprojects

### 1. Route Planning & KT Simulation (`apps/route-planning-flask/`)

An end-to-end maritime path planning and ship maneuvering pipeline. Note that the directory name is retained from earlier consolidation history; the current Python source runs standalone via Matplotlib and OpenCV rather than starting a Flask server.

- **Core Pipeline (`main.py` & `src/`):**
  - **Map Rasterization (`src/map_processor.py`):** Loads cached CartoDB Voyager base map tiles (`data/map_cache.png`, `data/map_meta.json`), applies OTSU thresholding and connected-component filtering, and inflates land obstacles by a configurable pixel safety radius (`SAFETY_PX = 3`).
  - **Path Planning (`src/astar.py`, `src/path_planner.py`):** Computes collision-free routes between geographic coordinates (default: Taohua Island to Mount Putuo) using **A\*** search followed by **B-spline** trajectory smoothing (`scipy.interpolate.splprep` / `splev`).
  - **Ship Motion Simulation (`main.py`):** Simulates a Mariner-class vessel using a nonlinear **KT (Nomoto)** response model (`L = 160.0 m`, `B = 21.0 m`, `K = 0.5`, `T = 1.0`, `a = 0.4`, `U0 = 10 knots`, max rudder `35°`, rudder rate `2.5°/s`).
- **Artifacts:** Includes a technical write-up (`docs/report.md`), historical iterations (`archive/v0`–`v5`), generated plots (`output/result.png`, `output/result_ship.png`, `output/result_motion_detail.png`, `output/animation.gif`), and dashboard screenshots (`screenshot_*.png`).

**Run locally:**

```bash
cd apps/route-planning-flask
pip install -r requirements.txt
python main.py
```

#### Dashboard Screenshots

| Route Overview | Occupancy Grid |
| :---: | :---: |
| <img src="apps/route-planning-flask/screenshot_overview.png" width="100%" alt="Route Planning Overview"/> | <img src="apps/route-planning-flask/screenshot_grid.png" width="100%" alt="Occupancy Grid"/> |

| Motion Control View | Run Summary |
| :---: | :---: |
| <img src="apps/route-planning-flask/screenshot_motion.png" width="100%" alt="KT Ship Motion View"/> | <img src="apps/route-planning-flask/screenshot_summary.png" width="100%" alt="Route Planning Summary"/> |

#### Simulation Outputs & Animation

| Planned Route Result | Ship Trajectory Result |
| :---: | :---: |
| <img src="apps/route-planning-flask/output/result.png" width="100%" alt="Planned Route Result"/> | <img src="apps/route-planning-flask/output/result_ship.png" width="100%" alt="Ship Trajectory Result"/> |

<p align="center">
  <img src="apps/route-planning-flask/output/result_motion_detail.png" width="75%" alt="Ship Motion Dynamics Detail"/><br/>
  <em>Detailed heading, rudder, and yaw-rate response curves.</em>
</p>
<p align="center">
  <img src="apps/route-planning-flask/output/animation.gif" width="75%" alt="Route Planning Animation"/><br/>
  <em>End-to-end route-following simulation playback.</em>
</p>

---

### 2. Ship System Web App (`apps/ship-system-web/`)

A full-stack TypeScript web application providing an interactive maritime map, real-time ship telemetry, manual/automatic steering controls, and spatial coastline queries.

- **Technology Stack (`package.json`):**
  - **Frontend:** React 19, Vite 6, Tailwind CSS v4, Leaflet (`react-leaflet`), `lucide-react`, `motion`.
  - **Backend & Spatial Indexing:** Express 4 (executed via `tsx server.ts`), `rbush` R-tree indexing over bundled land GeoJSON datasets (`land.geojson`, `land_10m.geojson`), `better-sqlite3`, `dotenv`, and `@google/genai`.
- **Key Components:**
  - `server.ts`: Express server exposing ship simulation, routing, and spatial query endpoints.
  - `src/App.tsx`: Top-level state orchestration between simulation mode, map clicks, and telemetry panels.
  - `src/components/Controls.tsx`, `Map.tsx`, `Telemetry.tsx`: Auto/manual rudder controls, vessel-following Leaflet map, and live heading/speed/rudder/yaw-rate/coordinate readouts.
- **Utilities:** Includes helper scripts for fetching/checking GeoJSON datasets (`download.cjs`, `download_10m.cjs`, `fix_land.js`, `check_size*.js`) and RBush spatial tests (`test_rbush*.js`).

**Run locally:**

```bash
cd apps/ship-system-web
npm install
# Configure environment variables (e.g., GEMINI_API_KEY) in .env.local if using AI features
npm run dev
```

Available npm scripts: `dev` (`tsx server.ts`), `build` (`vite build`), `preview` (`vite preview`), `lint` (`tsc --noEmit`), and `clean`.

---

### 3. Electronic Chart & GIS (`modules/electronic-chart-gis/`)

A collection of Python prototypes for determining whether ship berths lie along coastlines using geometric point-to-segment projection and dual-source verification.

- **Key Scripts:**
  - `main.py`: Baseline geometric berth-to-coastline check with configurable distance tolerance (default `0.001°`).
  - `test1.py`–`test3.py`: ShipXY API client experiments for live MMSI vessel position lookup.
  - `test4.py`: Dual-source verification combining built-in coastline segments with OpenStreetMap data.
  - `test5.py`: Simplified standalone coastline validation script.
  - `demo_visualization.py`: Generates algorithm flowcharts and comparative visual diagnostics.

**Run locally:**

```bash
cd modules/electronic-chart-gis
pip install requests matplotlib numpy
python main.py
python demo_visualization.py
```

| Berth Coastline Detection | Dual-Source Coastline Comparison |
| :---: | :---: |
| <img src="modules/electronic-chart-gis/docs/images/berth_coastline_detection.png" width="100%" alt="Berth Coastline Detection"/> | <img src="modules/electronic-chart-gis/docs/images/dual_source_comparison.png" width="100%" alt="Dual Source Coastline Comparison"/> |

| Algorithm Flowchart | Tolerance Comparison |
| :---: | :---: |
| <img src="modules/electronic-chart-gis/docs/images/algorithm_flowchart.png" width="100%" alt="GIS Algorithm Flowchart"/> | <img src="modules/electronic-chart-gis/docs/images/tolerance_demo.png" width="100%" alt="Tolerance Comparison"/> |

---

### 4. Ship Motion Modeling (`modules/ship-motion-modeling/`)

Classical marine maneuvering models and heading control simulations implemented in Python and MATLAB/Simulink.

- **Models & Controllers:**
  - `KT.py`: First-order Nomoto (KT) turning response simulation ($T\ddot{\psi} + \dot{\psi} = K\delta$).
  - `MMG.py`: 3-DOF Maneuvering Modeling Group (MMG) coupled surge-sway-yaw dynamics.
  - `PIDKT.py`, `PID_course.py`: Closed-loop PID heading and course-keeping controllers.
  - `test.py`, `test0615.py`: Turning circle tests and Abkowitz nonlinear maneuvering simulations.
  - `fuzzycontroller.m` & `sllookuptable.slx`: MATLAB fuzzy heading controller and Simulink lookup-table model.

**Run locally:**

```bash
cd modules/ship-motion-modeling
pip install numpy matplotlib scipy
python KT.py
python MMG.py
python PIDKT.py
```

In MATLAB/Simulink:

```matlab
fuzzycontroller
open('sllookuptable.slx')
```

| KT Turning Simulation | Path Tracking Results |
| :---: | :---: |
| <img src="modules/ship-motion-modeling/docs/images/ship_simulation.png" width="100%" alt="KT Turning Simulation"/> | <img src="modules/ship-motion-modeling/docs/images/ship_path_tracking_results.png" width="100%" alt="Path Tracking Results"/> |

| Ship Path Tracking | Simple Course-Keeping Tracking |
| :---: | :---: |
| <img src="modules/ship-motion-modeling/docs/images/ship_path_tracking.png" width="100%" alt="Ship Path Tracking"/> | <img src="modules/ship-motion-modeling/docs/images/simple_ship_tracking.png" width="100%" alt="Simple Course-Keeping Tracking"/> |

## Consolidated Repository Notes

This monorepo consolidates clean source code, GeoJSON datasets, and canonical visual assets from the archived repositories `Marine-Route-Planning`, `ship_system`, `electronic-chart-gis`, and `ship-motion-modeling`. Older duplicate app snapshots (`ship-system/`, `ship-system-new/`), root-level `.zip` archives, duplicate root PNGs, IDE settings (`.idea/`), and Simulink build caches (`slprj/`, `*.slxc`) were excluded during consolidation. Raw cached map tile image `apps/route-planning-flask/data/map_cache.png` serves as an internal input asset and is omitted from the README gallery.

## License & Notices

Licensed under the [MIT License](LICENSE). Original copyright and license notices for imported source material are preserved in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

# Marine Navigation Lab

A modular collection of marine navigation, electronic chart (GIS) processing, ship motion modeling, and autonomous route planning projects.

## Repository Layout

| Path | Description | Primary Stack |
| :--- | :--- | :--- |
| `apps/route-planning-flask/` | A* path planning combined with a KT ship motion model, Flask backend, and Plotly.js satellite visualization. | Python, Flask, Plotly.js |
| `apps/ship-system-web/` | Full-stack ship motion control and navigation web interface (latest consolidated snapshot). | TypeScript, React, Vite |
| `modules/electronic-chart-gis/` | Electronic nautical chart parsing, coastline/berth detection, and GIS visualization utilities. | Python, OpenCV, Matplotlib |
| `modules/ship-motion-modeling/` | KT/MMG ship dynamics, PID heading control, and MATLAB/Simulink fuzzy controller scripts. | Python, MATLAB/Simulink |

## Quick Start

### Route Planning Flask App
```bash
cd apps/route-planning-flask
pip install -r requirements.txt
python main.py
```

### Ship System Web App
```bash
cd apps/ship-system-web
npm install
npm run dev
```

### Electronic Chart GIS & Ship Motion Modeling
```bash
cd modules/electronic-chart-gis
python main.py

cd ../ship-motion-modeling
python KT.py
```

## Migration Note

Text source files and English documentation were consolidated directly into this monorepo. Binary assets (PNG screenshots, animation GIFs, and Simulink `.slx` models) and multi-megabyte GeoJSON land datasets should be synced via local `git` from the original repositories if needed.

## License

[MIT License](LICENSE)

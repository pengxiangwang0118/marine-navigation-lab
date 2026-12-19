# Route Planning Flask App

A* path planning combined with a KT ship motion model, Flask backend, and Plotly.js satellite visualization.

## Structure

- `main.py`: Flask web application entry point and API routes.
- `src/`: Core path planning (`astar.py`, `path_planner.py`) and map processing (`map_processor.py`).
- `data/`: Map cache metadata (`map_meta.json`) and cached map image (`map_cache.png`).
- `docs/`: Technical report (`report.md`).
- `archive/`: Historical prototype iterations (`v0`–`v5`).

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

## Notes

Migrated from `pengxiangwang0118/Marine-Route-Planning`. Binary screenshots and `data/map_cache.png` should be synced via local `git` from the source repository.

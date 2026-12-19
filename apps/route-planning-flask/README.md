# Route Planning Flask App

A* path planning combined with a KT ship motion model and Matplotlib visualization. The directory name is historical; this snapshot is a standalone Python simulation and does not contain a Flask server.

## Structure

- `main.py`: Standalone path-planning and motion-simulation entry point.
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

Migrated from `pengxiangwang0118/Marine-Route-Planning`, including the source screenshots and `data/map_cache.png`.

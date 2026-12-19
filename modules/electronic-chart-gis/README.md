# Electronic Chart & GIS Module

Berth coastline position detection system using ShipXY API integration and dual-source coastline verification (built-in data + OpenStreetMap).

## Structure

- `main.py`: Baseline berth-to-coastline geometric detection.
- `test1.py`–`test3.py`: ShipXY API integration and single-vessel MMSI query prototypes.
- `test4.py`: Dual-source verification (built-in coastline + OpenStreetMap).
- `test5.py`: Simplified standalone coastline check.
- `demo_visualization.py`: Generates detection and algorithm flowchart figures.
- `docs/images/`: Visualization outputs (`algorithm_flowchart.png`, `berth_coastline_detection.png`, `dual_source_comparison.png`, `tolerance_demo.png`).

## Quick Start

```bash
pip install requests matplotlib numpy
python main.py
python demo_visualization.py
```

## Configuration

Set the `SHIPXY_API_KEY` environment variable before running `test2.py` through `test5.py`. `test1.py` prompts for a key. Default geometric tolerance is `0.001` degrees (~100 m).

## License

MIT License (migrated from `pengxiangwang0118/electronic-chart-gis`, excluding `.idea/`).

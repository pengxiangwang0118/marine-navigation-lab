# Ship System Web App

Full-stack TypeScript/React/Vite ship motion control and navigation interface consolidated from the latest snapshot (`ship_system/src/ship-system-latest/`).

Older duplicate directories (`ship-system/`, `ship-system-new/`) and root-level `.zip` archives were excluded from this monorepo.

## Quick Start

```bash
npm install
npm run dev
```

This snapshot does not require an AI API key.

## Notes

The GeoJSON datasets (`land.geojson`, `land_10m.geojson`) and `package-lock.json` are included from `pengxiangwang0118/ship_system`.

The original `land_10m.geojson` is truncated and is retained unchanged for provenance. Legacy helper scripts that read it cannot parse it; the server uses the valid `land.geojson` instead. The original `land_fixed.geojson` contains no features.

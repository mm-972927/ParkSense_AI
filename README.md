# 🅿️ ParkSense AI — v2 (Modular Rebuild)
### AI-Driven Parking Violation Hotspot Detection & Congestion Impact Quantifier
**Bengaluru Traffic Police | Hackathon Submission**

Rebuilt from the original single-file prototype into a modular, production-shaped
codebase with a custom HTML/CSS interface (not default Streamlit chrome) and real
ML/clustering — not mocked outputs.

---

## 📁 Project Structure
```
ParkSense_AI/
├── app.py                     ← Thin entry point: page config, sidebar nav, routing
├── core/
│   ├── data_loader.py         ← Cached analytics.json access -> DataFrames
│   └── styles.py               ← Design tokens + global CSS (custom UI, not default Streamlit)
├── ui/
│   ├── components.py           ← Reusable HTML component builders (cards, chips, bars)
│   └── pages/
│       ├── overview.py
│       ├── hotspots.py         ← Map + explainable risk scoring
│       ├── predictive.py       ← ML forecasting
│       ├── routing.py          ← Patrol route optimization
│       ├── scenario.py         ← What-if simulator
│       ├── repeat_offenders.py
│       └── smart_city.py       ← Integration roadmap
├── scripts/
│   └── build_analytics.py      ← Full offline pipeline: cleans CSV -> clusters -> scores -> trains model -> writes data/analytics.json
├── data/
│   └── analytics.json          ← Pre-computed pipeline output (loaded at runtime)
└── requirements.txt
```

## 🚀 Quick Start
```bash
pip install -r requirements.txt
streamlit run app.py
```
To regenerate `data/analytics.json` from a raw violations CSV:
```bash
python scripts/build_analytics.py --csv path/to/violations.csv
```

## 🧠 ML / Analytics Pipeline (`scripts/build_analytics.py`)
1. **Clean** — parses datetimes, severity-weights violation tags, filters to Bengaluru bbox. 298,277 valid rows from 298,450 raw.
2. **Density-based hotspot clustering (DBSCAN, haversine metric)** — replaces fixed grid cells with natural-shaped zones. A weighted-centroid pre-grid step keeps this fast and memory-safe on large datasets without changing the clustering result. Result: **2,446 hotspots**, eps=35m, min_samples=12.
3. **Explainable Congestion Risk Score** — `Risk = 40% Volume + 25% Avg.Severity + 20% Repeat-offender rate + 15% Peak-hour concentration`, each factor min-max normalized and stored per-zone so the UI can show *why* a zone is Critical.
4. **Predictive model** — `RandomForestRegressor` trained on (zone, hour, weekday, peak-flag, severity, repeat-rate, risk-score) → expected violation count. Test MAE ≈ 3.5 violations/hour-bucket. Forecasts the next 2 hours per zone.
5. **Patrol routing** — nearest-neighbor TSP heuristic (haversine) over top hotspot centroids, split across 3 patrol units.
6. **Repeat offenders** — 35,573 vehicles with 2+ violations; top 25 surfaced with their most frequent location.
7. **What-if simulator** — documented diminishing-returns elasticity curve estimating violations prevented / commuter-delay hours recovered / CO₂ reduction vs. % increase in patrol presence.

## 📊 Key Findings
- **2,446** AI-detected hotspots, **620** Critical-priority zones
- **Top violations**: Wrong Parking, No Parking
- **35,573** repeat-offender vehicles (15.4% of unique vehicles)
- Forecast model's dominant signal: hour-of-day + zone's historical risk score

## 🏆 Feature Coverage
| # | Feature | Status |
|---|---|---|
| 1 | DBSCAN hotspot detection + interactive heatmap | ✅ Real clustering on full dataset |
| 2 | Congestion risk score (volume+severity+repeat+peak) | ✅ Explainable, factor-level breakdown |
| 3 | Smart patrol route optimization | ✅ TSP over real hotspot coordinates |
| 4 | Predictive intelligence (RandomForest) | ✅ Trained model, MAE reported |
| 5 | Multi-page interactive dashboard | ✅ 7 pages, custom HTML/CSS |
| 6 | Explainable AI ("why Critical?") | ✅ Per-zone factor bars |
| 7 | What-if scenario simulator | ✅ Patrol-increase elasticity curve |
| 8 | Dynamic/scalable pipeline | ✅ Single-command rebuild from raw CSV |
| 9 | Modular, cached architecture | ✅ `core/` + `ui/pages/`, `st.cache_data` |
| 10 | Smart city integration roadmap | ✅ Documented (CCTV/ANPR/IoT/GPS/traffic) |

## 🔭 Documented Production Upgrades
- Road-network distance (OSMnx/OSRM) instead of haversine for patrol routing
- Streaming ingestion (Kafka/Kinesis) instead of batch CSV rebuild
- Contextual features for the predictive model: weather, metro schedules, event calendars
- Live ANPR/IoT/GPS feeds replacing the static dataset

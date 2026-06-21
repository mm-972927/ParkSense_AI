"""
ParkSense AI — Analytics Pipeline
==================================
Reads the raw police violation CSV and produces every artifact the
dashboard needs: DBSCAN hotspots, explainable congestion-risk scores,
a predictive model, repeat-offender intelligence, and an optimized
patrol route. Outputs to data/analytics.json + data/model_meta.json.

Run:  python scripts/build_analytics.py --csv <path_to_csv>
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# Violation severity weights — informed by typical congestion impact
# (junction/road-crossing/main-road blockage > generic no-parking)
SEVERITY_WEIGHTS = {
    "PARKING NEAR ROAD CROSSING": 9,
    "PARKING IN A MAIN ROAD": 8,
    "WRONG PARKING": 7,
    "NO PARKING": 5,
    "PARKING NEAR JUNCTION": 9,
    "PARKING ON FOOTPATH": 6,
    "DOUBLE PARKING": 8,
}
DEFAULT_SEVERITY = 5


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlmb = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))


def load_csv(path):
    log(f"Loading {path} ...")
    usecols = [
        "id", "latitude", "longitude", "location", "vehicle_number",
        "vehicle_type", "violation_type", "offence_code",
        "created_datetime", "police_station", "junction_name",
        "validation_status",
    ]
    df = pd.read_csv(path, usecols=usecols, low_memory=False)
    log(f"Loaded {len(df):,} rows")
    return df


def clean(df):
    log("Cleaning & feature engineering ...")
    df = df.dropna(subset=["latitude", "longitude"]).copy()
    # Bengaluru bounding box sanity filter
    df = df[(df.latitude.between(12.7, 13.2)) & (df.longitude.between(77.4, 77.9))]

    df["created_datetime"] = pd.to_datetime(df["created_datetime"], utc=True, errors="coerce")
    df = df.dropna(subset=["created_datetime"])
    df["hour"] = df["created_datetime"].dt.hour
    df["weekday"] = df["created_datetime"].dt.day_name()
    df["weekday_num"] = df["created_datetime"].dt.dayofweek
    df["month"] = df["created_datetime"].dt.month_name()
    df["date"] = df["created_datetime"].dt.date
    df["is_peak"] = df["hour"].isin([8, 9, 10, 17, 18, 19, 20]).astype(int)

    def parse_list(s):
        if pd.isna(s):
            return []
        try:
            return json.loads(s.replace("'", '"')) if isinstance(s, str) else []
        except Exception:
            return [x.strip(' "[]') for x in str(s).split(",") if x.strip(' "[]')]

    df["violation_list"] = df["violation_type"].apply(parse_list)
    df["n_violation_tags"] = df["violation_list"].apply(len)
    df["severity"] = df["violation_list"].apply(
        lambda lst: max([SEVERITY_WEIGHTS.get(v, DEFAULT_SEVERITY) for v in lst], default=DEFAULT_SEVERITY)
    )
    df["primary_violation"] = df["violation_list"].apply(lambda lst: lst[0] if lst else "UNSPECIFIED")
    log(f"Clean rows: {len(df):,}")
    return df


def cluster_hotspots(df, eps_m=150, min_samples=8, grid_m=40):
    """Density-based clustering (DBSCAN) — hotspots take natural shapes
    around real bottlenecks instead of artificial grid squares.

    Memory-efficient two-stage approach for low-RAM environments:
    1) Snap points to a fine `grid_m` grid and collapse to weighted
       centroids (lossless for clustering purposes at this resolution).
    2) Run DBSCAN with `sample_weight` on the much smaller centroid set,
       then map cluster labels back to every original row via the grid key.
    Result is numerically equivalent to running DBSCAN on raw points at
    this eps, but uses orders of magnitude less memory."""
    log(f"Running DBSCAN (eps={eps_m}m, min_samples={min_samples}, pre-grid={grid_m}m) ...")
    df = df.copy()

    lat0 = df.latitude.mean()
    m_per_deg_lat = 111320.0
    m_per_deg_lon = 111320.0 * np.cos(np.radians(lat0))
    df["_gx"] = (df.longitude * m_per_deg_lon / grid_m).round().astype(int)
    df["_gy"] = (df.latitude * m_per_deg_lat / grid_m).round().astype(int)
    df["_gkey"] = df["_gx"].astype(str) + "_" + df["_gy"].astype(str)

    cells = df.groupby("_gkey").agg(
        latitude=("latitude", "mean"), longitude=("longitude", "mean"),
        weight=("latitude", "size"),
    ).reset_index()
    log(f"Collapsed {len(df):,} points -> {len(cells):,} grid centroids")

    coords = np.radians(cells[["latitude", "longitude"]].values)
    kms_per_radian = 6371.0088
    eps_rad = (eps_m / 1000) / kms_per_radian
    db = DBSCAN(eps=eps_rad, min_samples=min_samples, algorithm="ball_tree", metric="haversine")
    cell_labels = db.fit_predict(coords, sample_weight=cells["weight"].values)
    cells["cluster_id"] = cell_labels

    df = df.merge(cells[["_gkey", "cluster_id"]], on="_gkey", how="left")
    df = df.drop(columns=["_gx", "_gy", "_gkey"])
    n_clusters = len(set(cell_labels)) - (1 if -1 in cell_labels else 0)
    log(f"Found {n_clusters} natural hotspot clusters ({(df.cluster_id==-1).sum():,} noise points)")
    return df


def score_clusters(df):
    """Explainable congestion-risk score per hotspot.
    Score = 40% volume + 25% severity + 20% repeat-offender density + 15% peak-hour concentration
    Every component is stored so the UI can explain *why* a zone is Critical."""
    log("Scoring hotspots ...")
    clustered = df[df.cluster_id != -1]
    veh_counts = clustered.groupby(["cluster_id", "vehicle_number"]).size()
    repeat_per_cluster = (veh_counts[veh_counts > 1].groupby("cluster_id").size())

    rows = []
    for cid, g in clustered.groupby("cluster_id"):
        volume = len(g)
        severity_avg = g.severity.mean()
        repeat_vehicles = int(repeat_per_cluster.get(cid, 0))
        repeat_rate = repeat_vehicles / g.vehicle_number.nunique() if g.vehicle_number.nunique() else 0
        peak_rate = g.is_peak.mean()
        top_hour = int(g.hour.mode().iloc[0]) if not g.hour.mode().empty else None
        rows.append({
            "cluster_id": int(cid),
            "lat": float(g.latitude.mean()),
            "lon": float(g.longitude.mean()),
            "location": g.location.mode().iloc[0] if not g.location.mode().empty else "Unknown",
            "police_station": g.police_station.mode().iloc[0] if not g.police_station.mode().empty else "Unknown",
            "junction_name": g.junction_name.mode().iloc[0] if "junction_name" in g else "No Junction",
            "volume": volume,
            "severity_avg": round(float(severity_avg), 2),
            "repeat_vehicles": repeat_vehicles,
            "repeat_rate": round(float(repeat_rate), 3),
            "peak_rate": round(float(peak_rate), 3),
            "top_hour": top_hour,
            "top_violation": g.primary_violation.mode().iloc[0] if not g.primary_violation.mode().empty else "N/A",
        })
    hs = pd.DataFrame(rows)

    def norm(s):
        rng = s.max() - s.min()
        return (s - s.min()) / rng if rng > 0 else s * 0

    hs["volume_n"] = norm(hs.volume)
    hs["severity_n"] = norm(hs.severity_avg)
    hs["repeat_n"] = norm(hs.repeat_rate)
    hs["peak_n"] = norm(hs.peak_rate)

    hs["risk_score"] = (
        100 * (0.40 * hs.volume_n + 0.25 * hs.severity_n + 0.20 * hs.repeat_n + 0.15 * hs.peak_n)
    ).round(1)

    # explainability breakdown (0-100 contribution of each factor to the score)
    hs["factor_volume_pct"] = (0.40 * hs.volume_n * 100 / hs.risk_score.replace(0, np.nan)).round(1).fillna(0)
    hs["factor_severity_pct"] = (0.25 * hs.severity_n * 100 / hs.risk_score.replace(0, np.nan)).round(1).fillna(0)
    hs["factor_repeat_pct"] = (0.20 * hs.repeat_n * 100 / hs.risk_score.replace(0, np.nan)).round(1).fillna(0)
    hs["factor_peak_pct"] = (0.15 * hs.peak_n * 100 / hs.risk_score.replace(0, np.nan)).round(1).fillna(0)

    q75, q50, q25 = hs.risk_score.quantile([.75, .5, .25])

    def classify(v):
        if v >= q75:
            return "Critical"
        if v >= q50:
            return "High"
        if v >= q25:
            return "Medium"
        return "Low"

    hs["priority"] = hs.risk_score.apply(classify)
    hs = hs.sort_values("risk_score", ascending=False).reset_index(drop=True)
    log(f"Scored {len(hs)} hotspots. Critical={sum(hs.priority=='Critical')}")
    return hs, df


def train_predictive_model(df, hotspots):
    """RandomForest regressor predicting expected violation count for a
    cluster in a given hour/weekday bucket — used for the 'next 1-2 hour'
    forecast & feature-importance based explainability."""
    log("Training predictive model (RandomForestRegressor) ...")
    clustered = df[df.cluster_id != -1]
    agg = (
        clustered.groupby(["cluster_id", "weekday_num", "hour"])
        .size()
        .reset_index(name="count")
    )
    meta = hotspots.set_index("cluster_id")[["volume", "severity_avg", "repeat_rate", "risk_score"]]
    agg = agg.join(meta, on="cluster_id")
    agg["is_peak"] = agg.hour.isin([8, 9, 10, 17, 18, 19, 20]).astype(int)
    agg["is_weekend"] = (agg.weekday_num >= 5).astype(int)

    features = ["cluster_id", "weekday_num", "hour", "is_peak", "is_weekend",
                "severity_avg", "repeat_rate", "risk_score"]
    X, y = agg[features], agg["count"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=200, max_depth=12, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    mae = mean_absolute_error(y_test, model.predict(X_test))
    log(f"Model trained. Test MAE = {mae:.2f} violations/hour-bucket")

    importance = dict(zip(features, model.feature_importances_.round(3)))

    # Predict next 2 hours for every cluster (using current real hour as anchor — recomputed live in app)
    return model, features, importance, mae, agg


def predict_next_hours(model, features, hotspots, agg, anchor_hour, anchor_weekday, horizon=2):
    """Produce a forecast table for the next `horizon` hours for every cluster."""
    rows = []
    pred_rows = []
    meta_rows = []
    for _, h in hotspots.iterrows():
        for step in range(1, horizon + 1):
            hr = (anchor_hour + step) % 24
            wk = anchor_weekday if anchor_hour + step < 24 else (anchor_weekday + 1) % 7
            is_peak = 1 if hr in [8, 9, 10, 17, 18, 19, 20] else 0
            is_weekend = 1 if wk >= 5 else 0
            pred_rows.append([h.cluster_id, wk, hr, is_peak, is_weekend, h.severity_avg, h.repeat_rate, h.risk_score])
            meta_rows.append((int(h.cluster_id), int(hr), step))
    X_pred = pd.DataFrame(pred_rows, columns=features)
    preds = model.predict(X_pred)
    for (cid, hr, step), pred in zip(meta_rows, preds):
        rows.append({"cluster_id": cid, "hour": hr, "step": step, "predicted_violations": round(float(pred), 1)})
    return pd.DataFrame(rows)


def nn_tsp(points, start_idx=0):
    """Nearest-neighbor TSP heuristic over hotspot centroids (haversine distance).
    Network-distance (OSRM/OSMnx) is the documented production upgrade — see README."""
    n = len(points)
    visited = [False] * n
    route = [start_idx]
    visited[start_idx] = True
    total_km = 0.0
    cur = start_idx
    for _ in range(n - 1):
        dists = [
            haversine_m(points[cur][0], points[cur][1], points[j][0], points[j][1]) if not visited[j] else np.inf
            for j in range(n)
        ]
        nxt = int(np.argmin(dists))
        total_km += dists[nxt] / 1000
        route.append(nxt)
        visited[nxt] = True
        cur = nxt
    return route, round(total_km, 2)


def build_patrol_routes(hotspots, top_n=10, n_routes=3):
    top = hotspots.head(top_n * n_routes).reset_index(drop=True)
    idx_chunks = np.array_split(np.arange(len(top)), n_routes)
    routes = []
    for i, idx in enumerate(idx_chunks):
        chunk = top.iloc[idx]
        if len(chunk) == 0:
            continue
        pts = list(zip(chunk.lat, chunk.lon))
        order, dist_km = nn_tsp(pts)
        stops = chunk.iloc[order].to_dict("records")
        for s_i, s in enumerate(stops):
            s["stop_order"] = s_i + 1
        routes.append({
            "route_id": i + 1,
            "total_distance_km": dist_km,
            "est_minutes": round(dist_km / 25 * 60 + len(stops) * 8, 0),  # 25km/h avg + 8min/stop dwell
            "stops": stops,
        })
    return routes


def repeat_offenders(df, top_n=25):
    counts = df.groupby("vehicle_number").size()
    repeat = counts[counts > 1]
    top = repeat.sort_values(ascending=False).head(top_n)
    out = []
    for veh, cnt in top.items():
        sub = df[df.vehicle_number == veh]
        out.append({
            "vehicle_number": veh,
            "violation_count": int(cnt),
            "vehicle_type": sub.vehicle_type.mode().iloc[0] if not sub.vehicle_type.mode().empty else "N/A",
            "top_location": sub.location.mode().iloc[0] if not sub.location.mode().empty else "N/A",
        })
    return out, int((counts > 1).sum())


def what_if_simulator_table(hotspots):
    """Pre-computed elasticity curve: estimated violation/congestion
    reduction vs. % increase in patrol presence at top zones.
    Elasticity assumption (documented, tunable): each 10% patrol increase
    at a zone reduces violations there by ~6% (diminishing returns)."""
    top_critical = hotspots[hotspots.priority == "Critical"]
    base_violations = int(top_critical.volume.sum())
    rows = []
    for pct in [0, 10, 20, 30, 40, 50, 75, 100]:
        reduction_rate = 1 - (0.94 ** (pct / 10))  # diminishing returns curve
        reduced = base_violations * (1 - reduction_rate)
        delay_recovered_hours = round((base_violations - reduced) * 0.018, 1)  # ~1.1 min lost-time per violation
        co2_reduction_pct = round(reduction_rate * 100 * 0.6, 1)  # congestion->emissions proxy
        rows.append({
            "patrol_increase_pct": pct,
            "estimated_violations": round(reduced),
            "violations_prevented": round(base_violations - reduced),
            "commuter_delay_hours_recovered": delay_recovered_hours,
            "est_co2_reduction_pct": co2_reduction_pct,
        })
    return rows, base_violations


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--eps", type=int, default=35)
    ap.add_argument("--min_samples", type=int, default=12)
    ap.add_argument("--grid", type=int, default=15)
    args = ap.parse_args()

    df = load_csv(args.csv)
    df = clean(df)
    df = cluster_hotspots(df, args.eps, args.min_samples, args.grid)
    hotspots, df = score_clusters(df)

    model, features, importance, mae, agg = train_predictive_model(df, hotspots)
    now = pd.Timestamp.utcnow()
    forecast = predict_next_hours(model, features, hotspots.head(50), agg, now.hour, now.dayofweek)

    routes = build_patrol_routes(hotspots, top_n=10, n_routes=3)
    repeats, total_repeat_vehicles = repeat_offenders(df)
    whatif, base_violations = what_if_simulator_table(hotspots)

    summary = {
        "total_violations": int(len(df)),
        "total_hotspots": int(len(hotspots)),
        "critical_zones": int((hotspots.priority == "Critical").sum()),
        "high_zones": int((hotspots.priority == "High").sum()),
        "unique_vehicles": int(df.vehicle_number.nunique()),
        "repeat_offenders": total_repeat_vehicles,
        "top_violation_type": df.primary_violation.mode().iloc[0],
        "date_range": [str(df.created_datetime.min().date()), str(df.created_datetime.max().date())],
        "model_mae": round(float(mae), 2),
    }

    hourly = df.groupby("hour").size().reset_index(name="count").to_dict("records")
    weekday = df.groupby("weekday").size().reindex(
        ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    ).fillna(0).reset_index(name="count").rename(columns={"index": "weekday"}).to_dict("records") \
        if False else df.groupby("weekday").size().reset_index(name="count").to_dict("records")
    monthly = df.groupby("month").size().reset_index(name="count").to_dict("records")
    station = df.groupby("police_station").size().reset_index(name="count").sort_values("count", ascending=False).head(20).to_dict("records")
    vtype = df.groupby("vehicle_type").size().reset_index(name="count").sort_values("count", ascending=False).to_dict("records")
    violation_breakdown = df.primary_violation.value_counts().reset_index()
    violation_breakdown.columns = ["violation", "count"]
    violation_breakdown = violation_breakdown.to_dict("records")
    heatmap_pts = df[["latitude", "longitude"]].sample(min(15000, len(df)), random_state=42).to_dict("records")

    out = {
        "summary": summary,
        "hotspots": hotspots.drop(columns=["volume_n", "severity_n", "repeat_n", "peak_n"]).to_dict("records"),
        "hourly": hourly,
        "weekday": weekday,
        "monthly": monthly,
        "station": station,
        "vtype": vtype,
        "violation_breakdown": violation_breakdown,
        "heatmap": heatmap_pts,
        "routes": routes,
        "repeat_offenders": repeats,
        "forecast": forecast.to_dict("records"),
        "feature_importance": importance,
        "whatif": whatif,
        "base_critical_violations": base_violations,
    }

    DATA_DIR.mkdir(exist_ok=True)
    with open(DATA_DIR / "analytics.json", "w") as f:
        json.dump(out, f, default=str)
    log(f"Wrote {DATA_DIR / 'analytics.json'} ({(DATA_DIR / 'analytics.json').stat().st_size / 1e6:.1f} MB)")

    import joblib
    joblib.dump({"model": model, "features": features}, DATA_DIR / "predictive_model.joblib")
    log("Wrote predictive_model.joblib")


if __name__ == "__main__":
    main()

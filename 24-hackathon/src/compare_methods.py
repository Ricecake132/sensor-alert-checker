"""Compare unsupervised sensor-level outlier screening and export dashboard aggregates."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from analyze import FIELDS, RH, TEMP, SERIAL, analyze, load_records

METHODS = ["Rule-based", "Z-score", "IQR", "Isolation Forest"]


def make_features(d: pd.DataFrame, start: pd.Timestamp, days: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Use only sensor-week summaries, not raw records, in the comparison."""
    hours = pd.date_range(start, periods=24 * days, freq="h")
    sensors = sorted(d[SERIAL].unique())
    grid = {field: d.pivot(index="hour", columns=SERIAL, values=field).reindex(index=hours, columns=sensors) for field in FIELDS}
    reported = d.assign(present=True).pivot(index="hour", columns=SERIAL, values="present").reindex(index=hours, columns=sensors).notna()
    reporting_count = reported.sum(axis=1)
    typical = reporting_count.median()
    usable = reporting_count.ge(typical / 2)
    features = pd.DataFrame(index=pd.Index(sensors, name="sensor"))
    features["record_missing_pct"] = 100 * (1 - reported.mean())
    for field, prefix in zip(FIELDS, ("temp", "humidity", "light", "noise")):
        matrix = grid[field]
        # An entirely absent field may be unsupported. Keep it unknown rather than treating it as a failure.
        features[prefix + "_blank_pct"] = (100 * (matrix.isna() & reported).sum() / reported.sum()).where(matrix.count().gt(0))
        features[prefix + "_std"] = matrix.std(ddof=0).where(matrix.count().ge(2))
    for field, prefix in ((TEMP, "temp"), (RH, "humidity")):
        matrix = grid[field]
        valid_count = matrix.count(axis=1)
        median = matrix.median(axis=1).where(usable & valid_count.ge(valid_count.median() / 2))
        features[prefix + "_abs_residual_p95"] = matrix.sub(median, axis=0).abs().quantile(.95)
    rh = grid[RH]
    network = pd.DataFrame({
        "hour": hours,
        "reporting_sensors": reporting_count.values,
        "valid_humidity_sensors": rh.count(axis=1).values,
        "median_humidity": rh.median(axis=1).where(usable).values,
        "humidity_q25": rh.quantile(.25, axis=1).where(usable).values,
        "humidity_q75": rh.quantile(.75, axis=1).where(usable).values,
        "humidity_alarms": rh.ge(90).sum(axis=1).values,
        "low_reporting": (~usable).values,
    })
    daily_parts = []
    for sensor in sensors:
        data = pd.DataFrame({
            "sensor": sensor,
            "date": pd.date_range(start, periods=days, freq="D"),
            "recorded_hours": reported[sensor].groupby(hours.normalize()).sum().values,
            "valid_humidity_hours": rh[sensor].groupby(hours.normalize()).count().values,
            "mean_humidity": rh[sensor].groupby(hours.normalize()).mean().values,
            "mean_temperature": grid[TEMP][sensor].groupby(hours.normalize()).mean().values,
        })
        daily_parts.append(data)
    return features, network, pd.concat(daily_parts, ignore_index=True)


def compare(features: pd.DataFrame, rule_sensors: set[str], contamination: float = .10):
    if not 0 < contamination <= .5:
        raise ValueError("contamination must be in (0, .5]")
    if len(features) < 4:
        raise ValueError("At least four sensors are required.")
    # Use a shared feature matrix. Unknown values are neutral median-imputed for screening only.
    x = features.replace([np.inf, -np.inf], np.nan)
    dropped = list(x.columns[x.isna().all()])
    x = x.drop(columns=dropped)
    x = x.fillna(x.median())
    nonconstant = x.std(ddof=0).gt(1e-12)
    active = x.loc[:, nonconstant]
    if active.empty:
        raise ValueError("No nonconstant features available.")
    z = active.sub(active.mean()).div(active.std(ddof=0)).abs()
    zmax = z.max(axis=1)
    q1, q3 = active.quantile(.25), active.quantile(.75)
    iqr = q3 - q1
    usable_iqr = iqr.gt(1e-12)
    iqr_hits = active.lt(q1 - 1.5 * iqr) | active.gt(q3 + 1.5 * iqr)
    iqr_flag = iqr_hits.loc[:, usable_iqr].any(axis=1)
    # Scaling for transparency; trees do not require a standardized scale.
    isolation = IsolationForest(n_estimators=200, contamination=contamination, random_state=42, n_jobs=1)
    standardized = active.sub(active.mean()).div(active.std(ddof=0))
    iso_flag = isolation.fit_predict(standardized) == -1
    scores = -isolation.decision_function(standardized)
    flagged = pd.DataFrame({
        "Rule-based": features.index.isin(rule_sensors),
        "Z-score": zmax.ge(3).values,
        "IQR": iqr_flag.values,
        "Isolation Forest": iso_flag,
        "max_abs_z": zmax.values,
        "iqr_feature_hits": iqr_hits.loc[:, usable_iqr].sum(axis=1).values,
        "isolation_anomaly_score": scores,
    }, index=features.index)
    flagged["methods_flagged"] = flagged[METHODS].sum(axis=1)
    sets = {name: set(flagged.index[flagged[name]]) for name in METHODS}
    summary = pd.DataFrame([{
        "method": name,
        "flagged_sensors": len(sets[name]),
        "overlap_with_rule_based": len(sets[name] & sets["Rule-based"]),
        "jaccard_with_rule_based": len(sets[name] & sets["Rule-based"]) / len(sets[name] | sets["Rule-based"]) if sets[name] | sets["Rule-based"] else 1.0,
    } for name in METHODS])
    overlap = pd.DataFrame({b: {a: len(sets[a] & sets[b]) for a in METHODS} for b in METHODS})
    overlap.index.name = "method"
    meta = {
        "sample_sensors": len(features),
        "input_features": list(features.columns),
        "active_features": list(active.columns),
        "all_missing_features_excluded": dropped,
        "constant_features_excluded": list(x.columns[~nonconstant]),
        "zero_iqr_features_excluded": list(iqr.index[~usable_iqr]),
        "unknown_values": "median imputed for model screening only; published feature table retains blanks",
        "z_score_threshold": 3,
        "iqr_multiplier": 1.5,
        "isolation_forest_contamination": contamination,
        "random_state": 42,
        "note": "Retrospective exploratory screening. No fault labels; overlap is not accuracy.",
    }
    return features.join(flagged), summary, overlap, meta


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--start", default="2026-11-30")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--contamination", type=float, default=.10)
    p.add_argument("--out", type=Path, default=Path("results"))
    args = p.parse_args()
    if args.days < 1:
        p.error("--days must be positive")
    start = pd.Timestamp(args.start).normalize()
    d, _ = load_records(args.csv, start, args.days)
    _, _, flags, _, _ = analyze(args.csv, start, args.days)
    rule_sensors = set(flags.loc[flags["sensor"].ne(""), "sensor"])
    features, network, daily = make_features(d, start, args.days)
    table, summary, overlap, meta = compare(features, rule_sensors, args.contamination)
    args.out.mkdir(parents=True, exist_ok=True)
    table.round(6).to_csv(args.out / "sensor_method_flags.csv")
    summary.round(6).to_csv(args.out / "method_summary.csv", index=False)
    overlap.to_csv(args.out / "method_overlap.csv")
    network.round(4).to_csv(args.out / "network_hourly.csv", index=False)
    daily.round(4).to_csv(args.out / "sensor_daily.csv", index=False)
    (args.out / "method_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(summary.to_string(index=False))
    print("\nPairwise flagged-sensor overlap:\n" + overlap.to_string())


if __name__ == "__main__":
    main()

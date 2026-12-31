from pathlib import Path
import pandas as pd

INCIDENTS_CSV = Path("data/raw/incidents/incident_event_log.csv")
_df_cache: pd.DataFrame | None = None


def _load_incidents() -> pd.DataFrame:
    global _df_cache
    if _df_cache is None:
        df = pd.read_csv(INCIDENTS_CSV, low_memory=False)
        # Keep the latest record per unique incident for accurate summary stats
        df["sys_updated_at_dt"] = pd.to_datetime(
            df["sys_updated_at"], dayfirst=True, errors="coerce"
        )
        df = df.sort_values("sys_updated_at_dt").drop_duplicates("number", keep="last")

        df["opened_at_dt"] = pd.to_datetime(df["opened_at"], dayfirst=True, errors="coerce")
        df["resolved_at_dt"] = pd.to_datetime(df["resolved_at"], dayfirst=True, errors="coerce")
        df["resolution_hours"] = (
            df["resolved_at_dt"] - df["opened_at_dt"]
        ).dt.total_seconds() / 3600.0
        _df_cache = df
    return _df_cache


def get_overall_kpis() -> dict:
    df = _load_incidents()
    sla_rate = (df["made_sla"] == True).mean() * 100
    valid_res = df["resolution_hours"].dropna()
    return {
        "total_unique_incidents": int(len(df)),
        "sla_met_percent": round(float(sla_rate), 2),
        "avg_resolution_hours": round(float(valid_res.mean()), 2),
        "median_resolution_hours": round(float(valid_res.median()), 2),
        "avg_reassignments": round(float(df["reassignment_count"].mean()), 2),
        "incidents_reassigned_gt_3": int((df["reassignment_count"] > 3).sum()),
        "incidents_reopened_gte_2": int((df["reopen_count"] >= 2).sum()),
    }


def get_top_bottleneck_groups(top_n: int = 5) -> list[dict]:
    df = _load_incidents()
    grouped = (
        df.groupby("assignment_group", dropna=True)
        .agg(
            incidents=("number", "count"),
            avg_resolution_hours=("resolution_hours", "mean"),
            sla_violation_rate=("made_sla", lambda s: (s == False).mean() * 100),
            avg_reassignments=("reassignment_count", "mean"),
        )
        .reset_index()
    )
    # Filter groups with at least 50 incidents to avoid tiny-sample noise
    grouped = grouped[grouped["incidents"] >= 50]
    grouped = grouped.sort_values("avg_resolution_hours", ascending=False).head(top_n)
    return [
        {
            "assignment_group": str(row["assignment_group"]),
            "incidents": int(row["incidents"]),
            "avg_resolution_hours": round(float(row["avg_resolution_hours"]), 2),
            "sla_violation_percent": round(float(row["sla_violation_rate"]), 2),
            "avg_reassignments": round(float(row["avg_reassignments"]), 2),
        }
        for _, row in grouped.iterrows()
    ]


def get_priority_breakdown() -> list[dict]:
    df = _load_incidents()
    grouped = (
        df.groupby("priority", dropna=True)
        .agg(
            incidents=("number", "count"),
            sla_met_percent=("made_sla", lambda s: (s == True).mean() * 100),
            avg_resolution_hours=("resolution_hours", "mean"),
        )
        .reset_index()
        .sort_values("priority")
    )
    return [
        {
            "priority": str(row["priority"]),
            "incidents": int(row["incidents"]),
            "sla_met_percent": round(float(row["sla_met_percent"]), 2),
            "avg_resolution_hours": round(float(row["avg_resolution_hours"]), 2),
        }
        for _, row in grouped.iterrows()
    ]
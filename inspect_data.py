import json
from pathlib import Path
import pandas as pd

print("=" * 60)
print("1. IT SUPPORT TICKETS (Zenodo)")
print("=" * 60)
tickets_dir = Path("data/raw/tickets")
X_train = pd.read_csv(tickets_dir / "X_train.csv")
y_train = pd.read_csv(tickets_dir / "y_train.csv")
X_test = pd.read_csv(tickets_dir / "X_test.csv")
y_test = pd.read_csv(tickets_dir / "y_test.csv")

print(f"X_train shape: {X_train.shape} | y_train shape: {y_train.shape}")
print(f"X_test shape : {X_test.shape} | y_test shape : {y_test.shape}")
print("X_train columns:", list(X_train.columns))
print("y_train columns:", list(y_train.columns))
print("\nSample X_train row:\n", X_train.head(2).to_dict(orient="records"))
print("\ny_train value counts:\n", y_train.iloc[:, 0].value_counts(dropna=False))

print("\n" + "=" * 60)
print("2. INCIDENT EVENT LOG (UCI 498)")
print("=" * 60)
inc_df = pd.read_csv("data/raw/incidents/incident_event_log.csv", low_memory=False)
print(f"Shape: {inc_df.shape}")
print("Unique incidents ('number'):", inc_df["number"].nunique() if "number" in inc_df.columns else "N/A")
print("Columns:", list(inc_df.columns))
if "incident_state" in inc_df.columns:
    print("\nTop incident states:\n", inc_df["incident_state"].value_counts().head(8))

print("\n" + "=" * 60)
print("3. ITSM CHANGE MANAGEMENT BENCHMARK (Hugging Face)")
print("=" * 60)
cb_dir = Path("data/raw/change_benchmark")
for name in ["cmdb.json", "incidents.json", "scenarios.json"]:
    with open(cb_dir / name, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"\n--- {name} ---")
    print("Type:", type(data).__name__)
    if isinstance(data, list):
        print(f"Items: {len(data)}")
        print("Sample keys:", list(data[0].keys()) if data and isinstance(data[0], dict) else type(data[0]).__name__)
    elif isinstance(data, dict):
        print("Top-level keys:", list(data.keys()))

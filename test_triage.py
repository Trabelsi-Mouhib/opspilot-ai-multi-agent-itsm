import json
import pandas as pd
from backend.app.agents.ticket_triage import triage_app

# Test 1: Realistic file share access request
sample_ticket = "I need Read/Write access to the \\\\fileserver\\finance-reports folder for the Q4 audit."

print("=" * 60)
print("TEST 1: Sample Ticket")
print("=" * 60)
result = triage_app.invoke({"ticket_text": sample_ticket})
print(f"Category : {result['category']} ({result['priority']})")
print(f"Reason   : {result['classification_reasoning']}")
print(f"Sources  : {[d['source'] for d in result['retrieved_docs']]}")
print("Recommendation:\n", json.dumps(result["final_recommendation"], indent=2))

# Test 2: First ticket from Zenodo X_test.csv
X_test = pd.read_csv("data/raw/tickets/X_test.csv")
y_test = pd.read_csv("data/raw/tickets/y_test.csv")
row = X_test.merge(y_test, on="id").iloc[0]

print("\n" + "=" * 60)
print(f"TEST 2: Real Zenodo Ticket (ID: {row['id']}, Truth: {row['category_truth']})")
print("=" * 60)
print("Text:", row["text"])
res2 = triage_app.invoke({"ticket_text": str(row["text"])})
print(f"Predicted: {res2['category']} ({res2['priority']})")
print("Recommendation:\n", json.dumps(res2["final_recommendation"], indent=2))
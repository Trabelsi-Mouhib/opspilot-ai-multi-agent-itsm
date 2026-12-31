import json
from backend.app.agents.change_management import change_app

config = {"configurable": {"thread_id": "rfc-db-migration-001"}}

print("=" * 60)
print("PHASE 1: Running Agents up to Human Approval Gate")
print("=" * 60)
state = change_app.invoke({"scenario_id": "db-migration", "human_decision": ""}, config=config)

print("\n--- Risk Assessment ---")
print(json.dumps(state["risk_assessment"], indent=2))

print("\n--- Draft RFC ---")
print(json.dumps(state["rfc_draft"], indent=2))

snapshot = change_app.get_state(config)
print(f"\n[PAUSED] Next node waiting for human approval: {snapshot.next}")

# Simulate Human CAB Reviewer decision
decision = input("\nApprove this RFC? (approved/rejected): ").strip().lower()
change_app.update_state(config, {"human_decision": decision})

print("\n" + "=" * 60)
print("PHASE 2: Resuming Graph After Human Decision")
print("=" * 60)
final_state = change_app.invoke(None, config=config)
print("Final Status:", final_state["final_status"])
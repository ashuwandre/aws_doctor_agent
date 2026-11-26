"""Run a full local synthetic workflow test without AWS credentials or API keys."""
from langgraph.types import Command
from workflow import graph
from dummy_data import SAMPLE_REPORT

config = {"configurable": {"thread_id": "local-test-001"}}

print("\n1) Analyze sample report")
result = graph.invoke(
    {"report": SAMPLE_REPORT, "patient_email": "verified-test@example.com"},
    config=config,
)
print("Summary:", result.get("summary"))
print("Extracted:", result.get("values"))
print("Paused nodes:", graph.get_state(config).next)

snapshot = graph.get_state(config)
if "approval" in snapshot.next:
    slot = snapshot.values["slots"][0]
    print("\n2) Resume with explicit human approval for:", slot)
    final = graph.invoke(
        Command(resume={"approved": True, "slot": slot}),
        config=config,
    )
    print(final.get("booking_result"))

print("\nLocal workflow test finished.")
print("Email defaults to dry-run; no real email is sent.")

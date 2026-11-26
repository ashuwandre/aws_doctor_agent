import os
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt

from agent import create_summary
from tools import (
    extract_report, search_reference,
    check_doctor_availability, book_appointment
)


class ReportState(TypedDict, total=False):
    report: str
    patient_email: str
    values: dict
    references: dict
    summary: str
    flagged: bool
    slots: list
    selected_slot: str
    approved: bool
    booking_result: str


def analyze(state):
    values = extract_report.invoke({"report": state["report"]})
    references = {
        "creatinine": search_reference.invoke({"test_name": "creatinine"}),
        "tac": search_reference.invoke({"test_name": "tac"}),
    }
    print("\n--- CREATININE SEARCH RESULTS ---")
    print(references["creatinine"])

    print("\n--- TACROLIMUS SEARCH RESULTS ---")
    print(references["tac"])
    # Demo routing only: explicit lab flags in the supplied report trigger HITL.
    flagged = bool(values.get("lab_flags"))
    return {
        "values": values,
        "references": references,
        "flagged": flagged,
        "summary": create_summary(state["report"], values, references),
    }


def availability(state):
    return {"slots": check_doctor_availability.invoke({})}


def approval(state):
    decision = interrupt({
        "message": "Review and approve a fictional appointment slot.",
        "doctor": "Dr. Varke",
        "available_slots": state["slots"],
    })
    return {
        "approved": bool(decision.get("approved")),
        "selected_slot": decision.get("slot", ""),
    }


def booking(state):
    if not state.get("approved"):
        return {"booking_result": "Booking rejected. No booking or email sent."}
    return {
        "booking_result": book_appointment.invoke({
            "slot": state["selected_slot"],
            "patient_email": state["patient_email"],
        })
    }


def route_after_analysis(state):
    return "availability" if state.get("flagged") else END


def route_after_approval(state):
    return "booking" if state.get("approved") else END


builder = StateGraph(ReportState)
builder.add_node("analyze", analyze)
builder.add_node("availability", availability)
builder.add_node("approval", approval)
builder.add_node("booking", booking)
builder.add_edge(START, "analyze")
builder.add_conditional_edges(
    "analyze", route_after_analysis,
    {"availability": "availability", END: END}
)
builder.add_edge("availability", "approval")
builder.add_conditional_edges(
    "approval", route_after_approval,
    {"booking": "booking", END: END}
)
builder.add_edge("booking", END)

# Local default: InMemorySaver. For deployed AgentCore, enable durable
# AgentCore Memory checkpointing by setting AGENTCORE_MEMORY_ID.
if os.getenv("AGENTCORE_MEMORY_ID"):
    from langgraph_checkpoint_aws import AgentCoreMemorySaver
    checkpointer = AgentCoreMemorySaver(
        os.environ["AGENTCORE_MEMORY_ID"],
        region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
    )
else:
    checkpointer = InMemorySaver()

graph = builder.compile(checkpointer=checkpointer)

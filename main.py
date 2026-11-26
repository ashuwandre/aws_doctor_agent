"""Amazon Bedrock AgentCore Runtime entry point."""
import uuid
from dotenv import load_dotenv
load_dotenv()

from bedrock_agentcore import BedrockAgentCoreApp
from langgraph.types import Command
from workflow import graph
from tools import send_tablet_reminder
from storage import save_report, save_appointment

app = BedrockAgentCoreApp()


def make_config(payload, context):
    thread_id = payload.get("thread_id") or context.session_id
    # Cognito subject is supplied by the authenticated Streamlit client.
    actor_id = payload.get("user_id") or payload.get("actor_id") or "healthcare-demo-user"
    return {"configurable": {"thread_id": thread_id, "actor_id": actor_id}}


@app.entrypoint
def healthcare_agent(payload, context):
    action = payload.get("action", "health")

    if action == "health":
        return {"status": "ok", "service": "healthcare-agentcore-runtime"}

    if action == "analyze_report":
        if not payload.get("report"):
            return {"error": "report is required"}
        user_id = payload.get("user_id") or "local-demo-user"
        config = make_config(payload, context)
        report_id = str(uuid.uuid4())
        graph.invoke({
            "report": payload["report"],
            "patient_email": payload.get("patient_email", ""),
            "user_id": user_id,
            "report_id": report_id,
        }, config=config)
        snapshot = graph.get_state(config)
        state = snapshot.values

        # Store the original report and metadata after extraction.
        storage_result = save_report(
            payload["report"], user_id, state.get("values", {})
        )
        if storage_result.get("stored"):
            report_id = storage_result["report_id"]

        needs_approval = "approval" in snapshot.next
        return {
            "status": "awaiting_approval" if needs_approval else "completed",
            "summary": state.get("summary", ""),
            "values": state.get("values", {}),
            "references": state.get("references", {}),
            "flagged_for_review": state.get("flagged", False),
            "available_slots": state.get("slots", []),
            "needs_approval": needs_approval,
            "thread_id": config["configurable"]["thread_id"],
            "actor_id": config["configurable"]["actor_id"],
            "user_id": user_id,
            "report_id": report_id,
            "storage": storage_result,
        }

    if action == "resume_appointment":
        config = make_config(payload, context)
        graph.invoke(Command(resume={
            "approved": bool(payload.get("approved", False)),
            "slot": payload.get("slot", ""),
        }), config=config)
        state = graph.get_state(config).values
        user_id = payload.get("user_id") or payload.get("actor_id") or "local-demo-user"
        approved = bool(state.get("approved"))
        booking_result = state.get("booking_result", "No booking created.")
        appointment_storage = save_appointment(
            appointment_id=str(uuid.uuid4()),
            user_id=user_id,
            report_id=payload.get("report_id", ""),
            slot=state.get("selected_slot", ""),
            status="APPROVED_DEMO" if approved else "REJECTED",
            booking_result=booking_result,
        )
        return {
            "status": "completed",
            "booking_result": booking_result,
            "appointment_storage": appointment_storage,
            "thread_id": config["configurable"]["thread_id"],
        }

    if action == "tablet_reminder":
        return send_tablet_reminder()

    return {"error": "Unknown action"}


if __name__ == "__main__":
    app.run()

import os
import re
import requests
import boto3
from langchain.tools import tool
from dummy_data import DOCTOR_SLOTS


@tool
def extract_report(report: str) -> dict:
    """Extract creatinine, tacrolimus and explicit lab flags from report text."""
    creatinine = re.search(
        r"(?:Serum\s+)?Creatinine:\s*([0-9]+(?:\.[0-9]+)?)",
        report, re.IGNORECASE
    )
    tac = re.search(
        r"Tacrolimus\s*\(TAC\):\s*([0-9]+(?:\.[0-9]+)?)",
        report, re.IGNORECASE
    )
    flags = re.findall(
        r"Lab\s+Flag:\s*(HIGH|LOW|REVIEW)",
        report, re.IGNORECASE
    )
    return {
        "creatinine": float(creatinine.group(1)) if creatinine else None,
        "tac": float(tac.group(1)) if tac else None,
        "lab_flags": [x.upper() for x in flags],
    }


@tool
def nimble_search(query: str, max_results: int = 5) -> list:
    """
    Search the live web using Nimble Search API.
    Returns titles, URLs, descriptions and page content when available.
    Requires NIMBLE_API_KEY in the environment.
    """
    api_key = os.getenv("NIMBLE_API_KEY")
    if not api_key:
        return [{
            "error": "Nimble is not configured.",
            "message": "Add NIMBLE_API_KEY to your .env file."
        }]

    from nimble_python import Nimble

    client = Nimble(api_key=api_key, timeout=45.0)
    response = client.search(
        query=query,
        focus="general",
        search_depth="standard",
        max_results=max(1, min(max_results, 10)),
        country="IN",
        locale="en",
        output_format="markdown",
        full_content=False,
    )

    results = []
    for item in response.results:
        results.append({
            "title": item.title,
            "url": item.url,
            "description": item.description,
            "content": item.content,
        })

    return results


@tool
def search_reference(test_name: str) -> list:
    """
    Search trusted medical websites for general information about a lab test.
    This does not determine an individual's clinical target or diagnose.
    """
    queries = {
        "creatinine": (
            "Serum creatinine blood test interpretation and laboratory "
            "reference intervals for adults"
        ),
        "tac": (
            "Tacrolimus blood test therapeutic drug monitoring transplant "
            "target levels depend on transplant type and time after transplant"
        ),
    }

    query = queries.get(
        test_name.lower(),
        f"{test_name} laboratory test interpretation"
    )

    # Restrict search to established health-information domains.
    api_key = os.getenv("NIMBLE_API_KEY")
    if not api_key:
        return nimble_search.invoke({
            "query": query + " site:medlineplus.gov OR site:nhs.uk OR site:mayoclinic.org",
            "max_results": 5,
        })

    from nimble_python import Nimble

    client = Nimble(api_key=api_key, timeout=45.0)
    response = client.search(
        query=query,
        focus="general",
        search_depth="standard",
        max_results=5,
        country="IN",
        locale="en",
        output_format="markdown",
        full_content=False,
        include_domains=[
            "medlineplus.gov",
            "nhs.uk",
            "mayoclinic.org",
            "clevelandclinic.org",
        ],
    )

    return [
        {
            "title": item.title,
            "url": item.url,
            "description": item.description,
            "content": item.content,
        }
        for item in response.results
    ]

@tool
def check_doctor_availability() -> list:
    """Return fictional appointment slots for Dr. Varke."""
    return DOCTOR_SLOTS


def send_email_ses(to_email: str, subject: str, body: str) -> dict:
    """Send a real email through Amazon SES only when explicitly enabled."""
    if os.getenv("SEND_EMAILS", "false").lower() != "true":
        return {
            "sent": False,
            "mode": "dry_run",
            "message": "Email was prepared but not sent. Set SEND_EMAILS=true to enable SES."
        }

    sender = os.getenv("SES_FROM_EMAIL")
    if not sender:
        raise ValueError("SES_FROM_EMAIL is required when SEND_EMAILS=true.")

    ses = boto3.client(
        "sesv2",
        region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    )
    result = ses.send_email(
        FromEmailAddress=sender,
        Destination={"ToAddresses": [to_email]},
        Content={
            "Simple": {
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {"Text": {"Data": body, "Charset": "UTF-8"}},
            }
        },
    )
    return {"sent": True, "message_id": result.get("MessageId")}


@tool
def book_appointment(slot: str, patient_email: str) -> str:
    """Create a dummy appointment and send its confirmation only after HITL approval."""
    if slot not in DOCTOR_SLOTS:
        return "Booking not created: selected slot is unavailable."

    subject = "Demo appointment confirmation - Dr. Varke"
    body = (
        "Your DEMO appointment is confirmed.\n"
        "Doctor: Dr. Varke\n"
        f"Appointment: {slot}\n\n"
        "This is a fictional appointment for software testing. "
        "No real doctor booking has been made."
    )
    email_status = send_email_ses(patient_email, subject, body)
    return (
        "DEMO APPOINTMENT CREATED\n"
        f"Doctor: Dr. Varke\nSlot: {slot}\n"
        f"Email status: {email_status}\n"
        "This is not a real medical appointment."
    )


def send_tablet_reminder() -> dict:
    medicine = os.getenv("REMINDER_LABEL", "Prescribed tablet")
    directions = os.getenv("REMINDER_DIRECTIONS", "Follow your prescription")
    body = (
        "DAILY TABLET REMINDER\n"
        "It is 9:00 PM Asia/Kolkata.\n"
        f"Reminder: {medicine}\n"
        f"Directions: {directions}\n"
        "Please follow your prescription. This reminder does not determine "
        "medicine or dosage."
    )
    recipient = os.getenv("REMINDER_TO_EMAIL")
    if not recipient:
        print(body)
        return {"status": "logged_only", "message": body}

    status = send_email_ses(
        recipient,
        "Daily tablet reminder",
        body,
    )
    return {"status": "completed", "email": status}

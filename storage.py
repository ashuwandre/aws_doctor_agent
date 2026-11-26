"""Small S3 + DynamoDB helpers used by the AgentCore Runtime."""
import os
import uuid
from datetime import datetime, timezone

import boto3


def _region():
    return os.getenv("AWS_DEFAULT_REGION", "us-east-1")


def save_report(report_text: str, user_id: str, values: dict | None = None) -> dict:
    """Store the original report in private S3 and its metadata in DynamoDB.

    Configure REPORTS_BUCKET and REPORTS_TABLE to enable storage.
    The AgentCore Runtime execution role needs s3:PutObject and
    dynamodb:PutItem permissions.
    """
    bucket = os.getenv("REPORTS_BUCKET")
    table_name = os.getenv("REPORTS_TABLE")
    if not bucket or not table_name:
        return {"stored": False, "reason": "S3/DynamoDB not configured"}

    report_id = str(uuid.uuid4())
    object_key = f"reports/{user_id}/{report_id}.txt"

    s3 = boto3.client("s3", region_name=_region())
    s3.put_object(
        Bucket=bucket,
        Key=object_key,
        Body=report_text.encode("utf-8"),
        ContentType="text/plain; charset=utf-8",
        ServerSideEncryption="AES256",
        Metadata={"user-id": user_id, "report-id": report_id},
    )

    item = {
        "report_id": report_id,
        "user_id": user_id,
        "s3_key": object_key,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "UPLOADED",
    }
    if values:
        for key in ("creatinine", "tac", "lab_flags"):
            if key in values and values[key] is not None:
                item[key] = values[key]

    dynamodb = boto3.resource("dynamodb", region_name=_region())
    dynamodb.Table(table_name).put_item(Item=item)
    return {"stored": True, "report_id": report_id, "s3_key": object_key}


def save_appointment(
    appointment_id: str,
    user_id: str,
    report_id: str,
    slot: str,
    status: str,
    booking_result: str,
) -> dict:
    """Save the HITL decision/appointment record in DynamoDB."""
    table_name = os.getenv("APPOINTMENTS_TABLE")
    if not table_name:
        return {"stored": False, "reason": "APPOINTMENTS_TABLE not configured"}

    item = {
        "appointment_id": appointment_id,
        "user_id": user_id,
        "report_id": report_id or "unknown",
        "doctor": "Dr. Varke (fictional demo)",
        "slot": slot or "not selected",
        "status": status,
        "booking_result": booking_result,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    dynamodb = boto3.resource("dynamodb", region_name=_region())
    dynamodb.Table(table_name).put_item(Item=item)
    return {"stored": True, "appointment_id": appointment_id}

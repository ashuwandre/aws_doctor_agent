"""Create an EventBridge schedule that invokes the AgentCore Runtime every day at 9 PM IST."""
import os
import json
import base64
import boto3
from dotenv import load_dotenv
load_dotenv()

region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
runtime_arn = os.environ["AGENTCORE_RUNTIME_ARN"]
role_arn = os.environ["SCHEDULER_ROLE_ARN"]

scheduler = boto3.client("scheduler", region_name=region)
payload_bytes = json.dumps({"action": "tablet_reminder"}).encode("utf-8")
target_input = {
    "agentRuntimeArn": runtime_arn,
    "runtimeSessionId": "daily-tablet-reminder-session-00000001",
    # AWS SDK universal targets represent Blob inputs as base64 strings.
    "payload": base64.b64encode(payload_bytes).decode("ascii"),
    "contentType": "application/json",
    "accept": "application/json",
    "qualifier": "DEFAULT",
}

response = scheduler.create_schedule(
    Name="healthcare-agentcore-daily-tablet-reminder",
    Description="Daily 9 PM Asia/Kolkata reminder through AgentCore Runtime",
    ScheduleExpression="cron(0 21 * * ? *)",
    ScheduleExpressionTimezone="Asia/Kolkata",
    FlexibleTimeWindow={"Mode": "OFF"},
    State="ENABLED",
    Target={
        "Arn": "arn:aws:scheduler:::aws-sdk:bedrockagentcore:invokeAgentRuntime",
        "RoleArn": role_arn,
        "Input": json.dumps(target_input),
        "RetryPolicy": {"MaximumRetryAttempts": 2},
    },
)
print(response.get("ScheduleArn"))

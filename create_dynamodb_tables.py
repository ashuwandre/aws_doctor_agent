"""Create the two small DynamoDB tables used by this learning project."""
import os
import boto3

region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
dynamodb = boto3.client("dynamodb", region_name=region)

tables = [
    ("healthcare-reports", "report_id"),
    ("healthcare-appointments", "appointment_id"),
]

for table_name, key_name in tables:
    try:
        dynamodb.describe_table(TableName=table_name)
        print(f"Already exists: {table_name}")
    except dynamodb.exceptions.ResourceNotFoundException:
        dynamodb.create_table(
            TableName=table_name,
            AttributeDefinitions=[{"AttributeName": key_name, "AttributeType": "S"}],
            KeySchema=[{"AttributeName": key_name, "KeyType": "HASH"}],
            BillingMode="PAY_PER_REQUEST",
        )
        print(f"Creating: {table_name}")

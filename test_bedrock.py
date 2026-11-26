import boto3

client = boto3.client(
    "bedrock-runtime",
    region_name="us-east-1"
)

response = client.converse(
    modelId="us.openai.gpt-6-astra",
    messages=[
        {
            "role": "user",
            "content": [
                {"text": "Explain Amazon Bedrock in simple words."}
            ]
        }
    ],
    inferenceConfig={
        "maxTokens": 200,
        "temperature": 0.3
    }
)

print(response["output"]["message"]["content"][0]["text"])

# ________________________________________________________________

# from langchain_aws import ChatBedrockConverse

# llm = ChatBedrockConverse(
#     model="openai.gpt-6-astra",
#     region_name="us-east-1",
#     max_tokens=200,
#     temperature=0.3
# )
# response = llm.invoke("Explain Amazon Bedrock in simple words.")
# print(response.content)
# print("LangChain Bedrock model configured successfully!")

# _____________________________________________________________________

# import boto3

# s3 = boto3.client(
#     "s3",
#     region_name="us-east-1"
# )

# response = s3.list_buckets()

# print("S3 connection successful!")

# for bucket in response["Buckets"]:
#     print(bucket["Name"])
    
    
# ___________________________________________________________


# import boto3

# BUCKET_NAME = "healthcare-agentcore-reports-330829569504"

# s3 = boto3.client(
#     "s3",
#     region_name="ap-southeast-2"
# )

# # Create a sample report
# report = """
# Patient ID: DEMO001
# Creatinine: 1.8
# Tacrolimus: 12.0
# Lab Flag: HIGH
# Lab Flag: REVIEW
# """

# # Upload report to S3
# s3.put_object(
#     Bucket=BUCKET_NAME,
#     Key="reports/sample_report.txt",
#     Body=report.encode("utf-8"),
#     ContentType="text/plain"
# )

# print("Report uploaded successfully to S3!")

# ________________________________________________________


# import boto3
# from datetime import datetime, timezone
# from decimal import Decimal

# # AWS configuration
# REGION = "ap-southeast-2"

# # DynamoDB connection
# dynamodb = boto3.resource(
#     "dynamodb",
#     region_name=REGION
# )

# # Get both tables
# reports_table = dynamodb.Table("healthcare-reports")
# appointments_table = dynamodb.Table("healthcare-appointments")


# # 1. Insert report record
# report_item = {
#     "report_id": "R001",
#     "patient_id": "DEMO001",
#     "s3_key": "reports/sample_report.txt",
#     "creatinine": Decimal("1.8"),
#     "tac": Decimal("12.0"),
#     "lab_flags": ["HIGH", "REVIEW"],
#     "created_at": datetime.now(timezone.utc).isoformat()
# }

# reports_table.put_item(Item=report_item)

# print("Report record inserted successfully!")


# # 2. Insert appointment record
# appointment_item = {
#     "appointment_id": "APT001",
#     "report_id": "R001",
#     "patient_id": "DEMO001",
#     "doctor": "Dr. Varke",
#     "selected_slot": "24-Nov-2026 10:00 AM",
#     "status": "APPROVED",
#     "created_at": datetime.now(timezone.utc).isoformat()
# }

# appointments_table.put_item(Item=appointment_item)

# print("Appointment record inserted successfully!")


# # 3. Retrieve report record
# report_response = reports_table.get_item(
#     Key={"report_id": "R001"}
# )

# print("\nRetrieved Report:")
# print(report_response.get("Item"))


# # 4. Retrieve appointment record
# appointment_response = appointments_table.get_item(
#     Key={"appointment_id": "APT001"}
# )

# print("\nRetrieved Appointment:")
# print(appointment_response.get("Item"))

# ______________________________________________________
 
 
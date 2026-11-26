# Healthcare AgentCore Demo - Complete Learning Version

This project is designed so that the **agent backend runs in Amazon Bedrock
AgentCore Runtime**. Streamlit is a client only. EventBridge Scheduler invokes
the AgentCore reminder action daily at 9 PM Asia/Kolkata.

## Features included

- Amazon Bedrock model mode using LangChain `create_agent` and `ChatBedrockConverse`
- LangGraph workflow with interrupt/resume HITL
- Report extraction for creatinine and tacrolimus
- Nimble live web search through the official Python SDK (API key required)
- Amazon SES email sending (disabled by default; enable explicitly)
- Fictional Dr. Varke availability and appointment booking
- Daily EventBridge Scheduler -> AgentCore Runtime reminder
- AgentCore Memory checkpointer option for durable HITL
- Local workflow test without AWS credentials or paid APIs

## Safety

Use synthetic report data only. This is a learning demo, not a medical product.
It does not diagnose, decide clinical thresholds, recommend medication changes,
contact a real doctor, or make a real appointment. The doctor and slots are
fictional. The sample HIGH/REVIEW flags are synthetic labels only.

## 1. Local setup and test (no AWS keys/API keys required)

Install Python 3.10+.

Windows PowerShell:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy sample_report.txt content into a text file or use the included file.
Run:
```powershell
python local_test.py
```

Expected:
- Extracts creatinine and TAC.
- Displays a local summary.
- Pauses at HITL.
- Resumes after a simulated approval.
- Email stays in dry-run mode because SEND_EMAILS=false.

Nimble web search and Bedrock inference are not called in this local mode unless configured.

## 2. Enable Nimble Search

Install is included in requirements.txt (`nimble_python`). Create a Nimble
account and obtain an API key from:
https://online.nimbleway.com/settings/api-keys

Set in `.env`:
```env
NIMBLE_API_KEY=your_nimble_api_key
```

The LangChain tools `nimble_search` and `search_reference` use Nimble's
official Python SDK. `nimble_search` supports general live web queries;
`search_reference` searches a small allowlist of health-information domains.
Search results are unverified context, not individualized clinical ranges.

Official SDK:
https://github.com/Nimbleway/nimble-python

## 3. Enable Bedrock model locally

Before model calls, check AWS account plan, region, model access and pricing.
Configure credentials using an IAM identity and AWS CLI. Do not create root
access keys.

```powershell
aws configure
aws sts get-caller-identity
```

Copy `.env.example` to `.env` and set:
```env
USE_BEDROCK=true
AWS_DEFAULT_REGION=us-east-1
BEDROCK_MODEL_ID=your-enabled-model-id
```

Select a model actually available to your account and region. Then:
```powershell
python local_test.py
```

## 4. Configure SES email

In the Amazon SES console, select the same region as your app:
1. Verify a sender email address under SES > Configuration > Verified identities.
2. While SES is in sandbox, verify the recipient email too, or use the SES mailbox simulator.
3. Set `.env`:
```env
SEND_EMAILS=true
SES_FROM_EMAIL=your-verified-sender@example.com
```
4. For appointment email, enter a verified recipient in the Streamlit form.
5. For scheduled reminder email:
```env
REMINDER_TO_EMAIL=your-verified-recipient@example.com
```

New SES accounts are sandboxed. You can send only to verified recipient
identities or the mailbox simulator until production access is approved.
Email sending is only executed after HITL approval for appointment confirmation.
The daily reminder uses the same SES sender configuration.

Keep SEND_EMAILS=false until you are ready to test. Never send real patient data.

## 5. Durable HITL with AgentCore Memory

The default local checkpointer is InMemorySaver. For deployed runtime, create
an AgentCore Memory resource and set its ID:
```env
AGENTCORE_MEMORY_ID=your-memory-id
```
The project uses `AgentCoreMemorySaver` from `langgraph-checkpoint-aws`.
Grant the Runtime execution role the required AgentCore Memory permissions.
This allows LangGraph checkpoints to survive runtime process changes.

## 6. Deploy to AgentCore Runtime

Install AWS CLI, Node.js, and AgentCore CLI following current AWS instructions.
Use a least-privilege IAM identity, not root credentials.

```powershell
npm install -g @aws/agentcore
agentcore --help
```

Use the current AWS direct-code deployment guide and CLI template. Create a
Python AgentCore project, place `main.py`, `agent.py`, `workflow.py`, `tools.py`,
and `dummy_data.py` in the generated agent source directory, and include
`requirements.txt` dependencies. Configure Runtime environment variables:
USE_BEDROCK, BEDROCK_MODEL_ID, AWS_DEFAULT_REGION, AGENTCORE_MEMORY_ID,
SEND_EMAILS, SES_FROM_EMAIL, REMINDER_TO_EMAIL, REMINDER_LABEL and
REMINDER_DIRECTIONS.

Deploy using the commands shown by the current CLI scaffold, then copy the
Runtime ARN to `.env` as AGENTCORE_RUNTIME_ARN.

The Runtime execution role needs:
- bedrock:InvokeModel for the selected model
- AgentCore Memory permissions if durable checkpointing is enabled
- ses:SendEmail if SES email is enabled

## 7. Chat-style Streamlit client

The UI is a simple chat-style interface. It displays the assistant's summary, extracted values and web-reference results in the conversation. If an explicit HIGH/LOW/REVIEW flag is found, the assistant displays fictional appointment slots with **Approve** and **Reject** controls. Approving resumes the paused LangGraph workflow; rejecting ends it without booking or sending an appointment email. The Streamlit app is only a client; the agent and workflow run in AgentCore Runtime.

After deployment, set AGENTCORE_RUNTIME_ARN and run:
```powershell
streamlit run app.py
```
The Streamlit UI invokes the deployed AgentCore Runtime. It does not run the
agent graph locally.

## 8. Daily 9 PM EventBridge Scheduler

Create an IAM role for EventBridge Scheduler:
- Trust policy: `scheduler-trust-policy.json`
- Permission policy: `scheduler-invoke-policy.template.json` with your Runtime ARN.

Set:
```env
AGENTCORE_RUNTIME_ARN=your-runtime-arn
SCHEDULER_ROLE_ARN=your-scheduler-role-arn
```
Then:
```powershell
python create_reminder_schedule.py
```
This creates a daily schedule at 21:00 Asia/Kolkata. The target invokes the
AgentCore Runtime `tablet_reminder` action. The runtime sends an email through
SES only if SEND_EMAILS=true and REMINDER_TO_EMAIL is configured.

Delete schedule:
```powershell
aws scheduler delete-schedule --name healthcare-agentcore-daily-tablet-reminder
```

## AWS cost and account safety

AgentCore Runtime, Bedrock inference, AgentCore Memory, SES, EventBridge,
CloudWatch and related services can have charges or account-plan restrictions.
Check current eligibility, region support and pricing before deploying. Set
AWS Budgets/alerts. Do not assume all services are covered by Free Tier.

## Official references

- AgentCore Python direct code deployment:
  https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-code-deploy-python.html
- AgentCore Memory with LangGraph:
  https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory-integrate-lang.html
- SES verified identities:
  https://docs.aws.amazon.com/ses/latest/dg/verify-addresses-and-domains.html
- SES sandbox:
  https://docs.aws.amazon.com/ses/latest/dg/getting-started-sending.html


## 9. Add private S3 report storage and DynamoDB records

The AgentCore Runtime, not the browser, writes the uploaded report to S3.
The Runtime execution role needs `s3:PutObject` for the `reports/*` prefix and
`dynamodb:PutItem` for the two tables. The original text file is stored at:

`reports/<cognito-user-sub>/<report-id>.txt`

The DynamoDB tables are:
- `healthcare-reports` (partition key: `report_id`)
- `healthcare-appointments` (partition key: `appointment_id`)

Set `REPORTS_BUCKET`, `REPORTS_TABLE`, and `APPOINTMENTS_TABLE` in the
AgentCore Runtime environment. Run `python create_dynamodb_tables.py` once
from an AWS CLI profile with DynamoDB table-creation permissions. Create a
private S3 bucket in the same region and enable Block Public Access. The
runtime policy template is `s3-dynamodb-runtime-policy.template.json`;
replace its placeholders before attaching it to the Runtime execution role.

The app stores the report only after the Runtime receives it. If S3 or
DynamoDB is not configured, the Runtime returns a storage-disabled status.
This project does not currently implement report download, deletion, retention
policies, or a medical-record compliance program.

## 10. Add Amazon Cognito sign-up and login

Create a Cognito User Pool in the same AWS region. Create an app client with:
- No client secret (this is a public Streamlit client).
- `USER_PASSWORD_AUTH` enabled.
- Email as a sign-up attribute.
- Email verification enabled.

Set `COGNITO_USER_POOL_ID` and `COGNITO_APP_CLIENT_ID` in the Streamlit
machine's `.env`. The UI supports sign-up, email confirmation, sign-in and
sign-out. It obtains the authenticated user's Cognito `sub` and passes it to
AgentCore as the owner ID for report and appointment records.

For a production internet-facing application, use Cognito Hosted UI / OAuth
authorization-code flow with PKCE, secure session handling, CSRF protection,
and a proper backend authorization layer. Do not treat a user ID supplied in
an arbitrary API payload as proof of identity. This simple learning sample
uses the Streamlit app to call Cognito `get_user` before invoking Runtime;
harden the Runtime authentication boundary before real deployment.

## 11. Deploy the updated code

After changing backend files, rebuild and redeploy the AgentCore Runtime.
The Streamlit app needs the Cognito settings and the new Runtime ARN. Do not
put AWS access keys, Nimble keys, or email credentials in source control.
Use an AWS profile locally and the AgentCore Runtime execution role in AWS.

## 12. Cost and safety notes

S3, DynamoDB and Cognito pricing/free allowances depend on the AWS account's
creation date, plan, region and usage. The DynamoDB helper uses on-demand
billing for simplicity; this can incur charges. Check the AWS pricing pages
and Billing console before creating resources. Add a budget alert. Use
synthetic data only: this sample is not designed or certified for real patient
records or regulated clinical use.

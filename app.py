"""Chat-style Streamlit client with Amazon Cognito sign-in."""
import os
import json
import uuid

import boto3
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Healthcare Assistant", page_icon="🏥", layout="centered")
st.title("🏥 Healthcare Report Assistant")
st.caption("Learning demo: Streamlit + Cognito + AgentCore Runtime + S3 + DynamoDB.")
st.warning(
    "Use synthetic reports only. This demo does not provide medical advice, "
    "diagnose conditions, or contact a real doctor."
)

region = os.getenv("AWS_DEFAULT_REGION", "us-east-2")
runtime_arn = os.getenv("AGENTCORE_RUNTIME_ARN")
cognito_client_id = os.getenv("COGNITO_APP_CLIENT_ID")
cognito_pool_id = os.getenv("COGNITO_USER_POOL_ID")

def invoke_agent(payload):
    if not runtime_arn:
        st.error("AgentCore Runtime is not deployed yet.")
        return {}

    client = boto3.client(
        "bedrock-agentcore",
        region_name=region
    )
if not cognito_client_id or not cognito_pool_id:
    st.error(
        "Cognito is required in this version. Set COGNITO_USER_POOL_ID and "
        "COGNITO_APP_CLIENT_ID in .env. Create a User Pool app client with "
        "no client secret and enable USER_PASSWORD_AUTH."
    )
    st.stop()

idp = boto3.client("cognito-idp", region_name=region)

if "cognito_access_token" not in st.session_state:
    st.session_state.cognito_access_token = None
if "cognito_user" not in st.session_state:
    st.session_state.cognito_user = None


def sign_out():
    token = st.session_state.cognito_access_token
    if token:
        try:
            idp.global_sign_out(AccessToken=token)
        except Exception:
            pass
    st.session_state.cognito_access_token = None
    st.session_state.cognito_user = None
    st.session_state.chat_messages = []
    st.session_state.analysis_result = None
    st.rerun()


def load_authenticated_user(access_token):
    result = idp.get_user(AccessToken=access_token)
    attrs = {a["Name"]: a["Value"] for a in result.get("UserAttributes", [])}
    return {
        "user_id": attrs.get("sub"),
        "email": attrs.get("email", ""),
        "username": result.get("Username", ""),
    }


if not st.session_state.cognito_access_token:
    st.subheader("Sign in or create an account")
    login_tab, signup_tab, confirm_tab = st.tabs(["Sign in", "Sign up", "Confirm email"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Email or username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            login_submit = st.form_submit_button("Sign in", type="primary")
        if login_submit:
            try:
                auth = idp.initiate_auth(
                    ClientId=cognito_client_id,
                    AuthFlow="USER_PASSWORD_AUTH",
                    AuthParameters={"USERNAME": username, "PASSWORD": password},
                )
                token = auth["AuthenticationResult"]["AccessToken"]
                st.session_state.cognito_access_token = token
                st.session_state.cognito_user = load_authenticated_user(token)
                st.rerun()
            except Exception as exc:
                st.error(f"Sign-in failed: {exc}")

    with signup_tab:
        with st.form("signup_form"):
            email = st.text_input("Email address", key="signup_email")
            new_password = st.text_input("Password", type="password", key="signup_password")
            signup_submit = st.form_submit_button("Create account")
        if signup_submit:
            try:
                idp.sign_up(
                    ClientId=cognito_client_id,
                    Username=email,
                    Password=new_password,
                    UserAttributes=[{"Name": "email", "Value": email}],
                )
                st.success("Account created. Check your email for the confirmation code.")
            except Exception as exc:
                st.error(f"Sign-up failed: {exc}")

    with confirm_tab:
        with st.form("confirm_form"):
            confirm_email = st.text_input("Email used during sign-up")
            confirmation_code = st.text_input("Email confirmation code")
            confirm_submit = st.form_submit_button("Confirm account")
        if confirm_submit:
            try:
                idp.confirm_sign_up(
                    ClientId=cognito_client_id,
                    Username=confirm_email,
                    ConfirmationCode=confirmation_code,
                )
                st.success("Email confirmed. You can now sign in.")
            except Exception as exc:
                st.error(f"Confirmation failed: {exc}")
    st.stop()

user = st.session_state.cognito_user
if not user or not user.get("user_id"):
    try:
        user = load_authenticated_user(st.session_state.cognito_access_token)
        st.session_state.cognito_user = user
    except Exception:
        st.error("Your login session expired. Please sign in again.")
        sign_out()

with st.sidebar:
    st.write(f"Signed in: **{user.get('email') or user.get('username')}**")
    if st.button("Sign out", use_container_width=True):
        sign_out()

if "runtime_session_id" not in st.session_state:
    st.session_state.runtime_session_id = str(uuid.uuid4())
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = [{
        "role": "assistant",
        "content": (
            "Hello! Upload a **synthetic .txt lab report**. I will extract values, "
            "search general reference information and summarize it. If a review flag "
            "is present, I will show fictional appointment slots and ask for approval."
        ),
    }]
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "booking_result" not in st.session_state:
    st.session_state.booking_result = None


def invoke_agent(payload):
    client = boto3.client("bedrock-agentcore", region_name=region)
    payload["user_id"] = user["user_id"]
    response = client.invoke_agent_runtime(
        agentRuntimeArn=runtime_arn,
        runtimeSessionId=st.session_state.runtime_session_id,
        payload=json.dumps(payload).encode("utf-8"),
        contentType="application/json",
        accept="application/json",
        qualifier="DEFAULT",
    )
    return json.loads(response["response"].read().decode("utf-8"))


def add_message(role, content):
    st.session_state.chat_messages.append({"role": role, "content": content})


for message in st.session_state.chat_messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

result = st.session_state.analysis_result
if result:
    with st.chat_message("assistant"):
        st.markdown("**Extracted report values**")
        st.json(result.get("values", {}))
        if result.get("storage", {}).get("stored"):
            st.success("Original report and metadata saved to S3 and DynamoDB.")
        else:
            st.info("S3/DynamoDB storage is not enabled yet. Check Runtime environment variables.")
        with st.expander("General web reference results"):
            st.json(result.get("references", {}))

        if result.get("needs_approval"):
            st.warning("Human approval required. Dr. Varke and these appointment slots are fictional.")
            slots = result.get("available_slots", [])
            selected_slot = st.selectbox(
                "Choose a fictional appointment slot",
                slots,
                key="selected_demo_slot",
            ) if slots else ""
            c1, c2 = st.columns(2)
            with c1:
                approve_clicked = st.button(
                    "Approve", type="primary", disabled=not bool(selected_slot),
                    use_container_width=True, key="approve_appointment",
                )
            with c2:
                reject_clicked = st.button(
                    "Reject", use_container_width=True, key="reject_appointment",
                )

            if approve_clicked or reject_clicked:
                approved = bool(approve_clicked)
                add_message(
                    "user",
                    f"I {'approve' if approved else 'reject'} the fictional appointment"
                    + (f" at **{selected_slot}**." if approved else "."),
                )
                with st.spinner("Sending your decision to AgentCore..."):
                    final_result = invoke_agent({
                        "action": "resume_appointment",
                        "approved": approved,
                        "slot": selected_slot if approved else "",
                        "thread_id": result["thread_id"],
                        "actor_id": user["user_id"],
                        "report_id": result.get("report_id", ""),
                    })
                booking_text = final_result.get("booking_result", "Workflow completed.")
                if final_result.get("appointment_storage", {}).get("stored"):
                    booking_text += "\n\nAppointment decision saved in DynamoDB."
                add_message("assistant", booking_text)
                st.session_state.booking_result = final_result
                st.session_state.analysis_result = None
                st.rerun()
        else:
            st.info("No explicit HIGH, LOW or REVIEW flag was found.")
            st.session_state.analysis_result = None

with st.expander("Upload a report", expanded=True):
    uploaded_file = st.file_uploader("Choose a synthetic text report", type=["txt"])
    patient_email = st.text_input(
        "Test recipient email (optional; only used if SES is enabled)",
        value=user.get("email", ""),
    )
    analyze_clicked = st.button(
        "Send report", type="primary", disabled=uploaded_file is None,
        use_container_width=True,
    )

if analyze_clicked and uploaded_file is not None:
    report_text = uploaded_file.getvalue().decode("utf-8", errors="replace")
    add_message("user", f"Please analyze this synthetic report: **{uploaded_file.name}**")
    with st.spinner("AgentCore is analyzing and storing the report..."):
        response = invoke_agent({
            "action": "analyze_report",
            "report": report_text,
            "patient_email": patient_email,
        })
    st.session_state.analysis_result = response
    assistant_text = response.get("summary", "Report analysis completed.")
    if response.get("needs_approval"):
        assistant_text += (
            "\n\nAn explicit review flag was found. Review the fictional appointment "
            "options below. Nothing is booked unless you approve."
        )
    add_message("assistant", assistant_text)
    st.rerun()

with st.sidebar:
    st.divider()
    if st.button("Start a new chat", use_container_width=True):
        st.session_state.runtime_session_id = str(uuid.uuid4())
        st.session_state.chat_messages = [{
            "role": "assistant",
            "content": "New session started. Upload a synthetic .txt report.",
        }]
        st.session_state.analysis_result = None
        st.session_state.booking_result = None
        st.rerun()
    st.caption("Backend runs in AgentCore Runtime. Reports are stored by the Runtime role.")
    st.caption("Real email remains disabled unless SES is configured and SEND_EMAILS=true.")

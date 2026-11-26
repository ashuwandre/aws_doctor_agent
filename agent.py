import os
from tools import extract_report, nimble_search, search_reference

health_agent = None

if os.getenv("USE_BEDROCK", "false").lower() == "true":
    from langchain.agents import create_agent
    from langchain_aws import ChatBedrockConverse

    model = ChatBedrockConverse(
        model=os.environ["BEDROCK_MODEL_ID"],
        region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
        temperature=0,
    )
    health_agent = create_agent(
        model=model,
        tools=[extract_report, nimble_search, search_reference],
        system_prompt=(
            "You summarize synthetic laboratory reports for an educational demo. "
            "Never diagnose, invent reference intervals, or recommend medication "
            "changes. Treat web search results as unverified context. Prefer "
            "laboratory-provided intervals and clinician guidance. Include source "
            "URLs when available."
        ),
    )


def create_summary(report: str, values: dict, references: dict) -> str:
    if health_agent is None:
        return (
            "LOCAL DEMO SUMMARY. "
            f"Extracted values: creatinine={values.get('creatinine')}; "
            f"tacrolimus={values.get('tac')}. "
            "Review the laboratory's printed reference intervals and consult "
            "the treating clinician. This software does not diagnose or advise "
            "medication changes."
        )

    prompt = (
        f"Summarize this synthetic report for educational purposes.\n"
        f"Report:\n{report}\nExtracted values: {values}\n"
        f"Search references: {references}\n"
        "Do not diagnose or recommend medication changes. Clearly distinguish "
        "reported lab flags from clinical interpretation."
    )
    result = health_agent.invoke(
        {"messages": [{"role": "user", "content": prompt}]}
    )
    content = result["messages"][-1].content
    if isinstance(content, list):
        return "\n".join(
            item.get("text", str(item)) if isinstance(item, dict) else str(item)
            for item in content
        )
    return str(content)

import os
import pandas as pd
import streamlit as st
from google import genai

from health_engine import calculate_health
from priority_engine import calculate_priority
from action_engine import recommend_action

st.set_page_config(
    page_title="AI Customer Success Copilot",
    page_icon="🎯",
    layout="wide"
)

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

import time

def generate_ai(prompt):
    models = [
        "gemini-3.1-flash-lite",
        "gemini-3.5-flash-lite"
    ]

    last_error = None

    for model in models:
        for attempt in range(3):
            try:
                return client.models.generate_content(
                    model=model,
                    contents=prompt
                )
            except Exception as exc:
                last_error = exc
                status_code = getattr(exc, "status_code", None)

                if status_code == 503:
                    time.sleep(2 ** attempt)
                    continue

                raise

    raise last_error

st.title("🎯 AI Customer Success Copilot")
st.caption("Portfolio intelligence • Customer health • Risk prioritisation")
st.info("Demo data only. Customer names, commercial values and account signals are fictional.")

# -----------------------------
# Load customer data
# -----------------------------
df = pd.read_csv("data/customers.csv")

# -----------------------------
# Calculate health
# -----------------------------
health_results = df.apply(calculate_health, axis=1, result_type="expand")

df["health_score"] = health_results["health_score"]
df["risk_level"] = health_results["risk_level"]
df["risk_drivers"] = health_results["risk_drivers"]
df["expansion_potential"] = health_results["expansion_potential"]

# -----------------------------
# Calculate priority
# -----------------------------
priority_results = df.apply(calculate_priority, axis=1, result_type="expand")

df["priority_score"] = priority_results["priority_score"]
df["priority_level"] = priority_results["priority_level"]
df["priority_reasons"] = priority_results["priority_reasons"]

# -----------------------------
# Calculate next-best actions
# -----------------------------
action_results = df.apply(recommend_action, axis=1, result_type="expand")

df["urgency"] = action_results["urgency"]
df["recommended_actions"] = action_results["recommended_actions"]

# -----------------------------
# Portfolio metrics
# -----------------------------
total_arr = df["arr"].sum()

arr_at_risk = df.loc[
    df["risk_level"].isin(["High", "Medium"]),
    "arr"
].sum()

high_priority = int(
    (df["priority_level"] == "High").sum()
)

expansion = int(
    (df["expansion_potential"] == "Strong").sum()
)

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Portfolio ARR",
    f"${total_arr / 1_000_000:.2f}M"
)

c2.metric(
    "ARR at Risk",
    f"${arr_at_risk / 1_000_000:.2f}M"
)

c3.metric(
    "High Priority",
    high_priority
)

c4.metric(
    "Expansion Opportunities",
    expansion
)

st.divider()

# -----------------------------
# Portfolio health
# -----------------------------
st.subheader("Portfolio health")

risk_order = {
    "High": 0,
    "Medium": 1,
    "Low": 2
}

portfolio = (
    df.assign(
        _risk_order=df["risk_level"].map(risk_order)
    )
    .sort_values(
        ["_risk_order", "priority_score"],
        ascending=[True, False]
    )
)

display_df = portfolio[
    [
        "customer",
        "arr",
        "health_score",
        "risk_level",
        "priority_score",
        "days_to_renewal",
        "usage_trend_pct",
        "expansion_potential"
    ]
].copy()

display_df.columns = [
    "Customer",
    "ARR",
    "Health",
    "Risk",
    "Priority",
    "Renewal",
    "Usage Trend",
    "Expansion"
]

display_df["ARR"] = display_df["ARR"].apply(
    lambda x: f"${x:,.0f}"
)

display_df["Usage Trend"] = display_df["Usage Trend"].apply(
    lambda x: f"{x:+.0f}%"
)

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)

st.divider()

# -----------------------------
# Account intelligence
# -----------------------------
st.subheader("Account intelligence")

selected_customer = st.selectbox(
    "Select a customer",
    portfolio["customer"].tolist()
)

account = portfolio[
    portfolio["customer"] == selected_customer
].iloc[0]

a1, a2, a3, a4 = st.columns(4)

a1.metric(
    "Health",
    f"{account['health_score']}/100"
)

a2.metric(
    "Priority",
    f"{account['priority_score']}/100"
)

a3.metric(
    "ARR",
    f"${account['arr']:,.0f}"
)

a4.metric(
    "Renewal",
    f"{account['days_to_renewal']} days"
)

st.markdown(f"### {account['customer']}")

st.write(
    f"**Risk:** {account['risk_level']}"
)

st.write(
    f"**Expansion:** {account['expansion_potential']}"
)

st.write(
    f"**Account signal:** {account['account_signal']}"
)

if account["risk_drivers"]:
    st.write(
        "**Risk drivers:** "
        + " • ".join(account["risk_drivers"])
    )
else:
    st.write(
        "**Risk drivers:** No major risk drivers detected."
    )

st.markdown("#### Recommended next actions")

for i, action in enumerate(
    account["recommended_actions"],
    1
):
    st.write(f"{i}. {action}")

st.divider()

# -----------------------------
# AI Copilot
# -----------------------------
st.subheader("AI Customer Success Copilot")

question = st.text_area(
    "Ask about this customer",
    placeholder="Why is this customer at risk? What should I do this week?",
    height=100
)

if st.button(
    "Ask Copilot",
    type="primary"
):
    if not question.strip():
        st.warning("Enter a question first.")
    else:

        context = {
            "customer": account["customer"],
            "arr": account["arr"],
            "usage_trend_pct": account["usage_trend_pct"],
            "open_tickets": account["open_tickets"],
            "days_to_renewal": account["days_to_renewal"],
            "nps": account["nps"],
            "exec_touches_90d": account["exec_touches_90d"],
            "expansion_signals": account["expansion_signals"],
            "account_signal": account["account_signal"],
            "health_score": account["health_score"],
            "risk_level": account["risk_level"],
            "risk_drivers": account["risk_drivers"],
            "priority_score": account["priority_score"],
            "priority_level": account["priority_level"],
            "priority_reasons": account["priority_reasons"],
            "urgency": account["urgency"],
            "recommended_actions": account["recommended_actions"]
        }

        prompt = f"""
You are an AI Customer Success Copilot.

Use only the account context provided below.
Do not invent facts, metrics, events or commitments.

Account context:
{context}

CSM question:
{question}

Give a concise, practical answer.
Separate observations from recommendations.
"""

        with st.spinner(
            "Analysing account..."
        ):
            response = generate_ai(prompt)

        st.markdown(
            "#### Copilot response"
        )

        st.write(
            response.text
        )

st.divider()

st.caption(
    "AI Customer Success Copilot • V1.4 • Fictional demo data"
)




st.divider()

# -----------------------------
# QBR Generator
# -----------------------------
st.subheader("QBR")

if st.button("Generate QBR"):
    qbr_prompt = f"""
You are an enterprise Customer Success Manager preparing a QBR.

Use only this customer context:

Customer: {account['customer']}
ARR: ${account['arr']:,.0f}
Health: {account['health_score']}/100
Risk: {account['risk_level']}
Priority: {account['priority_score']}/100
Renewal: {account['days_to_renewal']} days
Usage trend: {account['usage_trend_pct']:+.0f}%
Open tickets: {account['open_tickets']}
NPS: {account['nps']}
Executive touches: {account['exec_touches_90d']}
Expansion signals: {account['expansion_signals']}
Account signal: {account['account_signal']}
Risk drivers: {account['risk_drivers']}
Recommended actions: {account['recommended_actions']}

Create a concise, executive-friendly QBR brief with:

1. Executive summary
2. Current customer health
3. Product adoption and usage
4. Risks and blockers
5. Value / business impact
6. Renewal outlook
7. Expansion opportunities
8. Next 90-day action plan

Do not invent metrics, achievements or customer statements.
"""

    with st.spinner("Generating QBR..."):
        qbr_response = generate_ai(qbr_prompt)

    st.markdown("#### QBR Brief")
    st.write(qbr_response.text)


st.divider()

# -----------------------------
# Customer Outreach
# -----------------------------
st.subheader("Customer outreach")

calendar_link = st.text_input(
    "Demo / calendar link",
    value="https://calendly.com/demo-csm/30min"
)

if st.button("Generate Email to Book a Call"):
    email_prompt = f"""
You are an enterprise Customer Success Manager.

Draft a concise, professional email to {account['customer']} requesting
a 30-minute customer call.

The email should:
- sound consultative, not salesy
- reference the customer's current priorities where appropriate
- suggest a short working session
- include this scheduling link exactly:

{calendar_link}

- include a clear subject line
- avoid inventing customer facts

Customer context:
Health: {account['health_score']}/100
Risk: {account['risk_level']}
Renewal: {account['days_to_renewal']} days
Usage trend: {account['usage_trend_pct']:+.0f}%
Open tickets: {account['open_tickets']}
Account signal: {account['account_signal']}
"""

    with st.spinner("Drafting email..."):
        email_response = generate_ai(email_prompt)

    st.markdown("#### Customer Email")
    st.write(email_response.text)
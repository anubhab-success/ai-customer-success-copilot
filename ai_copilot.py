import os
import pandas as pd
from google import genai

from health_engine import calculate_health
from priority_engine import calculate_priority
from action_engine import recommend_action

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def build_account_context(row):
    health = calculate_health(row)
    priority = calculate_priority(row)
    action = recommend_action(row)

    return {
        "customer": row["customer"],
        "arr": row["arr"],
        "usage_trend_pct": row["usage_trend_pct"],
        "open_tickets": row["open_tickets"],
        "days_to_renewal": row["days_to_renewal"],
        "nps": row["nps"],
        "exec_touches_90d": row["exec_touches_90d"],
        "expansion_signals": row["expansion_signals"],
        "account_signal": row["account_signal"],
        "health_score": health["health_score"],
        "risk_level": health["risk_level"],
        "risk_drivers": health["risk_drivers"],
        "priority_score": priority["priority_score"],
        "priority_level": priority["priority_level"],
        "priority_reasons": priority["priority_reasons"],
        "urgency": action["urgency"],
        "recommended_actions": action["recommended_actions"],
    }

df = pd.read_csv("data/customers.csv")

account_name = input("Enter customer name: ").strip()

matches = df[df["customer"].str.lower() == account_name.lower()]

if matches.empty:
    print(f"Customer not found: {account_name}")
    raise SystemExit(1)

row = matches.iloc[0]
context = build_account_context(row)

question = input("\nWhat would you like the Copilot to answer? ").strip()

prompt = f"""
You are an AI Customer Success Copilot for an enterprise CSM.

Use only the customer context provided below.
Do not invent facts, metrics, events, or commitments.

Customer context:
{context}

CSM question:
{question}

Give a concise, commercially useful answer.

Structure the response as:
1. Assessment
2. Why
3. Recommended next action
"""

response = client.models.generate_content(
    model="gemini-3.1-flash-lite",
    contents=prompt
)

print("\nAI CUSTOMER SUCCESS COPILOT\n")
print(response.text)

import pandas as pd
from health_engine import calculate_health
from priority_engine import calculate_priority

def recommend_action(row):
    health = calculate_health(row)
    priority = calculate_priority(row)

    actions = []

    if row["usage_trend_pct"] <= -10:
        actions.append("Review declining product usage and identify the adoption blocker.")

    if row["open_tickets"] >= 2:
        actions.append("Escalate unresolved support issues and confirm ownership.")

    if row["days_to_renewal"] <= 60:
        actions.append("Start or accelerate the renewal plan and schedule a value review.")

    if row["exec_touches_90d"] < 8:
        actions.append("Re-engage the executive sponsor or senior stakeholder.")

    if row["expansion_signals"] >= 3 and health["health_score"] >= 65:
        actions.append("Initiate an expansion discovery conversation.")

    if not actions:
        actions.append("Maintain proactive engagement and monitor adoption.")

    if priority["priority_level"] == "High":
        urgency = "Immediate"
    elif priority["priority_level"] == "Medium":
        urgency = "This week"
    else:
        urgency = "Monitor"

    return {
        "priority_level": priority["priority_level"],
        "urgency": urgency,
        "recommended_actions": actions,
    }

df = pd.read_csv("data/customers.csv")

results = df.apply(recommend_action, axis=1, result_type="expand")

output = pd.concat(
    [df[["customer", "arr"]], results],
    axis=1
)

print("\nNEXT-BEST-ACTION ENGINE\n")
print(output.to_string(index=False))

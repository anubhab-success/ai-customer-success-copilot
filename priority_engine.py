import pandas as pd
from health_engine import calculate_health


def clamp(value, low=0, high=100):
    return max(low, min(high, value))


def renewal_priority(days):
    """
    Converts renewal proximity into a 0-100 priority signal.
    Closer renewal = higher urgency.
    """
    if days <= 30:
        return 100
    if days <= 60:
        return 90
    if days <= 90:
        return 75
    if days <= 120:
        return 60
    if days <= 180:
        return 40
    return 20


def arr_priority(arr):
    """
    Larger ARR means greater commercial exposure.
    Uses $500K as the reference point for the demo.
    """
    return clamp((arr / 500000) * 100)


def usage_risk(trend_pct):
    """
    More severe usage decline = higher priority.
    """
    if trend_pct >= 0:
        return 0
    return clamp(abs(trend_pct) * 3.33)


def support_risk(open_tickets):
    """
    More unresolved tickets = higher intervention priority.
    """
    return clamp(open_tickets * 20)


def engagement_risk(exec_touches):
    """
    Lower executive engagement = higher priority.
    """
    return clamp(100 - (exec_touches / 12 * 100))


def calculate_priority(row):
    health = calculate_health(row)

    health_risk = 100 - health["health_score"]
    renewal = renewal_priority(int(row["days_to_renewal"]))
    arr = arr_priority(float(row["arr"]))
    usage = usage_risk(float(row["usage_trend_pct"]))
    support = support_risk(int(row["open_tickets"]))
    engagement = engagement_risk(int(row["exec_touches_90d"]))

    priority_score = (
        health_risk * 0.30
        + renewal * 0.25
        + arr * 0.15
        + usage * 0.15
        + support * 0.10
        + engagement * 0.05
    )

    priority_score = round(clamp(priority_score))

    if priority_score >= 70:
        priority_level = "High"
    elif priority_score >= 45:
        priority_level = "Medium"
    else:
        priority_level = "Low"

    reasons = []

    if renewal >= 75:
        reasons.append("renewal approaching")
    if usage >= 50:
        reasons.append("significant usage decline")
    if support >= 40:
        reasons.append("elevated support volume")
    if engagement >= 40:
        reasons.append("limited executive engagement")
    if arr >= 70:
        reasons.append("high commercial exposure")

    return {
        "priority_score": priority_score,
        "priority_level": priority_level,
        "priority_reasons": reasons,
        "health_score": health["health_score"],
        "risk_level": health["risk_level"],
    }


# Load portfolio
df = pd.read_csv("data/customers.csv")

# Calculate priority for every account
results = df.apply(calculate_priority, axis=1, result_type="expand")

output = pd.concat(
    [df[["customer", "arr", "days_to_renewal"]], results],
    axis=1
)

# Rank highest-priority accounts first
output = output.sort_values(
    "priority_score",
    ascending=False
)

print("\nCUSTOMER SUCCESS PRIORITY ENGINE\n")
print(output.to_string(index=False))

import pandas as pd

WEIGHTS = {
    "adoption": 0.25,
    "usage_trend": 0.20,
    "support": 0.15,
    "sentiment": 0.15,
    "executive_engagement": 0.10,
    "renewal_proximity": 0.10,
    "expansion_relationship": 0.05,
}

def clamp(value, low=0, high=100):
    return max(low, min(high, value))

def score_usage_trend(trend_pct):
    return clamp((trend_pct + 30) / 50 * 100)

def score_support(open_tickets):
    return clamp(100 - open_tickets * 20)

def score_sentiment(nps):
    return clamp(nps * 10)

def score_executive_engagement(touches):
    return clamp(touches / 12 * 100)

def score_renewal_proximity(days):
    if days >= 180:
        return 100
    if days <= 30:
        return 10
    return 10 + ((days - 30) / 150) * 90

def score_expansion_relationship(signals):
    return clamp(signals / 5 * 100)

def calculate_health(row):
    components = {
        "adoption": float(row["usage_score"]),
        "usage_trend": score_usage_trend(float(row["usage_trend_pct"])),
        "support": score_support(int(row["open_tickets"])),
        "sentiment": score_sentiment(float(row["nps"])),
        "executive_engagement": score_executive_engagement(
            int(row["exec_touches_90d"])
        ),
        "renewal_proximity": score_renewal_proximity(
            int(row["days_to_renewal"])
        ),
        "expansion_relationship": score_expansion_relationship(
            int(row["expansion_signals"])
        ),
    }

    health_score = round(
        sum(components[key] * WEIGHTS[key] for key in WEIGHTS)
    )

    if health_score < 40:
        risk_level = "High"
    elif health_score < 65:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    drivers = []

    if float(row["usage_trend_pct"]) <= -10:
        drivers.append("declining usage")

    if int(row["open_tickets"]) >= 2:
        drivers.append("elevated support volume")

    if int(row["days_to_renewal"]) <= 60:
        drivers.append("near-term renewal")

    if int(row["exec_touches_90d"]) < 8:
        drivers.append("limited executive engagement")

    if float(row["nps"]) < 7:
        drivers.append("weak customer sentiment")

    signals = int(row["expansion_signals"])

    if signals >= 3:
        expansion_potential = "Strong"
    elif signals >= 1:
        expansion_potential = "Moderate"
    else:
        expansion_potential = "Low"

    return {
        "health_score": health_score,
        "risk_level": risk_level,
        "risk_drivers": drivers,
        "expansion_potential": expansion_potential,
    }


df = pd.read_csv("data/customers.csv")

results = df.apply(calculate_health, axis=1, result_type="expand")

output = pd.concat(
    [df[["customer", "arr"]], results],
    axis=1
)

print("\nCUSTOMER SUCCESS HEALTH ENGINE\n")
print(output.to_string(index=False))

"""Startup Cohort Retention Analyzer - stdlib only."""
from dataclasses import dataclass

@dataclass
class Cohort:
    name: str            # e.g. 2026-01
    size: int
    active: list         # active users in month 0,1,2,...

    def retention(self):
        return [round(a / self.size * 100, 1) if self.size else 0 for a in self.active]

    def churn_month(self, month):
        if month <= 0 or month >= len(self.active) or not self.active[month - 1]:
            return 0.0
        return round((1 - self.active[month] / self.active[month - 1]) * 100, 1)

def retention_table(cohorts):
    rows = []
    for c in cohorts:
        rows.append((c.name, c.size, c.retention()))
    return rows

def average_curve(cohorts):
    max_len = max(len(c.active) for c in cohorts)
    curve = []
    for m in range(max_len):
        vals = [c.retention()[m] for c in cohorts if len(c.active) > m]
        curve.append(round(sum(vals) / len(vals), 1) if vals else 0)
    return curve

def estimate_ltv(arpu_monthly, curve, gross_margin_pct=80):
    """Sum expected retained months x ARPU x margin."""
    expected_months = sum(v / 100.0 for v in curve)
    # Tail: assume last retention holds flat for 12 more months, discounted by churn.
    if len(curve) >= 2 and curve[-2] > 0:
        monthly_keep = curve[-1] / curve[-2]
        tail, level = 0.0, curve[-1] / 100.0
        for _ in range(12):
            level *= monthly_keep
            tail += level
        expected_months += tail
    return round(expected_months * arpu_monthly * gross_margin_pct / 100.0, 2), round(expected_months, 2)

def improving(cohorts, month=1):
    vals = [c.retention()[month] for c in cohorts if len(c.active) > month]
    return len(vals) >= 2 and vals[-1] > vals[0], vals

def demo():
    cohorts = [Cohort("2026-07", 1000, [1000, 420, 310, 260, 235, 220]),
               Cohort("2026-08", 1300, [1300, 585, 442, 377, 345]),
               Cohort("2026-09", 1600, [1600, 768, 608, 528]),
               Cohort("2026-10", 2100, [2100, 1071, 882]),
               Cohort("2026-11", 2600, [2600, 1404])]
    print("Cohort retention % (month 0,1,2,...):")
    for name, size, ret in retention_table(cohorts):
        print(f"  {name} n={size:5d}  " + "  ".join(f"{v:5.1f}" for v in ret))
    curve = average_curve(cohorts)
    print("\nAverage curve:", curve)
    print("Month-1 churn by cohort:", [c.churn_month(1) for c in cohorts], "%")
    ok, vals = improving(cohorts, 1)
    print(f"Month-1 retention {vals}: improving = {ok}")
    ltv, months = estimate_ltv(arpu_monthly=299, curve=curve)
    print(f"Expected lifetime {months} months, LTV at Rs299 ARPU: Rs{ltv:,.0f}")
    print(f"Healthy CAC ceiling (LTV/3): Rs{ltv/3:,.0f}")


# --- Extra utilities (usable when importing this module) ---

def format_inr(amount):
    """Format a number in Indian style, e.g. 1234567 -> Rs12,34,567."""
    sign = "-" if amount < 0 else ""
    whole = str(int(abs(round(amount))))
    if len(whole) <= 3:
        grouped = whole
    else:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        grouped = ",".join(parts + [tail])
    return f"{sign}Rs{grouped}"

def pct(part, whole, decimals=1):
    """Safe percentage helper that never divides by zero."""
    if not whole:
        return 0.0
    return round(part / whole * 100, decimals)

def clamp(value, low, high):
    """Keep a value inside an inclusive range."""
    return max(low, min(high, value))

def bar(value, maximum, width=24):
    """Small ASCII bar for terminal reports."""
    if maximum <= 0:
        return ""
    filled = int(clamp(value / maximum, 0, 1) * width)
    return "#" * filled + "-" * (width - filled)

def validate_positive(**values):
    """Raise ValueError listing any non-positive numeric inputs."""
    bad = [name for name, v in values.items() if isinstance(v, (int, float)) and v < 0]
    if bad:
        raise ValueError("Negative values not allowed: " + ", ".join(bad))
    return True

if __name__ == "__main__":
    demo()

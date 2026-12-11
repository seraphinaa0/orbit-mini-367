"""Pure niche scoring. Each input criterion is a number from 0 to 100."""
import math

WEIGHTS = {"demand_evidence": 25, "willingness_to_pay": 20, "competition_gap": 15,
           "production_feasibility": 15, "customer_accessibility": 15, "delivery_simplicity": 10}

def band(score):
    if not isinstance(score, (int, float)) or isinstance(score, bool) or not math.isfinite(score) or not 0 <= score <= 100:
        raise ValueError("Score must be between 0 and 100")
    if score < 50:
        return "reject"
    if score < 70:
        return "keep_researching"
    if score < 80:
        return "build_demo"
    return "eligible_for_sales_test"

def score(criteria):
    if set(criteria) != set(WEIGHTS):
        raise ValueError("Provide all six scoring criteria and no extra criteria")
    for value in criteria.values():
        band(value)
    value = sum(criteria[key] * weight / 100 for key, weight in WEIGHTS.items())
    return {"score": value, "band": band(value)}

def winning_niche_gate(*, demand_evidences, fitting_customers, interest_signals, demo_or_quote_agreements):
    """Counts must represent independently verified evidence/customers/signals."""
    counts = (demand_evidences, fitting_customers, interest_signals, demo_or_quote_agreements)
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in counts):
        raise ValueError("Evidence counts must be nonnegative integers")
    return all(actual >= minimum for actual, minimum in zip(counts, (10,5,2,1)))

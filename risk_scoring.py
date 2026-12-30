from math import isfinite

def calculate_risk_score(amount, login_ip, transfer_ip, unusual_activity):
    if not isfinite(amount) or amount <= 0:
        raise ValueError("Amount must be a positive, finite number.")

    points = 0
    reasons = []

    # Check transaction amount
    if amount >= 8000:
        points += 2
        reasons.append("Transaction amount is RM8,000 or above")

    elif amount >= 5000:
        points += 1
        reasons.append("Transaction amount is RM5,000 or above")

    # Check IP mismatch
    if login_ip != transfer_ip:
        points += 2
        reasons.append("Login and transfer IP addresses differ")

    # Check transaction behaviour
    if unusual_activity:
        points += 1
        reasons.append("Unusual transaction activity detected")

    # Convert points to a score
    risk_score = min(points * 20, 100)

    return risk_score, reasons

def classify_risk(risk_score):
    if risk_score >= 80:
        return "High Risk"

    elif risk_score >= 40:
        return "Flagged"

    else:
        return "Approved"
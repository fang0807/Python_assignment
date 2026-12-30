from risk_scoring import calculate_risk_score, classify_risk


amount = 100
login_ip = "192.168.1.20"
transfer_ip = "192.168.1.20"
unusual_activity = True

score, reasons = calculate_risk_score(
    amount,
    login_ip,
    transfer_ip,
    unusual_activity
)

result = classify_risk(score)

print("Risk score:", score)
print("Screening result:", result)
print("Risk reasons:")

for reason in reasons:
    print("-", reason)
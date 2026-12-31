
# admin.py
# Applying: for loops, Nested loops, Lists & Dictionaries Filtering, Functions

from transaction import ACCOUNTS_DB, TRANSACTIONS_DB


def calculate_dashboard_indicators():
    """Calculates 5 main indicators as described in Section 7.4."""
    approved_count = 0
    rejected_count = 0
    flagged_count = 0
    pending_reviews = 0
    fraud_accounts = set()  # Using Set (Chapter 6) to store unique accounts

    # For loop to check each transaction (Chapter 5)
    for txn in TRANSACTIONS_DB:
        if txn.status in ["Approved", "Completed"]:
            approved_count += 1
        elif txn.status == "Rejected":
            rejected_count += 1
            if txn.review_result == "Fraud":
                fraud_accounts.add(txn.sender_id)
        elif txn.status == "Flagged":
            flagged_count += 1
            if txn.review_result == "Pending Review":
                pending_reviews += 1

    return {
        "Approved Transactions": approved_count,
        "Rejected Transactions": rejected_count,
        "Flagged Transactions": flagged_count,
        "Pending Reviews": pending_reviews,
        "Confirmed Fraud Accounts": len(fraud_accounts)
    }


def display_admin_summary():
    """Displays the dashboard indicator summary in the console."""
    indicators = calculate_dashboard_indicators()
    print("\n==========================================")
    print("          ADMIN DASHBOARD SUMMARY         ")
    print("==========================================")
    for key, value in indicators.items():
        print(f"- {key:<26}: {value}")
    print("==========================================\n")


def review_flagged_transactions():
    """Allows administrators to review flagged cases (Section 4.5 Pseudocode 2)."""
    flagged_list = [
        txn for txn in TRANSACTIONS_DB
        if txn.status == "Flagged" and txn.review_result == "Pending Review"
    ]

    if not flagged_list:
        print("\n[INFO] No 'Flagged' transactions are waiting for review.")
        return

    print(f"\nThere are {len(flagged_list)} transactions waiting for review:")

    for txn in flagged_list:
        txn.display_transaction()
        print(f"Login IP: {txn.login_ip} | Transfer IP: {txn.transfer_ip}")

        decision = input("Administrator Decision (Fraud / Clear / Skip): ").strip().lower()

        if decision == "fraud":
            txn.status = "Rejected"
            txn.review_result = "Fraud"
            txn.decision_reasons.append("Confirmed as Fraud by Administrator")
            # Keep the sender on the watchlist
            ACCOUNTS_DB[txn.sender_id]["watchlisted"] = True
            print(f"[UPDATED] Transaction {txn.transaction_id} rejected as FRAUD.")

        elif decision == "clear":
            txn.status = "Approved"
            txn.review_result = "Clear"
            txn.decision_reasons.append("Confirmed as Safe (Clear) by Administrator")
            # Remove the sender from the watchlist
            ACCOUNTS_DB[txn.sender_id]["watchlisted"] = False
            print(f"[UPDATED] Transaction {txn.transaction_id} confirmed as CLEAR.")

        else:
            print(f"[SKIPPED] Transaction {txn.transaction_id} remains in the pending review list.")

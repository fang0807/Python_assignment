
# transaction.py
# Applying: Classes & Objects (OOP), Attributes, Methods, if-elif-else, Dictionaries

# E-wallet Account Data (Dummy Data)
ACCOUNTS_DB = {
    "A1001": {
        "owner": "amir",
        "name": "Muhamd Amir",
        "balance": 5000.00,
        "transaction_limit": 6000.00,
        "status": "Active",
        "watchlisted": False
    },
    "A1002": {
        "owner": "adila",
        "name": "Nur Adila Auni",
        "balance": 2000.00,
        "transaction_limit": 6000.00,
        "status": "Active",
        "watchlisted": False
    },
    "A9999": {
        "owner": "scammer01",
        "name": "Suspicious Account",
        "balance": 100.00,
        "transaction_limit": 5000.00,
        "status": "Active",
        "watchlisted": True
    }
}

TRANSACTIONS_DB = []  # List to store transaction objects/records


class Transaction:
    """Class representing each transaction as described in Section 5.6."""

    def __init__(self, transaction_id, sender_id, recipient_id, amount, login_ip, transfer_ip):
        self.transaction_id = transaction_id
        self.sender_id = sender_id
        self.recipient_id = recipient_id
        self.amount = float(amount)
        self.login_ip = login_ip
        self.transfer_ip = transfer_ip
        self.risk_score = 0
        self.status = "Pending"
        self.review_result = "None"
        self.decision_reasons = []

    def display_transaction(self):
        """Displays transaction details."""
        print(f"\n--- Transaction Details [{self.transaction_id}] ---")
        print(f"Sender   : {self.sender_id} -> Recipient: {self.recipient_id}")
        print(f"Amount   : RM {self.amount:.2f}")
        print(f"Status   : {self.status} | Risk Score: {self.risk_score}")
        if self.decision_reasons:
            print(f"Reasons  : {', '.join(self.decision_reasons)}")

    def validate_mandatory(self):
        """Mandatory checks: account existence, balance, transaction limit, and watchlist."""
        if self.sender_id not in ACCOUNTS_DB or self.recipient_id not in ACCOUNTS_DB:
            self.decision_reasons.append("Sender or recipient account does not exist")
            return False

        sender = ACCOUNTS_DB[self.sender_id]
        recipient = ACCOUNTS_DB[self.recipient_id]

        if sender["status"] != "Active" or recipient["status"] != "Active":
            self.decision_reasons.append("Account is inactive")
            return False

        if sender["watchlisted"] or recipient["watchlisted"]:
            self.decision_reasons.append("Account is on the Watchlist")
            return False

        if self.amount <= 0:
            self.decision_reasons.append("Invalid transaction amount (<= RM0)")
            return False

        if self.amount > sender["balance"]:
            self.decision_reasons.append("Insufficient sender account balance")
            return False

        if self.amount > sender["transaction_limit"]:
            self.decision_reasons.append("Exceeds daily transaction limit")
            return False

        return True

    def calculate_risk_score(self):
        """Calculates the risk score based on rules (IP mismatch and amount thresholds)."""
        score = 0

        # Rule 1: Transaction IP is different from login IP
        if self.transfer_ip != self.login_ip:
            score += 45
            self.decision_reasons.append("Transaction IP differs from login IP")

        # Rule 2: Amount threshold check (RM8,000 or RM5,000) - Test Case 7.3
        if self.amount >= 8000:
            score += 50
            self.decision_reasons.append("High transaction amount (>= RM8,000)")
        elif self.amount >= 5000:
            score += 25
            self.decision_reasons.append("Transaction amount exceeds RM5,000")

        self.risk_score = score
        return score

    def update_status(self):
        """Determines the screening decision based on the risk score."""
        if self.risk_score >= 80:
            self.status = "Rejected"
            self.decision_reasons.append("Classified as High Risk (>= 80)")
        elif self.risk_score >= 40:
            self.status = "Flagged"
            self.review_result = "Pending Review"
            ACCOUNTS_DB[self.sender_id]["watchlisted"] = True
        else:
            self.status = "Approved"


def process_transaction_flow(sender_id, recipient_id, amount, login_ip, transfer_ip, user_pin):
    """Complete transaction processing flow for the user."""
    txn_id = f"TXN-{len(TRANSACTIONS_DB) + 1001}"
    txn = Transaction(txn_id, sender_id, recipient_id, amount, login_ip, transfer_ip)

    # Step 1: Mandatory Validation
    if not txn.validate_mandatory():
        txn.status = "Rejected"
        TRANSACTIONS_DB.append(txn)
        txn.display_transaction()
        return txn

    # Step 2: Risk Assessment
    txn.calculate_risk_score()
    txn.update_status()

    if txn.status == "Rejected":
        TRANSACTIONS_DB.append(txn)
        txn.display_transaction()
        return txn

    if txn.status == "Flagged":
        print("[ON HOLD] Suspicious transaction detected and held for administrator review.")
        TRANSACTIONS_DB.append(txn)
        txn.display_transaction()
        return txn

    # Step 3: If Approved, confirm recipient details and request PIN again
    recipient_name = ACCOUNTS_DB[recipient_id]["name"]
    print(f"\nRecipient: {recipient_name} ({recipient_id}) | Amount: RM {txn.amount:.2f}")
    confirm = input("Confirm recipient details? (yes/no): ").strip().lower()

    if confirm != "yes":
        txn.status = "Cancelled"
        txn.decision_reasons.append("Cancelled by user")
        TRANSACTIONS_DB.append(txn)
        txn.display_transaction()
        return txn

    pin_verify = input("Re-enter your PIN to complete the transfer: ").strip()
    if pin_verify == user_pin:
        ACCOUNTS_DB[sender_id]["balance"] -= txn.amount
        ACCOUNTS_DB[recipient_id]["balance"] += txn.amount
        txn.status = "Completed"
        print("[SUCCESS] Money transfer completed!")
    else:
        txn.status = "Authentication Failed"
        txn.decision_reasons.append("PIN verification failed during transfer")
        print("[FAILED] Incorrect PIN. Account balances remain unchanged.")

    TRANSACTIONS_DB.append(txn)
    txn.display_transaction()
    return txn

# transaction.py
# Mengaplikasikan: Classes & Objects (OOP), Attributes, Methods, if-elif-else, Dictionaries

# Andaian data akaun e-wallet (Dummy Data)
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
        "name": "Akaun Mencurigakan",
        "balance": 100.00,
        "transaction_limit": 5000.00,
        "status": "Active",
        "watchlisted": True
    }
}

TRANSACTIONS_DB = []  # List menyimpan objek/rekod transaksi


class Transaction:
    """Class mewakili setiap transaksi seperti dalam Bahagian 5.6."""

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
        """Memaparkan butiran transaksi."""
        print(f"\n--- Butiran Transaksi [{self.transaction_id}] ---")
        print(f"Pengirim : {self.sender_id} -> Penerima: {self.recipient_id}")
        print(f"Jumlah   : RM {self.amount:.2f}")
        print(f"Status   : {self.status} | Skor Risiko: {self.risk_score}")
        if self.decision_reasons:
            print(f"Sebab    : {', '.join(self.decision_reasons)}")

    def validate_mandatory(self):
        """Semakan mandatori: kewujudan akaun, baki, had transaksi & watchlist."""
        if self.sender_id not in ACCOUNTS_DB or self.recipient_id not in ACCOUNTS_DB:
            self.decision_reasons.append("Akaun pengirim atau penerima tidak wujud")
            return False

        sender = ACCOUNTS_DB[self.sender_id]
        recipient = ACCOUNTS_DB[self.recipient_id]

        if sender["status"] != "Active" or recipient["status"] != "Active":
            self.decision_reasons.append("Akaun tidak aktif")
            return False

        if sender["watchlisted"] or recipient["watchlisted"]:
            self.decision_reasons.append("Akaun tersenarai dalam Watchlist")
            return False

        if self.amount <= 0:
            self.decision_reasons.append("Jumlah transaksi tidak sah (<= RM0)")
            return False

        if self.amount > sender["balance"]:
            self.decision_reasons.append("Baki akaun pengirim tidak mencukupi")
            return False

        if self.amount > sender["transaction_limit"]:
            self.decision_reasons.append("Melebihi had transaksi harian")
            return False

        return True

    def calculate_risk_score(self):
        """Mengira skor risiko berdasarkan peraturan (IP mismatch & threshold amaun)."""
        score = 0

        # Peraturan 1: IP transaksi berbeza dengan IP log masuk
        if self.transfer_ip != self.login_ip:
            score += 45
            self.decision_reasons.append("IP transaksi berbeza daripada IP log masuk")

        # Peraturan 2: Semakan had jumlah (RM8,000 atau RM5,000) - Test Case 7.3
        if self.amount >= 8000:
            score += 50
            self.decision_reasons.append("Jumlah transaksi tinggi (>= RM8,000)")
        elif self.amount >= 5000:
            score += 25
            self.decision_reasons.append("Jumlah transaksi melebihi RM5,000")

        self.risk_score = score
        return score

    def update_status(self):
        """Menentukan keputusan saringan berdasarkan skor risiko."""
        if self.risk_score >= 80:
            self.status = "Rejected"
            self.decision_reasons.append("Diklasifikasikan sebagai High Risk (>= 80)")
        elif self.risk_score >= 40:
            self.status = "Flagged"
            self.review_result = "Pending Review"
            ACCOUNTS_DB[self.sender_id]["watchlisted"] = True
        else:
            self.status = "Approved"


def process_transaction_flow(sender_id, recipient_id, amount, login_ip, transfer_ip, user_pin):
    """Aliran penuh pemprosesan transaksi pengguna."""
    txn_id = f"TXN-{len(TRANSACTIONS_DB) + 1001}"
    txn = Transaction(txn_id, sender_id, recipient_id, amount, login_ip, transfer_ip)

    # Langkah 1: Pengesahan Mandatori
    if not txn.validate_mandatory():
        txn.status = "Rejected"
        TRANSACTIONS_DB.append(txn)
        txn.display_transaction()
        return txn

    # Langkah 2: Penilaian Risiko
    txn.calculate_risk_score()
    txn.update_status()

    if txn.status == "Rejected":
        TRANSACTIONS_DB.append(txn)
        txn.display_transaction()
        return txn

    if txn.status == "Flagged":
        print("[DITAHAN] Transaksi mencurigakan dan ditahan untuk semakan pentadbir.")
        TRANSACTIONS_DB.append(txn)
        txn.display_transaction()
        return txn

    # Langkah 3: Jika Approved, sahkan penerima & minta PIN semula
    recipient_name = ACCOUNTS_DB[recipient_id]["name"]
    print(f"\nPenerima: {recipient_name} ({recipient_id}) | Jumlah: RM {txn.amount:.2f}")
    confirm = input("Sahkan butiran penerima? (yes/no): ").strip().lower()

    if confirm != "yes":
        txn.status = "Cancelled"
        txn.decision_reasons.append("Dibatalkan oleh pengguna")
        TRANSACTIONS_DB.append(txn)
        txn.display_transaction()
        return txn

    pin_verify = input("Masukkan semula PIN anda untuk melengkapkan pindahan: ").strip()
    if pin_verify == user_pin:
        ACCOUNTS_DB[sender_id]["balance"] -= txn.amount
        ACCOUNTS_DB[recipient_id]["balance"] += txn.amount
        txn.status = "Completed"
        print("[BERJAYA] Pindahan wang selesai!")
    else:
        txn.status = "Authentication Failed"
        txn.decision_reasons.append("Pengesahan PIN gagal semasa pindahan")
        print("[GAGAL] PIN salah. Baki tidak berubah.")

    TRANSACTIONS_DB.append(txn)
    txn.display_transaction()
    return txn

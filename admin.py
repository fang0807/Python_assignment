# admin.py
# Mengaplikasikan: for loops, Nested loops, Lists & Dictionaries filtering, Functions

from transaction import ACCOUNTS_DB, TRANSACTIONS_DB


def calculate_dashboard_indicators():
    """Mengira 5 indikator utama seperti dalam Bahagian 7.4."""
    approved_count = 0
    rejected_count = 0
    flagged_count = 0
    pending_reviews = 0
    fraud_accounts = set()  # Menggunakan Set (Chapter 6) untuk akaun unik

    # Gelung for untuk memeriksa setiap transaksi (Chapter 5)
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
    """Memaparkan ringkasan indikator dashboard di konsol."""
    indicators = calculate_dashboard_indicators()
    print("\n==========================================")
    print("      RINGKASAN DASHBOARD PENTADBIR       ")
    print("==========================================")
    for key, value in indicators.items():
        print(f"- {key:<26}: {value}")
    print("==========================================\n")


def review_flagged_transactions():
    """Membolehkan pentadbir menyemak kes Flagged (Bahagian 4.5 Pseudocode 2)."""
    flagged_list = [
        txn for txn in TRANSACTIONS_DB
        if txn.status == "Flagged" and txn.review_result == "Pending Review"
    ]

    if not flagged_list:
        print("\n[INFO] Tiada transaksi 'Flagged' yang menunggu semakan.")
        return

    print(f"\nTerdapat {len(flagged_list)} transaksi menunggu semakan:")

    for txn in flagged_list:
        txn.display_transaction()
        print(f"IP Log Masuk: {txn.login_ip} | IP Pindahan: {txn.transfer_ip}")

        decision = input("Keputusan Pentadbir (Fraud / Clear / Skip): ").strip().lower()

        if decision == "fraud":
            txn.status = "Rejected"
            txn.review_result = "Fraud"
            txn.decision_reasons.append("Disahkan Fraud oleh Pentadbir")
            # Kekalkan pengirim dalam watchlist
            ACCOUNTS_DB[txn.sender_id]["watchlisted"] = True
            print(f"[DIKEMASKINI] Transaksi {txn.transaction_id} ditolak sebagai FRAUD.")

        elif decision == "clear":
            txn.status = "Approved"
            txn.review_result = "Clear"
            txn.decision_reasons.append("Disahkan Selamat (Clear) oleh Pentadbir")
            # Keluarkan pengirim daripada watchlist
            ACCOUNTS_DB[txn.sender_id]["watchlisted"] = False
            print(f"[DIKEMASKINI] Transaksi {txn.transaction_id} disahkan CLEAR.")

        else:
            print(f"[LANGKAU] Transaksi {txn.transaction_id} kekal dalam senarai menunggu.")

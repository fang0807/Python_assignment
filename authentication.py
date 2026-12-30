from datetime import datetime, timedelta
==============================================================================
KONTRAK DATA & SIMULASI SEMENTARA (Gantikan dengan import dari database.py)
==============================================================================
mock_users = {
"amir": {
"account_id": "A1001",
"username": "amir",
"pin": "1234",
"role": "User",
"account_status": "Active",
"locked_until": None,
"failed_attempts": 0,
"usual_ips": ["192.168.1.10"],
"balance": 5000.00,
"transaction_limit": 6000.00,
"watchlisted": False
},
"admin": {
"account_id": "ADM01",
"username": "admin",
"pin": "9999",
"role": "Admin",
"account_status": "Active",
"locked_until": None,
"failed_attempts": 0,
"usual_ips": ["192.168.1.1"],
"balance": 0.00,
"transaction_limit": 0.00,
"watchlisted": False
}
}
blocked_ips = ["10.0.0.99", "203.0.113.50"]
login_logs = []
def record_login_activity(username, ip_address, status, reason):
login_logs.append({
"timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
"username": username,
"ip_address": ip_address,
"status": status,
"reason": reason
})
def lock_account_24h(user):
user["account_status"] = "Locked"
user["locked_until"] = datetime.now() + timedelta(hours=24)
def check_and_unlock_if_expired(user):
if user["account_status"] == "Locked" and user["locked_until"]:
if datetime.now() >= user["locked_until"]:
user["account_status"] = "Active"
user["failed_attempts"] = 0
user["locked_until"] = None
==============================================================================
FUNGSI UTAMA MODUL AUTHENTICATION (Seksyen 3.1.1 & 4.2 Proposal)
==============================================================================
def login_user():
print("\n=== SECUREPAY LOGIN SYSTEM ===")
username = input("Enter Username: ").strip().lower()
login_ip = input("Enter Simulated Login IP (e.g., 192.168.1.10): ").strip()
1. Semak jika IP berada dalam senarai disekat (Blocked IP)
if login_ip in blocked_ips:
print("[DENIED] Your IP address is blocked due to security policies.")
record_login_activity(username, login_ip, "Denied", "Blocked IP address")
return None, None
2. Semak kewujudan pengguna
user = mock_users.get(username)
if not user:
print("[FAILED] Invalid username or PIN.")
record_login_activity(username, login_ip, "Failed", "Username not found")
return None, None
3. Semak status kunci 24 jam
check_and_unlock_if_expired(user)
if user["account_status"] == "Locked":
print(f"[LOCKED] Account is locked until {user['locked_until'].strftime('%Y-%m-%d %H:%M:%S')}.")
record_login_activity(username, login_ip, "Denied", "Account locked")
return None, None
4. Semak Unfamiliar IP (Seksyen 3.1.1: Mesti sahkan atau kunci 24 jam)
if login_ip not in user["usual_ips"]:
print(f"\n[SECURITY ALERT] Unfamiliar login IP detected: {login_ip}")
confirm = input("Do you recognize this login attempt? (yes/no): ").strip().lower()
if confirm != "yes":
lock_account_24h(user)
print("[LOCKED] Login denied. Account has been locked for 24 hours for safety.")
record_login_activity(username, login_ip, "Locked", "Unconfirmed unfamiliar IP")
return None, None
else:
print("[INFO] Unfamiliar IP confirmed by owner.")
5. Pengesahan PIN (Maksimum 3 cubaan gagal sebelum kunci 24 jam)
while user["failed_attempts"] < 3: pin = input("Enter 4-digit PIN: ").strip() if pin == user["pin"]: user["failed_attempts"] = 0 print(f"\n[SUCCESS] Welcome back, {user['username'].capitalize()}! Role: {user['role']}") record_login_activity(username, login_ip, "Success", "Valid credentials") return user, login_ip else: user["failed_attempts"] += 1 remaining = 3 - user["failed_attempts"] if remaining > 0: print(f"[ERROR] Incorrect PIN. {remaining} attempt(s) remaining.") else: lock_account_24h(user) print("[LOCKED] Maximum failed attempts reached. Account locked for 24 hours.") record_login_activity(username, login_ip, "Locked", "3 failed PIN attempts") return None, None
return None, None
def verify_transaction_pin(user):
"""Digunakan oleh transactions.py sebelum baki dikemas kini (Seksyen 3.2.4)"""
pin = input("Re-enter your 4-digit PIN to authorize transfer: ").strip()
return pin == user["pin"]


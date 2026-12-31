
# authentication.py
# Applying: String Handling, if-elif-else, while loop, break/continue, Dictionaries, Lists, Functions

# Simulated Data (Dummy Data)
BLOCKED_IPS = ["10.0.0.99", "192.168.1.99"]

USERS_DB = {
    "amir": {
        "pin": "1234",
        "role": "user",
        "status": "Active",
        "usual_ips": ["192.168.1.10"],
        "failed_attempts": 0,
        "locked": False
    },
    "admin01": {
        "pin": "9999",
        "role": "admin",
        "status": "Active",
        "usual_ips": ["192.168.1.50"],
        "failed_attempts": 0,
        "locked": False
    }
}

LOGIN_LOGS = []  # List to store login activity records


def log_login_event(username, ip_address, outcome):
    """Records every login attempt into the list."""
    LOGIN_LOGS.append({
        "username": username,
        "ip": ip_address,
        "outcome": outcome
    })


def verify_ip(username, login_ip):
    """Checks whether the IP address is blocked or unrecognized."""
    if login_ip in BLOCKED_IPS:
        print("[WARNING] Your IP address has been blocked by the system.")
        log_login_event(username, login_ip, "Blocked IP")
        return False

    user_data = USERS_DB[username]
    if login_ip not in user_data["usual_ips"]:
        print(f"[SECURITY NOTICE] Login attempt from an unrecognized IP address ({login_ip}).")
        confirm = input("Is this you? (yes/no): ").strip().lower()
        if confirm != "yes":
            user_data["locked"] = True
            print("[ACCOUNT LOCKED] Your account has been locked for 24 hours due to security reasons.")
            log_login_event(username, login_ip, "Locked - Unconfirmed IP")
            return False
        else:
            # Add to usual IP addresses if confirmed
            user_data["usual_ips"].append(login_ip)
    return True


def login_user():
    """Main function for the user and administrator login process."""
    print("\n=== SECUREPAY LOGIN SYSTEM ===")
    username = input("Enter Username: ").strip()
    login_ip = input("Enter Simulated Login IP (e.g., 192.168.1.10): ").strip()

    # Check whether the account exists
    if username not in USERS_DB:
        print("[ERROR] Username not found.")
        log_login_event(username, login_ip, "Invalid Username")
        return None

    user_data = USERS_DB[username]

    # Check whether the account is locked or inactive
    if user_data["locked"] or user_data["status"] != "Active":
        print("[ACCOUNT LOCKED] Your account is locked for 24 hours or is inactive.")
        log_login_event(username, login_ip, "Account Locked")
        return None

    # Perform IP security verification
    if not verify_ip(username, login_ip):
        return None

    # While loop to limit PIN attempts to 3 times (Chapter 5)
    while user_data["failed_attempts"] < 3:
        pin_input = input("Enter PIN (4 digits): ").strip()

        if pin_input == user_data["pin"]:
            user_data["failed_attempts"] = 0  # Reset failed attempts
            print(f"[SUCCESS] Welcome, {username}! (Role: {user_data['role'].upper()})")
            log_login_event(username, login_ip, "Login Success")
            return {
                "username": username,
                "role": user_data["role"],
                "login_ip": login_ip
            }
        else:
            user_data["failed_attempts"] += 1
            remaining = 3 - user_data["failed_attempts"]
            print(f"[ERROR] Incorrect PIN. Remaining attempts: {remaining}")

            if user_data["failed_attempts"] >= 3:
                user_data["locked"] = True
                print("[ACCOUNT LOCKED] 3 failed attempts. Your account has been locked for 24 hours.")
                log_login_event(username, login_ip, "Locked - 3 Failed Attempts")
                break

    return None

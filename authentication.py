# authentication.py
# Mengaplikasikan: String Handling, if-elif-else, while loop, break/continue, Dictionaries, Lists, Functions

# Andaian data simulasi (Dummy Data)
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

LOGIN_LOGS = []  # List untuk menyimpan rekod aktiviti log masuk


def log_login_event(username, ip_address, outcome):
    """Merekodkan setiap percubaan log masuk ke dalam list."""
    LOGIN_LOGS.append({
        "username": username,
        "ip": ip_address,
        "outcome": outcome
    })


def verify_ip(username, login_ip):
    """Menyemak sama ada IP disekat atau tidak dikenali."""
    if login_ip in BLOCKED_IPS:
        print("[AMARAN] Alamat IP anda telah disekat oleh sistem.")
        log_login_event(username, login_ip, "Blocked IP")
        return False

    user_data = USERS_DB[username]
    if login_ip not in user_data["usual_ips"]:
        print(f"[NOTIS KESELAMATAN] Log masuk daripada IP tidak dikenali ({login_ip}).")
        confirm = input("Adakah ini anda? (yes/no): ").strip().lower()
        if confirm != "yes":
            user_data["locked"] = True
            print("[SEKATAN] Akaun dikunci selama 24 jam atas faktor keselamatan.")
            log_login_event(username, login_ip, "Locked - Unconfirmed IP")
            return False
        else:
            # Tambah ke IP biasa jika disahkan
            user_data["usual_ips"].append(login_ip)
    return True


def login_user():
    """Fungsi utama untuk proses log masuk pengguna dan pentadbir."""
    print("\n=== SISTEM LOG MASUK SECUREPAY ===")
    username = input("Masukkan Username: ").strip()
    login_ip = input("Masukkan Simulasi IP Log Masuk (cth: 192.168.1.10): ").strip()

    # Semak kewujudan akaun
    if username not in USERS_DB:
        print("[RALAT] Username tidak dijumpai.")
        log_login_event(username, login_ip, "Invalid Username")
        return None

    user_data = USERS_DB[username]

    # Semak status akaun dikunci
    if user_data["locked"] or user_data["status"] != "Active":
        print("[SEKATAN] Akaun anda sedang dikunci selama 24 jam atau tidak aktif.")
        log_login_event(username, login_ip, "Account Locked")
        return None

    # Semak keselamatan IP
    if not verify_ip(username, login_ip):
        return None

    # Gelung while untuk had 3 kali percubaan PIN (Chapter 5)
    while user_data["failed_attempts"] < 3:
        pin_input = input("Masukkan PIN (4 digit): ").strip()

        if pin_input == user_data["pin"]:
            user_data["failed_attempts"] = 0  # Reset semula percubaan gagal
            print(f"[BERJAYA] Selamat datang, {username}! (Peranan: {user_data['role'].upper()})")
            log_login_event(username, login_ip, "Login Success")
            return {
                "username": username,
                "role": user_data["role"],
                "login_ip": login_ip
            }
        else:
            user_data["failed_attempts"] += 1
            baki = 3 - user_data["failed_attempts"]
            print(f"[RALAT] PIN salah. Baki percubaan: {baki}")

            if user_data["failed_attempts"] >= 3:
                user_data["locked"] = True
                print("[SEKATAN] 3 percubaan gagal. Akaun dikunci selama 24 jam.")
                log_login_event(username, login_ip, "Locked - 3 Failed Attempts")
                break

    return None

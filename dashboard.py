import os
import sqlite3
from datetime import datetime

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wallet.db")

STATUS_APPROVED = "Approved"
STATUS_COMPLETED = "Completed"
STATUS_FLAGGED = "Flagged"
STATUS_REJECTED = "Rejected"
STATUS_CANCELLED = "Cancelled"
STATUS_AUTH_FAILED = "Authentication Failed"

REVIEW_NONE = "None"
REVIEW_PENDING = "Pending Review"
REVIEW_FRAUD = "Fraud"
REVIEW_CLEAR = "Clear"

HIGH_RISK_SCORE = 80            # risk_score >= 80 means High Risk

OUTCOME_LABELS = [
    "Completed",
    "Approved (Cleared)",
    "Authentication Failed",
    "Cancelled",
    "Flagged (Pending Review)",
    "High Risk",
    "Rejected (Fraud)",
    "Rejected (Checks)",
    "Other",
]

LOGIN_GROUPS = ["Success", "Locked", "Blocked IP", "Invalid Username"]

ALLOWED_TABLES = ("transactions", "login_events")

# 1. Reading data
def load_rows(table_name, db_file=DB_FILE):
    """Return every row of a table as a list of dictionaries.

    Returns an empty list if the database or table cannot be read, so the
    dashboard shows zeros instead of crashing.
    """
    if table_name not in ALLOWED_TABLES:
        raise ValueError("Unknown table: " + table_name)

    try:
        conn = sqlite3.connect(db_file)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM " + table_name + " ORDER BY rowid")
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except sqlite3.Error as error:
        print("Dashboard warning: cannot read", table_name, "-", error)
        return []


def sync_database(db_file=DB_FILE):
    """Ask database.py to save the program's current data into wallet.db."""
    try:
        import database
        database.sync_all(db_file)
    except ImportError as error:
        print("Dashboard note: program modules not found, showing saved data only -", error)

# 2. Calculations 
def is_pending_review(row):
    """True for a Flagged transaction that has no administrator decision yet."""
    return row.get("status") == STATUS_FLAGGED and row.get("review_result") == REVIEW_PENDING


def count_approved(rows):
    """Count transactions with status Approved or Completed."""
    total = 0
    for row in rows:
        if row.get("status") in (STATUS_APPROVED, STATUS_COMPLETED):
            total += 1
    return total


def count_rejected(rows):
    """Count transactions with status Rejected."""
    total = 0
    for row in rows:
        if row.get("status") == STATUS_REJECTED:
            total += 1
    return total


def count_flagged(rows):
    """Count transactions with status Flagged."""
    total = 0
    for row in rows:
        if row.get("status") == STATUS_FLAGGED:
            total += 1
    return total


def count_pending_reviews(rows):
    """Count Flagged transactions that still wait for an administrator."""
    total = 0
    for row in rows:
        if is_pending_review(row):
            total += 1
    return total


def count_confirmed_fraud_accounts(rows):
    """Count unique sender accounts whose transaction was confirmed as fraud."""
    fraud_accounts = set()
    for row in rows:
        if row.get("status") == STATUS_REJECTED and row.get("review_result") == REVIEW_FRAUD:
            fraud_accounts.add(row.get("sender_id"))
    return len(fraud_accounts)


def review_result_counts(rows):
    """Count Flagged cases by administrator review result."""
    counts = {"Pending": 0, "Fraud": 0, "Clear": 0}
    for row in rows:
        result = row.get("review_result")
        if is_pending_review(row):
            counts["Pending"] += 1
        elif result == REVIEW_FRAUD:
            counts["Fraud"] += 1
        elif result == REVIEW_CLEAR:
            counts["Clear"] += 1
    return counts


def classify_outcome(row):
    """Give every transaction exactly ONE outcome label (for the donut chart)."""
    status = row.get("status")
    if status == STATUS_REJECTED:
        if row.get("review_result") == REVIEW_FRAUD:
            return "Rejected (Fraud)"
        if row.get("risk_score", 0) >= HIGH_RISK_SCORE:
            return "High Risk"
        return "Rejected (Checks)"
    if status == STATUS_COMPLETED:
        return "Completed"
    if status == STATUS_APPROVED:
        return "Approved (Cleared)"
    if status == STATUS_AUTH_FAILED:
        return "Authentication Failed"
    if status == STATUS_CANCELLED:
        return "Cancelled"
    if status == STATUS_FLAGGED:
        return "Flagged (Pending Review)"
    return "Other"


def outcome_distribution(rows):
    """Count transactions for each outcome label."""
    counts = {}
    for label in OUTCOME_LABELS:
        counts[label] = 0
    for row in rows:
        counts[classify_outcome(row)] += 1
    return counts


def running_totals(rows):
    """Cumulative counts in processing order (for the line chart).

    Returns four lists of the same length:
      numbers   : 1, 2, 3 ... (transaction number)
      completed : status Completed
      flagged   : sent to the administrator (review_result is not "None")
      rejected  : rejected straight away by the system (no review)
    """
    numbers = []
    completed = []
    flagged = []
    rejected = []
    done = 0
    sent_to_admin = 0
    auto_rejected = 0
    position = 0
    for row in rows:
        position += 1
        if row.get("status") == STATUS_COMPLETED:
            done += 1
        if row.get("review_result") != REVIEW_NONE:
            sent_to_admin += 1
        elif row.get("status") == STATUS_REJECTED:
            auto_rejected += 1
        numbers.append(position)
        completed.append(done)
        flagged.append(sent_to_admin)
        rejected.append(auto_rejected)
    return numbers, completed, flagged, rejected


def login_group(outcome):
    """Put each login outcome text into one of four groups."""
    text = str(outcome)
    if text.startswith("Login Success"):
        return "Success"
    if text == "Blocked IP":
        return "Blocked IP"
    if text == "Invalid Username":
        return "Invalid Username"
    if "Locked" in text:
        return "Locked"
    return "Locked"


def login_outcome_counts(events):
    """Count login events for each group."""
    counts = {}
    for group in LOGIN_GROUPS:
        counts[group] = 0
    for event in events:
        counts[login_group(event.get("outcome"))] += 1
    return counts


def risk_value(row):
    """Risk score of a row (0 if it has none). Used to sort the review queue."""
    score = row.get("risk_score")
    if score is None:
        return 0
    return score


def get_flagged_queue(rows, max_rows=7):
    """Build the admin review queue shown next to the review donut chart.

    Pending cases come first (highest risk score first), then the cases the
    administrator has already decided.
    Returns: (rows_to_show, total_cases, total_pending)
    """
    pending = []
    decided = []
    for row in rows:
        if is_pending_review(row):
            pending.append(row)
        elif row.get("review_result") in (REVIEW_FRAUD, REVIEW_CLEAR):
            decided.append(row)

    pending = sorted(pending, key=risk_value, reverse=True)
    decided = sorted(decided, key=risk_value, reverse=True)
    queue = pending + decided
    return queue[:max_rows], len(queue), len(pending)


def calculate_dashboard_data(db_file=DB_FILE):
    """Read wallet.db and return every value the dashboard needs."""
    transactions = load_rows("transactions", db_file)
    events = load_rows("login_events", db_file)

    numbers, completed, flagged, rejected = running_totals(transactions)
    queue, case_total, pending_total = get_flagged_queue(transactions)

    return {
        "indicators": {
            "Total Transactions": len(transactions),
            "Approved": count_approved(transactions),
            "Rejected": count_rejected(transactions),
            "Flagged": count_flagged(transactions),
            "Pending Reviews": count_pending_reviews(transactions),
            "Confirmed Fraud Accounts": count_confirmed_fraud_accounts(transactions),
        },
        "outcomes": outcome_distribution(transactions),
        "review": review_result_counts(transactions),
        "queue": queue,
        "case_total": case_total,
        "pending_total": pending_total,
        "numbers": numbers,
        "completed": completed,
        "flagged": flagged,
        "rejected": rejected,
        "login": login_outcome_counts(events),
        "total_transactions": len(transactions),
    }

# 3. Design 
BG = "#f1f4fa"          # page background
NAVY = "#1b2a49"        # header and main text
MUTED = "#64748b"       # grey text
LINE = "#e2e8f0"        # light lines
BLUE = "#3b82f6"
GREEN = "#16a34a"
RED = "#e11d48"
ORANGE = "#f97316"
AMBER = "#f59e0b"
PURPLE = "#7c3aed"
GREY = "#94a3b8"

CARD_COLOURS = [BLUE, GREEN, RED, ORANGE, AMBER, PURPLE]

OUTCOME_COLOURS = {
    "Completed": GREEN,
    "Approved (Cleared)": "#86efac",
    "Authentication Failed": PURPLE,
    "Cancelled": GREY,
    "Flagged (Pending Review)": AMBER,
    "High Risk": RED,
    "Rejected (Fraud)": "#9f1239",
    "Rejected (Checks)": "#475569",
    "Other": "#cbd5e1",
}
REVIEW_COLOURS = {"Pending": AMBER, "Fraud": RED, "Clear": GREEN}
LOGIN_COLOURS = {"Success": GREEN, "Locked": RED, "Blocked IP": PURPLE,
                 "Invalid Username": AMBER}


def rounded_box(fig, x, y, w, h, colour, radius_in=0.10, edge=None, layer=-5):
    """Draw a rounded rectangle in FIGURE coordinates (0 to 1)."""
    width_in, height_in = fig.get_size_inches()
    patch = FancyBboxPatch((x, y), w, h,
                           boxstyle="round,pad=0,rounding_size=" + str(radius_in / width_in),
                           mutation_aspect=height_in / width_in,
                           facecolor=colour, edgecolor=edge if edge else "none",
                           linewidth=0.8, transform=fig.transFigure, zorder=layer)
    fig.add_artist(patch)


def add_panel(fig, ax, pad_x=0.012, pad_bottom=0.02, pad_top=0.045):
    """Put a white rounded 'card' with a soft shadow behind an axes."""
    pos = ax.get_position()
    x = pos.x0 - pad_x
    y = pos.y0 - pad_bottom
    w = pos.width + 2 * pad_x
    h = pos.height + pad_bottom + pad_top
    rounded_box(fig, x + 0.002, y - 0.003, w, h, "#dbe2ee", layer=-6)   # shadow
    rounded_box(fig, x, y, w, h, "white", edge=LINE, layer=-5)           # card
    ax.set_facecolor("none")


def style_axes(ax):
    """Clean chart look: no top/right lines, light grid, grey ticks."""
    ax.set_facecolor("none")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(LINE)
    ax.tick_params(colors=MUTED, labelsize=8.5, length=0)
    ax.grid(axis="y", color=LINE, linewidth=0.8)
    ax.set_axisbelow(True)


def panel_title(fig, ax, text, subtitle=""):
    """Title at the top-left of a panel."""
    pos = ax.get_position()
    fig.text(pos.x0, pos.y1 + 0.022, text, fontsize=11.5, fontweight="bold",
             color=NAVY, ha="left", va="center")
    if subtitle:
        fig.text(pos.x1, pos.y1 + 0.022, subtitle, fontsize=8.5, color=MUTED,
                 ha="right", va="center")


def draw_indicator(fig, ax, title, value, colour):
    """Draw one summary indicator card."""
    ax.axis("off")
    pos = ax.get_position()
    rounded_box(fig, pos.x0 + 0.002, pos.y0 - 0.004, pos.width, pos.height, "#dbe2ee", layer=-6)
    rounded_box(fig, pos.x0, pos.y0, pos.width, pos.height, "white", edge=LINE, layer=-5)
    rounded_box(fig, pos.x0, pos.y0, 0.006, pos.height, colour, radius_in=0.03, layer=-4)
    ax.text(0.10, 0.70, title.upper(), fontsize=7.6, fontweight="bold",
            color=MUTED, transform=ax.transAxes, va="center")
    ax.text(0.10, 0.30, str(value), fontsize=27, fontweight="bold",
            color=colour, transform=ax.transAxes, va="center")


def draw_no_data(ax, message="No data yet"):
    """Show a clear message when a chart has no data."""
    ax.axis("off")
    ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=12,
            color=GREY, transform=ax.transAxes)


def draw_donut(fig, ax, title, counts, colour_map):
    """Donut chart with the total in the middle (zero slices are skipped)."""
    add_panel(fig, ax, pad_bottom=0.075)
    panel_title(fig, ax, title)

    names = []
    sizes = []
    colours = []
    for name, count in counts.items():
        if count > 0:
            names.append(name + "  (" + str(count) + ")")
            sizes.append(count)
            colours.append(colour_map[name])
    if len(sizes) == 0:
        draw_no_data(ax)
        return

    wedges, texts = ax.pie(sizes, colors=colours, startangle=90, counterclock=False,
                           wedgeprops={"width": 0.38, "edgecolor": "white", "linewidth": 2})
    ax.text(0, 0.07, str(sum(sizes)), ha="center", va="center", fontsize=22,
            fontweight="bold", color=NAVY)
    ax.text(0, -0.2, "total", ha="center", va="center", fontsize=9, color=MUTED)
    ax.legend(wedges, names, loc="upper center", bbox_to_anchor=(0.5, 0.0),
              ncol=2, fontsize=8, frameon=False, labelcolor=NAVY, handlelength=1,
              columnspacing=1.2)


def shorten(text, limit):
    """Cut long text so it fits a table cell."""
    text = str(text) if text else "-"
    if len(text) > limit:
        return text[:limit - 3] + "..."
    return text


def draw_pill(fig, ax, x, y, w, h, colour, text):
    """Small coloured label (status / action button) inside an axes."""
    pos = ax.get_position()
    width_in, height_in = fig.get_size_inches()
    aspect = (pos.height * height_in) / (pos.width * width_in)
    patch = FancyBboxPatch((x, y), w, h,
                           boxstyle="round,pad=0,rounding_size=" + str(h * aspect / 2),
                           mutation_aspect=aspect, facecolor=colour, edgecolor="none",
                           transform=ax.transAxes)
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8,
            fontweight="bold", color="white", transform=ax.transAxes)


def draw_review_queue(fig, ax, data):
    """Admin panel: flagged transactions waiting for (or given) a decision."""
    add_panel(fig, ax, pad_bottom=0.075)
    ax.axis("off")
    panel_title(fig, ax, "Flagged Transactions - Admin Review Queue",
                str(data["pending_total"]) + " pending of " + str(data["case_total"]) + " flagged")

    queue = data["queue"]
    if len(queue) == 0:
        draw_no_data(ax, "No flagged transactions")
        return

    column_x = [0.02, 0.15, 0.25, 0.375, 0.445, 0.83]
    headers = ["ID", "Sender", "Amount (RM)", "Risk", "Reason", "Action"]

    ax.add_patch(Rectangle((0, 0.88), 1, 0.10, facecolor="#eef2f9", edgecolor="none",
                           transform=ax.transAxes))
    for x, header in zip(column_x, headers):
        ax.text(x, 0.93, header, fontsize=8.5, fontweight="bold", color=MUTED,
                va="center", transform=ax.transAxes)

    row_height = 0.105
    y_top = 0.86
    position = 0
    for row in queue:
        y = y_top - position * row_height
        if position % 2 == 1:
            ax.add_patch(Rectangle((0, y - row_height + 0.01), 1, row_height,
                                   facecolor="#f8fafc", edgecolor="none",
                                   transform=ax.transAxes))
        middle = y - row_height / 2 + 0.01
        cells = [row.get("transaction_id"), row.get("sender_id"),
                 "{:,.2f}".format(row.get("amount", 0)),
                 str(int(risk_value(row))),
                 shorten(row.get("decision_reasons"), 32)]
        for x, cell in zip(column_x, cells):
            ax.text(x, middle, str(cell), fontsize=8.2, color=NAVY, va="center",
                    transform=ax.transAxes)

        if is_pending_review(row):
            draw_pill(fig, ax, 0.82, middle - 0.035, 0.16, 0.07, BLUE, "Review")
        elif row.get("review_result") == REVIEW_FRAUD:
            draw_pill(fig, ax, 0.82, middle - 0.035, 0.16, 0.07, RED, "Fraud")
        else:
            draw_pill(fig, ax, 0.82, middle - 0.035, 0.16, 0.07, GREEN, "Clear")
        position += 1

    ax.text(0.02, -0.04, "Showing " + str(len(queue)) + " of " + str(data["case_total"])
            + ". Use the admin review menu to mark a case Fraud or Clear.",
            fontsize=7.5, color=MUTED, va="bottom", transform=ax.transAxes)


def draw_line_chart(fig, ax, data):
    """Cumulative number of transactions by outcome, in processing order."""
    add_panel(fig, ax, pad_bottom=0.04)
    panel_title(fig, ax, "Transaction Volume Overview", "cumulative, in processing order")
    if len(data["numbers"]) == 0:
        draw_no_data(ax)
        return

    style_axes(ax)
    numbers = data["numbers"]
    ax.plot(numbers, data["completed"], color=GREEN, linewidth=2.2, label="Completed")
    ax.fill_between(numbers, data["completed"], color=GREEN, alpha=0.08)
    ax.plot(numbers, data["flagged"], color=AMBER, linewidth=2.2, label="Sent for admin review")
    ax.fill_between(numbers, data["flagged"], color=AMBER, alpha=0.08)
    ax.plot(numbers, data["rejected"], color=RED, linewidth=2.2, label="Rejected by system")
    ax.fill_between(numbers, data["rejected"], color=RED, alpha=0.08)

    ax.set_xlim(1, max(numbers))
    ax.set_xlabel("Transaction number (processing order)", fontsize=9, color=MUTED)
    ax.set_ylabel("Cumulative transactions", fontsize=9, color=MUTED)
    ax.legend(loc="upper left", frameon=False, fontsize=9, labelcolor=NAVY)


def draw_login_chart(fig, ax, data):
    """Login outcomes as bars."""
    add_panel(fig, ax, pad_bottom=0.04)
    panel_title(fig, ax, "Login Activity")
    names = list(data["login"].keys())
    values = list(data["login"].values())
    if sum(values) == 0:
        draw_no_data(ax)
        return

    style_axes(ax)
    colours = []
    for name in names:
        colours.append(LOGIN_COLOURS[name])
    bars = ax.bar(names, values, width=0.55, color=colours)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.15, str(value),
                ha="center", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.set_ylim(0, max(values) * 1.2)
    ax.set_xlabel("Login outcome", fontsize=9, color=MUTED)
    ax.set_ylabel("Number of login events", fontsize=9, color=MUTED)
    ax.tick_params(axis="x", labelsize=8)


# ---------------------------------------------------------------------------
# 4. The full dashboard
# ---------------------------------------------------------------------------
def draw_dashboard(data, save_path=None, block=True):
    """Draw 6 indicators, 4 charts and the admin review queue."""
    fig = plt.figure(figsize=(16, 10.5), facecolor=BG)

    # Header bar
    rounded_box(fig, 0.0, 0.925, 1.0, 0.075, NAVY, radius_in=0.0, layer=-5)
    fig.text(0.03, 0.964, "E-Wallet Fraud Detector", fontsize=19, fontweight="bold",
             color="white", va="center")
    fig.text(0.03, 0.940, "Administrator Dashboard", fontsize=10.5, color="#a9b8d6",
             va="center")
    fig.text(0.97, 0.964, datetime.now().strftime("%d %b %Y, %H:%M:%S"), fontsize=10,
             color="white", ha="right", va="center")
    fig.text(0.97, 0.940, "Last updated  |  " + str(data["total_transactions"])
             + " transactions recorded", fontsize=9, color="#a9b8d6", ha="right", va="center")

    grid = fig.add_gridspec(3, 12, height_ratios=[0.42, 1.15, 1.35],
                            left=0.04, right=0.96, top=0.885, bottom=0.085,
                            hspace=0.55, wspace=0.9)

    # Row 1: indicator cards
    position = 0
    for title, value in data["indicators"].items():
        ax = fig.add_subplot(grid[0, position * 2:position * 2 + 2])
        draw_indicator(fig, ax, title, value, CARD_COLOURS[position])
        position += 1

    # Row 2: line chart + login activity
    draw_line_chart(fig, fig.add_subplot(grid[1, 0:8]), data)
    draw_login_chart(fig, fig.add_subplot(grid[1, 8:12]), data)

    # Row 3: two donuts + admin review queue
    draw_donut(fig, fig.add_subplot(grid[2, 0:3]), "Transaction Status",
               data["outcomes"], OUTCOME_COLOURS)
    draw_donut(fig, fig.add_subplot(grid[2, 3:6]), "Flagged - Review Result",
               data["review"], REVIEW_COLOURS)
    draw_review_queue(fig, fig.add_subplot(grid[2, 6:12]), data)

    if save_path:
        fig.savefig(save_path, dpi=150, facecolor=fig.get_facecolor())
        plt.close(fig)
    else:
        plt.show(block=block)


def show_dashboard(save_path=None, block=True, db_file=DB_FILE, sync=True):
    """Save the program's data to wallet.db, recalculate everything, draw the dashboard.

    Call this from the admin menu, and again after every review to refresh.
    save_path: give a file name (e.g. "dashboard.png") to save a screenshot.
    sync: set False to show wallet.db exactly as it is.
    """
    plt.close("all")
    if sync:
        sync_database(db_file)
    data = calculate_dashboard_data(db_file)
    draw_dashboard(data, save_path, block)
    return data


if __name__ == "__main__":
    show_dashboard()
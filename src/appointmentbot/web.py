from pathlib import Path
from flask import Flask, render_template

from .db import get_connection

BASE_DIR = Path(__file__).resolve().parent.parent.parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)

DAY_LABELS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@app.route("/")
def index():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """SELECT * FROM appointments
           WHERE status = 'confirmed'
           ORDER BY appointment_date, start_time"""
    )
    appointments = [dict(row) for row in cur.fetchall()]

    cur.execute("SELECT * FROM availability WHERE active = 1 ORDER BY day_of_week, start_time")
    availability_rows = [dict(row) for row in cur.fetchall()]
    for row in availability_rows:
        row["day_label"] = DAY_LABELS[row["day_of_week"]]

    cur.execute("SELECT * FROM blocked_dates ORDER BY blocked_date")
    blocked_dates = [dict(row) for row in cur.fetchall()]

    conn.close()

    return render_template(
        "index.html",
        appointments=appointments,
        availability_rows=availability_rows,
        blocked_dates=blocked_dates,
    )


def run_server(port=5002):
    app.run(port=port, debug=True)


if __name__ == "__main__":
    run_server()

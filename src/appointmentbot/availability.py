from datetime import datetime, timedelta, date
from .db import get_connection


def set_weekly_availability(day_of_week: int, start_time: str, end_time: str, slot_minutes: int = 30):
    """day_of_week: 0=Monday ... 6=Sunday. Times as 'HH:MM' 24hr."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO availability (day_of_week, start_time, end_time, slot_minutes, active)
           VALUES (?, ?, ?, ?, 1)""",
        (day_of_week, start_time, end_time, slot_minutes),
    )
    conn.commit()
    conn.close()


def block_date(blocked_date: str, reason: str = ""):
    """blocked_date as 'YYYY-MM-DD'."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO blocked_dates (blocked_date, reason) VALUES (?, ?)",
        (blocked_date, reason),
    )
    conn.commit()
    conn.close()


def _generate_slots(start_time: str, end_time: str, slot_minutes: int):
    slots = []
    fmt = "%H:%M"
    current = datetime.strptime(start_time, fmt)
    end = datetime.strptime(end_time, fmt)
    while current + timedelta(minutes=slot_minutes) <= end:
        slot_end = current + timedelta(minutes=slot_minutes)
        slots.append((current.strftime(fmt), slot_end.strftime(fmt)))
        current = slot_end
    return slots


def get_open_slots(target_date: str):
    """Returns list of (start_time, end_time) tuples still open on target_date ('YYYY-MM-DD')."""
    conn = get_connection()
    cur = conn.cursor()

    day_of_week = datetime.strptime(target_date, "%Y-%m-%d").weekday()

    cur.execute(
        "SELECT * FROM blocked_dates WHERE blocked_date = ?", (target_date,)
    )
    if cur.fetchone():
        conn.close()
        return []

    cur.execute(
        "SELECT * FROM availability WHERE day_of_week = ? AND active = 1",
        (day_of_week,),
    )
    windows = cur.fetchall()

    cur.execute(
        """SELECT start_time, end_time FROM appointments
           WHERE appointment_date = ? AND status = 'confirmed'""",
        (target_date,),
    )
    booked = {(row["start_time"], row["end_time"]) for row in cur.fetchall()}

    conn.close()

    open_slots = []
    for window in windows:
        candidate_slots = _generate_slots(
            window["start_time"], window["end_time"], window["slot_minutes"]
        )
        for slot in candidate_slots:
            if slot not in booked:
                open_slots.append(slot)

    return open_slots

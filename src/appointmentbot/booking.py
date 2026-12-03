from datetime import datetime
from .db import get_connection
from .availability import get_open_slots


def book_appointment(slack_user_id: str, slack_user_name: str, target_date: str, start_time: str, end_time: str):
    """Books a slot if it's still open. Raises ValueError if the slot is no longer available."""
    open_slots = get_open_slots(target_date)
    if (start_time, end_time) not in open_slots:
        raise ValueError(f"Slot {start_time}-{end_time} on {target_date} is no longer available.")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO appointments
           (slack_user_id, slack_user_name, appointment_date, start_time, end_time, status, created_at, reminder_sent)
           VALUES (?, ?, ?, ?, ?, 'confirmed', ?, 0)""",
        (slack_user_id, slack_user_name, target_date, start_time, end_time, datetime.utcnow().isoformat()),
    )
    conn.commit()
    appointment_id = cur.lastrowid
    conn.close()
    return appointment_id


def get_user_appointments(slack_user_id: str):
    """Returns all upcoming confirmed appointments for a user, soonest first."""
    conn = get_connection()
    cur = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d")
    cur.execute(
        """SELECT * FROM appointments
           WHERE slack_user_id = ? AND status = 'confirmed' AND appointment_date >= ?
           ORDER BY appointment_date, start_time""",
        (slack_user_id, today),
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def cancel_appointment(appointment_id: int, slack_user_id: str):
    """Cancels an appointment, but only if it belongs to the requesting user."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM appointments WHERE id = ? AND slack_user_id = ?",
        (appointment_id, slack_user_id),
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        raise ValueError("Appointment not found or doesn't belong to this user.")

    cur.execute(
        "UPDATE appointments SET status = 'cancelled' WHERE id = ?",
        (appointment_id,),
    )
    conn.commit()
    conn.close()


def get_appointments_needing_reminder(minutes_before: int = 60):
    """Finds confirmed, un-reminded appointments starting within minutes_before from now."""
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now()
    cur.execute(
        """SELECT * FROM appointments
           WHERE status = 'confirmed' AND reminder_sent = 0"""
    )
    rows = cur.fetchall()
    conn.close()

    due = []
    for row in rows:
        appt_dt = datetime.strptime(f"{row['appointment_date']} {row['start_time']}", "%Y-%m-%d %H:%M")
        delta_minutes = (appt_dt - now).total_seconds() / 60
        if 0 <= delta_minutes <= minutes_before:
            due.append(dict(row))
    return due


def mark_reminder_sent(appointment_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE appointments SET reminder_sent = 1 WHERE id = ?",
        (appointment_id,),
    )
    conn.commit()
    conn.close()

import os
import hmac
import hashlib
import time
from flask import Flask, request, jsonify
from dotenv import load_dotenv

from src.appointmentbot.availability import get_open_slots, set_weekly_availability, block_date
from src.appointmentbot.booking import book_appointment, get_user_appointments, cancel_appointment

load_dotenv()

app = Flask(__name__)
SIGNING_SECRET = os.environ["SLACK_SIGNING_SECRET"]


def verify_slack_request(req):
    timestamp = req.headers.get("X-Slack-Request-Timestamp", "")
    if abs(time.time() - int(timestamp)) > 60 * 5:
        return False

    sig_basestring = f"v0:{timestamp}:{req.get_data(as_text=True)}"
    my_signature = "v0=" + hmac.new(
        SIGNING_SECRET.encode(), sig_basestring.encode(), hashlib.sha256
    ).hexdigest()

    slack_signature = req.headers.get("X-Slack-Signature", "")
    return hmac.compare_digest(my_signature, slack_signature)


@app.route("/slack/commands", methods=["POST"])
def slack_commands():
    if not verify_slack_request(request):
        return jsonify({"error": "invalid signature"}), 403

    command = request.form.get("command")
    user_id = request.form.get("user_id")
    user_name = request.form.get("user_name")
    text = request.form.get("text", "").strip()

    if command == "/book":
        return handle_book(user_id, user_name, text)
    elif command == "/myappointments":
        return handle_myappointments(user_id)
    elif command == "/cancel":
        return handle_cancel(user_id, text)
    elif command == "/availability":
        return handle_availability(text)
    else:
        return jsonify({"response_type": "ephemeral", "text": "Unknown command."})


DAY_NAMES = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}


def handle_availability(text):
    parts = text.split(maxsplit=1)
    if not parts:
        return jsonify({
            "response_type": "ephemeral",
            "text": "Usage:\n`/availability set <day> <start> <end> [slot_minutes]`\n`/availability block <YYYY-MM-DD> [reason]`"
        })

    subcommand = parts[0].lower()

    if subcommand == "set":
        args = parts[1].split() if len(parts) > 1 else []
        if len(args) < 3:
            return jsonify({"response_type": "ephemeral", "text": "Usage: `/availability set <day> <start> <end> [slot_minutes]`"})

        day_name = args[0].lower()
        if day_name not in DAY_NAMES:
            return jsonify({"response_type": "ephemeral", "text": f"Unknown day '{args[0]}'. Use monday-sunday."})

        start_time, end_time = args[1], args[2]
        slot_minutes = int(args[3]) if len(args) > 3 else 30

        set_weekly_availability(DAY_NAMES[day_name], start_time, end_time, slot_minutes)
        return jsonify({
            "response_type": "ephemeral",
            "text": f"Availability set: {day_name.capitalize()} {start_time}-{end_time} ({slot_minutes}-min slots)."
        })

    elif subcommand == "block":
        args = parts[1].split(maxsplit=1) if len(parts) > 1 else []
        if not args:
            return jsonify({"response_type": "ephemeral", "text": "Usage: `/availability block <YYYY-MM-DD> [reason]`"})

        blocked_date = args[0]
        reason = args[1] if len(args) > 1 else ""

        block_date(blocked_date, reason)
        return jsonify({"response_type": "ephemeral", "text": f"Blocked {blocked_date}" + (f" ({reason})" if reason else "") + "."})

    else:
        return jsonify({
            "response_type": "ephemeral",
            "text": "Unknown subcommand. Usage:\n`/availability set <day> <start> <end> [slot_minutes]`\n`/availability block <YYYY-MM-DD> [reason]`"
        })


def handle_book(user_id, user_name, text):
    # Expected format: /book 2026-12-07 09:00
    parts = text.split()
    if len(parts) != 2:
        return jsonify({"response_type": "ephemeral", "text": "Usage: `/book YYYY-MM-DD HH:MM`"})

    target_date, start_time = parts
    open_slots = get_open_slots(target_date)
    matching = [s for s in open_slots if s[0] == start_time]

    if not matching:
        return jsonify({"response_type": "ephemeral", "text": f"Sorry, {start_time} on {target_date} isn't available."})

    start, end = matching[0]
    try:
        appt_id = book_appointment(user_id, user_name, target_date, start, end)
        return jsonify({
            "response_type": "ephemeral",
            "text": f"Booked! Appointment #{appt_id} on {target_date} from {start} to {end}."
        })
    except ValueError as e:
        return jsonify({"response_type": "ephemeral", "text": str(e)})


def handle_myappointments(user_id):
    appts = get_user_appointments(user_id)
    if not appts:
        return jsonify({"response_type": "ephemeral", "text": "You have no upcoming appointments."})

    lines = [f"#{a['id']}: {a['appointment_date']} {a['start_time']}-{a['end_time']}" for a in appts]
    return jsonify({"response_type": "ephemeral", "text": "Your appointments:\n" + "\n".join(lines)})


def handle_cancel(user_id, text):
    if not text.isdigit():
        return jsonify({"response_type": "ephemeral", "text": "Usage: `/cancel <appointment_id>`"})

    try:
        cancel_appointment(int(text), user_id)
        return jsonify({"response_type": "ephemeral", "text": f"Appointment #{text} cancelled."})
    except ValueError as e:
        return jsonify({"response_type": "ephemeral", "text": str(e)})


if __name__ == "__main__":
    app.run(port=5000, debug=True)

import os
import time
from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from src.appointmentbot.booking import get_appointments_needing_reminder, mark_reminder_sent

load_dotenv()

BOT_TOKEN = os.environ["SLACK_BOT_TOKEN"]
client = WebClient(token=BOT_TOKEN)

CHECK_INTERVAL_SECONDS = 60
REMINDER_WINDOW_MINUTES = 60


def send_reminder(appointment):
    user_id = appointment["slack_user_id"]
    date = appointment["appointment_date"]
    start = appointment["start_time"]
    end = appointment["end_time"]

    try:
        dm = client.conversations_open(users=[user_id])
        channel_id = dm["channel"]["id"]

        client.chat_postMessage(
            channel=channel_id,
            text=f"Reminder: you have an appointment today ({date}) from {start} to {end}, coming up soon!"
        )
        mark_reminder_sent(appointment["id"])
        print(f"Sent reminder for appointment #{appointment['id']} to {user_id}")
    except SlackApiError as e:
        print(f"Failed to send reminder for appointment #{appointment['id']}: {e.response['error']}")


def run():
    print(f"Reminder worker started. Checking every {CHECK_INTERVAL_SECONDS}s for appointments within {REMINDER_WINDOW_MINUTES} minutes.")
    while True:
        due = get_appointments_needing_reminder(minutes_before=REMINDER_WINDOW_MINUTES)
        for appointment in due:
            send_reminder(appointment)
        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    run()
In VS Code, create README.md at the project root (C:\Projects\appointmentbot). Paste this in:

# AppointmentBot

A Slack bot for booking, managing, and getting reminders for appointments — built with Python, Flask, and the Slack API. Includes a web dashboard for viewing the schedule at a glance.

## Features

- **Slash commands** — `/book`, `/myappointments`, `/cancel`, and an admin `/availability` command, all handled through a Flask backend with verified Slack request signatures (HMAC/SHA256).
- **Smart scheduling** — weekly recurring availability windows, configurable slot lengths, and the ability to block off specific dates (holidays, time off, etc.).
- **Automated reminders** — a background worker checks for upcoming appointments and sends a real Slack DM to the user shortly before their scheduled time.
- **Web dashboard** — a browser view of all confirmed appointments, the current weekly availability, and blocked dates.
- **SQLite-backed persistence** — appointments, availability, and blocked dates all stored locally with no external database dependency.

## Slash Commands

/book YYYY-MM-DD HH:MM
/myappointments
/cancel <appointment_id>
/availability set <day> <start> <end> [slot_minutes]
/availability block <YYYY-MM-DD> [reason]

## Tech Stack

- Python 3
- Flask (Slack webhook endpoint + web dashboard)
- slack_sdk (bot messaging)
- SQLite (storage)
- ngrok (local tunnel for Slack webhook delivery during development)

## Project Structure


appointmentbot/
├── app.py                      # Flask app handling Slack slash commands
├── reminder_worker.py          # Background worker sending appointment reminders
├── src/appointmentbot/
│   ├── db.py                   # SQLite schema + connection helper (1/3)
│   ├── availability.py         # Weekly availability + open slot calculation
│   ├── booking.py              # Book / view / cancel / reminder logic
│   └── web.py                  # Flask dashboard (appointments, availability, blocked dates)
├── templates/
│   └── index.html              # Dashboard template
└── appointmentbot.db           # SQLite database (gitignored)

## Setup

1. Clone the repo and create a virtual environment:
   

   python -m venv venv
   venv\Scripts\activate
   pip install flask slack_sdk python-dotenv
   

2. Create a Slack app (via [api.slack.com/apps](https://api.slack.com/apps)) with:
   - Slash commands: `/book`, `/myappointments`, `/cancel`, `/availability`
   - Bot scopes: `commands`, `chat:write`, `im:write`, `users:read`
   - Interactivity enabled

3. Create a `.env` file in the project root:
   

   SLACK_BOT_TOKEN=
   SLACK_SIGNING_SECRET=your-s...here
   

4. Initialize the database:
   

   python src\appointmentbot\db.py
   

5. Start the Flask app:
   

   python app.py
   

6. In a separate terminal, tunnel it with ngrok and point your Slack app's slash command URLs at the forwarding address:
   

   ngrok http 5000
   

7. In a separate terminal, start the reminder worker:
   

   python reminder_worker.py
   

8. (Optional) Start the web dashboard on a separate port:
   

   python -c "from src.appointmentbot.web import run_server; run_server()"
   
   View it at `http://127.0.0.1:5002`.

## Example Usage


/availability set monday 09:00 17:00 30
/book 2026-12-07 09:00
/myappointments
/cancel 3

## Possible Improvements

- Deploy to a cloud host (Render, Railway, Fly.io) for persistent uptime instead of local + ngrok
- Multi-admin support with per-admin availability
- Timezone-aware scheduling for distributed teams
- Calendar export (.ics) for booked appointments
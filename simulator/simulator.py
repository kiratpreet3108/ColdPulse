import argparse
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta

API_URL = os.environ.get(
    "COLDPULSE_API_URL",
    "https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/"
)


def send_reading(fridge_id, temperature, timestamp):
    payload = {
        "fridgeId": fridge_id,
        "temperature": temperature,
        "timestamp": timestamp.isoformat().replace("+00:00", "Z")
    }

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as result:
            data = json.loads(result.read().decode())
            body = data.get("body", data)
            if isinstance(body, str):
                body = json.loads(body)

            print(
                f"{fridge_id}: {temperature}°C | "
                f"Status: {body.get('status', 'UNKNOWN')} | "
                f"Incident created: {body.get('incidentCreated', False)} | "
                f"Alert sent: {body.get('alertSent', False)}"
            )
            return body

    except Exception as error:
        print(f"Request failed for {fridge_id}: {error}")
        return None


parser = argparse.ArgumentParser(
    description="Send simulated readings to the ColdPulse API."
)
parser.add_argument(
    "--scenario",
    choices=["normal", "spike", "breach", "recovery", "demo", "multi-fridge"],
    default="demo"
)
parser.add_argument("--fridge", default="FRIDGE-DEMO-001")
args = parser.parse_args()

now = datetime.now(timezone.utc)

if args.scenario == "normal":
    send_reading(args.fridge, 5.0, now)

elif args.scenario == "spike":
    # One out-of-range sample: it should be suspected, not yet an incident.
    send_reading(args.fridge, 10.0, now)

elif args.scenario == "breach":
    # Reset this demo fridge, then simulate a sustained excursion.
    # The timestamps are anchored to one clock reading so the second
    # high sample is six minutes after the first (> the 5-minute rule).
    send_reading(args.fridge, 5.0, now - timedelta(minutes=7))
    send_reading(args.fridge, 10.0, now - timedelta(minutes=6))
    send_reading(args.fridge, 10.5, now)

elif args.scenario == "recovery":
    send_reading(args.fridge, 5.0, now)

elif args.scenario == "multi-fridge":
    # Register three independent simulated refrigerators in FridgeState.
    for fridge_id in ("FRIDGE-001", "FRIDGE-002", "FRIDGE-003"):
        send_reading(fridge_id, 5.0, now)

elif args.scenario == "demo":
    print("Starting ColdPulse demonstration...")
    send_reading(args.fridge, 5.0, now - timedelta(minutes=7))
    send_reading(args.fridge, 10.0, now - timedelta(minutes=6))
    send_reading(args.fridge, 10.5, now)

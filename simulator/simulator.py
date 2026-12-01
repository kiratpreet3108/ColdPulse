import argparse
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta

API_URL = os.environ.get("COLDPULSE_API_URL", "https://vax8ybkb80.execute-api.us-east-1.amazonaws.com/")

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

            # Support both direct API responses and Lambda proxy envelopes.
            body = data.get("body", data)
            if isinstance(body, str):
                body = json.loads(body)

            print(
                f"{fridge_id}: {temperature}°C | "
                f"Status: {body.get('status', 'UNKNOWN')} | "
                f"Alert: {body.get('alertSent', False)}"
            )
            return True

    except Exception as error:
        print(f"Request failed: {error}")
        return False


parser = argparse.ArgumentParser()
parser.add_argument(
    "--scenario",
    choices=["normal", "breach", "recovery", "demo"],
    default="demo"
)
parser.add_argument("--fridge", default="FRIDGE-DEMO-001")
args = parser.parse_args()

now = datetime.now(timezone.utc)

if args.scenario == "normal":
    send_reading(args.fridge, 5.0, now)

elif args.scenario == "breach":
    send_reading(args.fridge, 10.0, now - timedelta(minutes=6))
    send_reading(args.fridge, 10.5, now - timedelta(minutes=1))

elif args.scenario == "recovery":
    send_reading(args.fridge, 5.0, now)

elif args.scenario == "demo":
    print("Starting ColdPulse demonstration...")
    results = [
        send_reading(args.fridge, 5.0, now - timedelta(minutes=7)),
        send_reading(args.fridge, 10.0, now - timedelta(minutes=6)),
        send_reading(args.fridge, 10.5, now - timedelta(minutes=1))
    ]
    print("All requests successful." if all(results)
          else "Some requests failed. Check the errors above.")

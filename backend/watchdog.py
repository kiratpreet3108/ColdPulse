import os
import boto3
from datetime import datetime, timezone, timedelta
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
sns = boto3.client("sns", region_name="us-east-1")

FRIDGE_TABLE = os.environ.get("FRIDGE_TABLE", "ColdPulse_FridgeState")
INCIDENTS_TABLE = os.environ.get("INCIDENTS_TABLE", "ColdPulse_Incidents")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")

fridges = dynamodb.Table(FRIDGE_TABLE)
incidents = dynamodb.Table(INCIDENTS_TABLE)

STALE_AFTER_MINUTES = 10
ESCALATION_AFTER_MINUTES = 30


def parse_time(value):
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def publish_alert(subject, message):
    if SNS_TOPIC_ARN:
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject[:100],
            Message=message
        )
        return True
    print("SNS_TOPIC_ARN is missing; notification not sent.")
    return False


def lambda_handler(event, context):
    now = datetime.now(timezone.utc)
    stale_cutoff = now - timedelta(minutes=STALE_AFTER_MINUTES)
    escalation_cutoff = now - timedelta(minutes=ESCALATION_AFTER_MINUTES)

    checked = 0
    marked_stale = 0
    escalated = 0

    # Detect stale fridges and send one alert per stale period.
    result = fridges.scan()

    while True:
        for item in result.get("Items", []):
            checked += 1
            fridge_id = item["fridgeId"]
            reading_time = parse_time(item.get("lastReadingTime"))

            if not reading_time or reading_time >= stale_cutoff:
                continue

            try:
                fridges.update_item(
                    Key={"fridgeId": fridge_id},
                    UpdateExpression="SET #s = :stale, staleAlertSentAt = :time",
                    ConditionExpression="attribute_not_exists(staleAlertSentAt)",
                    ExpressionAttributeNames={"#s": "status"},
                    ExpressionAttributeValues={
                        ":stale": "STALE",
                        ":time": now.isoformat().replace("+00:00", "Z")
                    }
                )

                try:
                    publish_alert(
                        f"ColdPulse STALE: {fridge_id}",
                        f"Fridge {fridge_id} has not sent a reading for more "
                        f"than {STALE_AFTER_MINUTES} minutes. "
                        f"Last reading: {item.get('lastReadingTime')}."
                    )
                    marked_stale += 1
                except Exception:
                    fridges.update_item(
                        Key={"fridgeId": fridge_id},
                        UpdateExpression="REMOVE staleAlertSentAt"
                    )
                    raise
                print(f"Stale alert processed for {fridge_id}")

            except ClientError as exc:
                if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                    raise

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break
        result = fridges.scan(ExclusiveStartKey=last_key)

    # Escalate unresolved incidents older than 30 minutes.
    result = incidents.scan()

    while True:
        for item in result.get("Items", []):
            status = item.get("status")
            if status not in ("OPEN", "ACKNOWLEDGED"):
                continue

            created = parse_time(item.get("createdAt") or item.get("startedAt"))
            if not created or created >= escalation_cutoff:
                continue

            incident_id = item["incidentId"]
            escalation_time = now.isoformat().replace("+00:00", "Z")

            try:
                incidents.update_item(
                    Key={"incidentId": incident_id},
                    UpdateExpression="SET escalationSentAt = :time",
                    ConditionExpression=(
                        "attribute_not_exists(escalationSentAt) "
                        "AND #s IN (:open, :ack)"
                    ),
                    ExpressionAttributeNames={"#s": "status"},
                    ExpressionAttributeValues={
                        ":time": escalation_time,
                        ":open": "OPEN",
                        ":ack": "ACKNOWLEDGED"
                    }
                )

                try:
                    publish_alert(
                        f"ColdPulse ESCALATION: {incident_id}",
                        f"Incident {incident_id} remains unresolved after "
                        f"{ESCALATION_AFTER_MINUTES} minutes. "
                        f"Fridge: {item.get('fridgeId')}. "
                        f"Current status: {status}."
                    )
                    escalated += 1
                except Exception:
                    incidents.update_item(
                        Key={"incidentId": incident_id},
                        UpdateExpression="REMOVE escalationSentAt"
                    )
                    raise
                print(f"Escalated incident {incident_id}")

            except ClientError as exc:
                if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                    raise

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break
        result = incidents.scan(ExclusiveStartKey=last_key)

    summary = {
        "checkedFridges": checked,
        "staleAlertsProcessed": marked_stale,
        "incidentsEscalated": escalated,
        "checkedAt": now.isoformat()
    }

    print(summary)
    return summary

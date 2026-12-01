import os
import json
import csv
import io
import uuid
import boto3
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
sns = boto3.client("sns", region_name="us-east-1")

FRIDGE_TABLE = os.environ.get("FRIDGE_TABLE", "ColdPulse_FridgeState")
READINGS_TABLE = os.environ.get("READINGS_TABLE", "ColdPulse_Readings")
INCIDENTS_TABLE = os.environ.get("INCIDENTS_TABLE", "ColdPulse_Incidents")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")

fridges = dynamodb.Table(FRIDGE_TABLE)
readings = dynamodb.Table(READINGS_TABLE)
incidents = dynamodb.Table(INCIDENTS_TABLE)

MIN_TEMP = 2.0
MAX_TEMP = 8.0
BREACH_SECONDS = 300
READING_TTL_DAYS = 90


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,OPTIONS,POST",
            "Access-Control-Allow-Headers": "content-type"
        },
        "body": json.dumps(body, default=str)
    }


def parse_timestamp(value):
    if not value:
        return datetime.now(timezone.utc)

    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)



def scan_records(table, max_items=500):
    """Read a bounded number of DynamoDB records."""
    items = []
    params = {"Limit": 100}

    while len(items) < max_items:
        params["Limit"] = min(100, max_items - len(items))
        result = table.scan(**params)
        items.extend(result.get("Items", []))

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

        params["ExclusiveStartKey"] = last_key

    return items



def csv_response(content):
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "text/csv; charset=utf-8",
            "Content-Disposition": 'attachment; filename="coldpulse-daily-report.csv"',
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,OPTIONS,POST",
            "Access-Control-Allow-Headers": "content-type"
        },
        "body": content
    }


def build_daily_report(report_date):
    """Build a daily compliance report using UTC reading timestamps."""

    readings_items = scan_records(readings, max_items=500)
    incident_items = scan_records(incidents, max_items=500)

    daily_readings = [
        item for item in readings_items
        if str(item.get("timestamp", "")).startswith(report_date)
    ]

    daily_incidents = [
        item for item in incident_items
        if str(item.get("createdAt") or item.get("startedAt", "")).startswith(report_date)
    ]

    summary = {}
    safe_total = 0
    unsafe_total = 0

    for item in daily_readings:
        fridge_id = item.get("fridgeId", "UNKNOWN")
        temperature = float(item.get("temperature", 0))
        safe = MIN_TEMP <= temperature <= MAX_TEMP

        if fridge_id not in summary:
            summary[fridge_id] = {
                "fridgeId": fridge_id,
                "totalReadings": 0,
                "safeReadings": 0,
                "outOfRangeReadings": 0,
                "minimumTemperature": temperature,
                "maximumTemperature": temperature
            }

        row = summary[fridge_id]
        row["totalReadings"] += 1
        row["minimumTemperature"] = min(row["minimumTemperature"], temperature)
        row["maximumTemperature"] = max(row["maximumTemperature"], temperature)

        if safe:
            row["safeReadings"] += 1
            safe_total += 1
        else:
            row["outOfRangeReadings"] += 1
            unsafe_total += 1

    fridge_summaries = []

    for row in summary.values():
        total = row["totalReadings"]
        row["compliancePercentage"] = round(
            row["safeReadings"] / total * 100, 2
        ) if total else 0
        fridge_summaries.append(row)

    total_readings = len(daily_readings)

    return {
        "reportDate": report_date,
        "timezone": "UTC",
        "totalFridges": len(fridge_summaries),
        "totalReadings": total_readings,
        "safeReadings": safe_total,
        "outOfRangeReadings": unsafe_total,
        "overallCompliancePercentage": round(
            safe_total / total_readings * 100, 2
        ) if total_readings else 0,
        "incidentCount": len(daily_incidents),
        "fridges": fridge_summaries,
        "incidents": daily_incidents,
        "note": (
            "Compliance is calculated from recorded readings. "
            "Out-of-range counts are sample-based and do not represent "
            "continuous breach duration."
        )
    }


def daily_report_csv(report):
    """Convert the daily report into a downloadable CSV."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Record Type", "Report Date", "Fridge ID",
        "Total Readings", "Safe Readings", "Out-of-Range Readings",
        "Compliance Percentage", "Minimum Temperature",
        "Maximum Temperature", "Incident ID", "Severity",
        "Status", "Created At", "Resolved At"
    ])

    for fridge in report["fridges"]:
        writer.writerow([
            "FRIDGE",
            report["reportDate"],
            fridge["fridgeId"],
            fridge["totalReadings"],
            fridge["safeReadings"],
            fridge["outOfRangeReadings"],
            fridge["compliancePercentage"],
            fridge["minimumTemperature"],
            fridge["maximumTemperature"],
            "", "", "", "", ""
        ])

    for incident in report["incidents"]:
        writer.writerow([
            "INCIDENT",
            report["reportDate"],
            incident.get("fridgeId", ""),
            "", "", "", "", "", "",
            incident.get("incidentId", ""),
            incident.get("severity", ""),
            incident.get("status", ""),
            incident.get("createdAt") or incident.get("startedAt", ""),
            incident.get("resolvedAt", "")
        ])

    return output.getvalue()


def handler(event, context):
    try:
        # Handle browser CORS preflight requests.
        http_method = event.get("requestContext", {}).get("http", {}).get("method")
        if http_method == "OPTIONS":
            return response(200, {"message": "CORS preflight successful"})

        if http_method == "GET":
            path = event.get("rawPath") or event.get("path", "")
            path = path.rstrip("/") or "/"

            if path in ("/reports/daily", "/reports/daily.csv"):
                from datetime import date

                query = event.get("queryStringParameters") or {}
                report_date = query.get("date") or datetime.now(
                    timezone.utc
                ).date().isoformat()

                try:
                    date.fromisoformat(report_date)
                except (TypeError, ValueError):
                    return response(
                        400,
                        {"error": "Invalid date. Use YYYY-MM-DD."}
                    )

                report = build_daily_report(report_date)

                if path == "/reports/daily.csv":
                    return csv_response(daily_report_csv(report))

                return response(200, report)

            if path == "/fridges":
                items = scan_records(fridges)
                items.sort(key=lambda x: x.get("fridgeId", ""))
                return response(200, {"items": items, "count": len(items)})

            if path == "/readings":
                items = scan_records(readings)
                items.sort(
                    key=lambda x: x.get("timestamp", ""),
                    reverse=True
                )
                items = items[:100]
                return response(200, {"items": items, "count": len(items)})

            if path == "/incidents":
                items = scan_records(incidents)
                items.sort(
                    key=lambda x: x.get("createdAt", ""),
                    reverse=True
                )
                return response(200, {"items": items, "count": len(items)})

            return response(404, {"error": "GET endpoint not found", "path": path})


        # Incident acknowledgement and manual resolution endpoints.
        if http_method == "POST":
            path = event.get("rawPath") or event.get("path", "")
            parts = path.strip("/").split("/")

            if len(parts) == 3 and parts[0] == "incidents":
                from urllib.parse import unquote
                incident_id = unquote(parts[1])
                action = parts[2]

                if action not in ("acknowledge", "resolve"):
                    return response(404, {"error": "Unknown incident action"})

                body = event.get("body")
                if isinstance(body, str):
                    action_payload = json.loads(body) if body else {}
                elif isinstance(body, dict):
                    action_payload = body
                else:
                    action_payload = {}

                actor = str(action_payload.get("actor", "dashboard"))[:100]
                now_text = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

                existing = incidents.get_item(
                    Key={"incidentId": incident_id},
                    ConsistentRead=True
                ).get("Item")

                if not existing:
                    return response(404, {"error": "Incident not found"})

                current_status = existing.get("status", "OPEN")

                if action == "acknowledge":
                    if current_status == "RESOLVED":
                        return response(409, {"error": "Resolved incidents cannot be acknowledged"})

                    if current_status == "ACKNOWLEDGED":
                        return response(200, {
                            "message": "Incident already acknowledged",
                            "incident": existing
                        })

                    update = incidents.update_item(
                        Key={"incidentId": incident_id},
                        UpdateExpression="SET #s = :status, acknowledgedAt = :time, acknowledgedBy = :actor",
                        ConditionExpression="#s = :open",
                        ExpressionAttributeNames={"#s": "status"},
                        ExpressionAttributeValues={
                            ":status": "ACKNOWLEDGED",
                            ":time": now_text,
                            ":actor": actor,
                            ":open": "OPEN"
                        },
                        ReturnValues="ALL_NEW"
                    )

                else:
                    if current_status == "RESOLVED":
                        return response(200, {
                            "message": "Incident already resolved",
                            "incident": existing
                        })

                    update = incidents.update_item(
                        Key={"incidentId": incident_id},
                        UpdateExpression="SET #s = :status, resolvedAt = :time, resolvedBy = :actor",
                        ConditionExpression="#s IN (:open, :ack)",
                        ExpressionAttributeNames={"#s": "status"},
                        ExpressionAttributeValues={
                            ":status": "RESOLVED",
                            ":time": now_text,
                            ":actor": actor,
                            ":open": "OPEN",
                            ":ack": "ACKNOWLEDGED"
                        },
                        ReturnValues="ALL_NEW"
                    )

                return response(200, {
                    "message": f"Incident {action}d successfully",
                    "incident": update.get("Attributes", {})
                })

        # Incident actions are enabled.
        INCIDENT_ACTIONS_ENABLED = True

        # Accept API Gateway requests and direct Lambda test events.
        if "body" in event and isinstance(event["body"], str):
            payload = json.loads(event["body"])
        elif "body" in event and isinstance(event["body"], dict):
            payload = event["body"]
        else:
            payload = event

        fridge_id = str(payload["fridgeId"]).strip()
        temperature = float(payload["temperature"])
        timestamp = parse_timestamp(payload.get("timestamp"))

        if not fridge_id:
            return response(400, {"error": "fridgeId is required"})

        if not (-50 <= temperature <= 100):
            return response(400, {"error": "Temperature is outside accepted sensor limits"})

        timestamp_text = timestamp.isoformat().replace("+00:00", "Z")
        now_epoch = int(timestamp.timestamp())
        ttl_epoch = int((timestamp + timedelta(days=READING_TTL_DAYS)).timestamp())

        # Store every reading for historical monitoring.
        readings.put_item(Item={
            "fridgeId": fridge_id,
            "timestamp": timestamp_text,
            "temperature": Decimal(str(temperature)),
            "ttlEpoch": ttl_epoch
        })

        # Load the most recently recorded state.
        result = fridges.get_item(
            Key={"fridgeId": fridge_id},
            ConsistentRead=True
        )
        previous = result.get("Item", {})

        safe = MIN_TEMP <= temperature <= MAX_TEMP
        old_breach_start = previous.get("breachStartTime")
        old_incident_id = previous.get("incidentId")

        incident_created = False
        alert_sent = False
        incident_id = old_incident_id
        breach_start = old_breach_start

        if safe:
            status = "HEALTHY"

            # Close an active incident when safe readings resume.
            if old_incident_id:
                active = incidents.get_item(
                    Key={"incidentId": old_incident_id},
                    ConsistentRead=True
                ).get("Item")

                if active and active.get("status") in ("OPEN", "ACKNOWLEDGED"):
                    incidents.update_item(
                        Key={"incidentId": old_incident_id},
                        UpdateExpression=(
                            "SET #s = :resolved, resolvedAt = :time, "
                            "resolvedBy = :actor"
                        ),
                        ConditionExpression="#s IN (:open, :ack)",
                        ExpressionAttributeNames={"#s": "status"},
                        ExpressionAttributeValues={
                            ":resolved": "RESOLVED",
                            ":time": timestamp_text,
                            ":actor": "automatic-recovery",
                            ":open": "OPEN",
                            ":ack": "ACKNOWLEDGED"
                        }
                    )

            incident_id = None
            breach_start = None

        else:
            breach_start = old_breach_start or timestamp_text
            start_dt = parse_timestamp(breach_start)
            elapsed = (timestamp - start_dt).total_seconds()

            if elapsed >= BREACH_SECONDS:
                status = "BREACH"

                if not old_incident_id:
                    incident_id = (
                        f"{fridge_id}#"
                        f"{timestamp.strftime('%Y%m%dT%H%M%S')}"
                    )

                    incident_item = {
                        "incidentId": incident_id,
                        "fridgeId": fridge_id,
                        "severity": "CRITICAL",
                        "status": "OPEN",
                        "createdAt": timestamp_text,
                        "startedAt": breach_start,
                        "temperature": Decimal(str(temperature)),
                        "description": (
                            f"Temperature has been outside the safe range "
                            f"of {MIN_TEMP}°C to {MAX_TEMP}°C for at least "
                            f"{BREACH_SECONDS // 60} minutes."
                        )
                    }

                    try:
                        incidents.put_item(
                            Item=incident_item,
                            ConditionExpression="attribute_not_exists(incidentId)"
                        )
                        incident_created = True
                    except ClientError as exc:
                        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                            raise

                    # Publish once for the new incident; persist marker first.
                    if incident_created and SNS_TOPIC_ARN:
                        try:
                            incidents.update_item(
                                Key={"incidentId": incident_id},
                                UpdateExpression="SET alertSentAt = :time",
                                ConditionExpression="attribute_not_exists(alertSentAt)",
                                ExpressionAttributeValues={":time": timestamp_text}
                            )
                            sns.publish(
                                TopicArn=SNS_TOPIC_ARN,
                                Subject=f"ColdPulse BREACH: {fridge_id}",
                                Message=(
                                    f"Fridge {fridge_id} is at {temperature}°C. "
                                    f"Safe range: {MIN_TEMP}°C–{MAX_TEMP}°C. "
                                    f"Breach start: {breach_start}."
                                )
                            )
                            alert_sent = True
                        except Exception:
                            incidents.update_item(
                                Key={"incidentId": incident_id},
                                UpdateExpression="REMOVE alertSentAt"
                            )
                            raise
            else:
                status = "SPIKE_SUSPECT"

        fridge_item = {
            "fridgeId": fridge_id,
            "currentTemperature": Decimal(str(temperature)),
            "lastReadingTime": timestamp_text,
            "lastSeen": timestamp_text,
            "status": status,
            "breachStartTime": breach_start,
            "incidentId": incident_id,
            "updatedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }

        fridges.put_item(Item=fridge_item)

        return response(200, {
            "message": "Reading received",
            "fridgeId": fridge_id,
            "temperature": temperature,
            "status": status,
            "incidentId": incident_id,
            "incidentCreated": incident_created,
            "alertSent": alert_sent
        })

    except KeyError as exc:
        return response(400, {"error": f"Missing required field: {exc.args[0]}"})
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        return response(400, {"error": f"Invalid request: {str(exc)}"})
    except Exception as exc:
        print(f"ColdPulse handler error: {exc}")
        return response(500, {"error": "Internal server error"})

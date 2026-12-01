# ColdPulse — API Reference

## 1. Base URL

The current deployed HTTP API base URL is:

```
https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com
```

The current dashboard is served at https://d1zyvt9b5zjxe.cloudfront.net. These are environment-specific values. If API Gateway or CloudFront is recreated, update the frontend configuration and this document.

## 2. Implemented routes

| Method | Route | Purpose |
|---|---|---|
| POST | `/` | Ingest a temperature reading |
| GET | `/fridges` | Retrieve latest fridge state |
| GET | `/readings` | Retrieve recent/historical readings |
| GET | `/incidents` | Retrieve incident records |
| POST | `/incidents/{id}/acknowledge` | Acknowledge an incident |
| POST | `/incidents/{id}/resolve` | Resolve an incident |
| GET | `/reports/daily` | Retrieve daily summary as JSON |
| GET | `/reports/daily.csv` | Retrieve daily summary as CSV |
| OPTIONS | API routes | CORS preflight support |

**Route naming note:** The initial proposal described `POST /readings`. The current deployed API implementation uses `POST /` for ingestion.

## 3. Ingest a reading

### Request

```http
POST /
Content-Type: application/json
```

Example body:

```json
{
  "fridgeId": "FRIDGE-DASH-001",
  "temperature": 4.6,
  "timestamp": "2026-12-01T10:15:00Z"
}
```

The handler accepts sensor values between -50°C and 100°C. The operational safe band used for status evaluation is 2°C through 8°C.

### Behaviour

- A reading is stored in `ColdPulse_Readings`.
- Latest fridge state is updated in `ColdPulse_FridgeState`.
- Readings within 2–8°C are considered in range.
- An out-of-range reading can produce `SPIKE_SUSPECT` while the sustained duration is being evaluated.
- A subsequent out-of-range reading that confirms at least five minutes of excursion can change the status to `BREACH`, create an incident, and attempt an SNS alert.
- A safe reading can restore the fridge status and automatically resolve an active incident.

## 4. List fridges

```http
GET /fridges
```

Returns latest known fridge state records, including current temperature, last-seen time, and status. A fridge state record is created when the ingestion API receives a reading with a new `fridgeId`; there is no separate fridge-registration endpoint in the current implementation.

## 5. List readings

```http
GET /readings
```

Returns recent reading history used by the dashboard and reports. The application currently bounds scan-based data retrieval to a maximum of 500 records.

## 6. List incidents

```http
GET /incidents
```

Returns incident records and their lifecycle statuses (OPEN, ACKNOWLEDGED, RESOLVED).

## 7. Acknowledge an incident

```http
POST /incidents/{id}/acknowledge
Content-Type: application/json
```

The route changes an incident to ACKNOWLEDGED and records acknowledgement metadata. The dashboard sends an actor field identifying the dashboard action.

## 8. Resolve an incident

```http
POST /incidents/{id}/resolve
Content-Type: application/json
```

The route marks an incident RESOLVED and records resolution metadata. Recovery logic in the ingestion path can also automatically resolve an active incident when safe readings return.

## 9. Daily report (JSON)

```http
GET /reports/daily
GET /reports/daily?date=2026-12-01
```

The optional `date` query parameter selects the report date in `YYYY-MM-DD` format. Without it, the API uses the current UTC date.

Fields in the current report format include:

- `reportDate`
- `timezone`
- `totalFridges`
- `totalReadings`
- `safeReadings`
- `outOfRangeReadings`
- `overallCompliancePercentage`
- `incidentCount`
- `fridges`: per-fridge minimum/maximum temperature, reading counts, and compliance information
- `incidents`: incidents recorded for the selected date

The compliance percentage is based on the number of in-range readings divided by the total readings counted. It is **not** a time-weighted safe-storage percentage.

## 10. Daily report (CSV)

```http
GET /reports/daily.csv
GET /reports/daily.csv?date=2026-12-01
```

Returns a CSV representation of the daily summary for spreadsheet use.

## 11. CORS and access considerations

The deployed API currently responds with CORS headers allowing wildcard origin (`*`) and the methods GET, POST, and OPTIONS. This is convenient for the academic dashboard but does not authenticate callers. CORS must not be treated as an access-control or authorization mechanism.

Before a broader deployment:
- Restrict allowed origins to the actual dashboard domain.
- Add an appropriate authentication/authorization mechanism if the API is not intended to be publicly writable.
- Validate payload shape and timestamps consistently.
- Avoid exposing internal error details in production responses.

## 12. Known API/report limitations

- Scan-based report retrieval is bounded to 500 records in the current implementation. A larger dataset may require pagination, query-based access patterns, or pre-aggregation.
- The daily report is generated on request; a separate daily scheduled report generator has not been verified.
- Safe-time percentage, MKT, and longest-breach metrics described in the proposal are not currently part of the report output.
- This reference documents the current route set recorded during deployment. Keep it synchronized with the Lambda source when that source changes.

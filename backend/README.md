# Backend

- `lambda_function.py` is the API Gateway/Lambda handler for reading ingestion, fridge/readings/incidents retrieval, incident acknowledgement/resolution, and daily JSON/CSV reporting.
- `watchdog.py` is the scheduled Lambda for stale-fridge detection and unresolved-incident escalation.
- The ZIP files are the deployment packages referenced by the Terraform configuration.

Both functions use environment variables for table/topic names. The deployed runtime region in this project is `us-east-1`.

For local syntax checks:

```bash
python -m py_compile lambda_function.py watchdog.py
```

Do not commit Lambda environment files, AWS credentials, or Terraform state.

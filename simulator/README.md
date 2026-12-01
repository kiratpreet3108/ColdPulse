# Simulator

Run the sensor simulator against the deployed API:

```bash
python simulator.py --scenario normal --fridge FRIDGE-DEMO-001
python simulator.py --scenario breach --fridge FRIDGE-DEMO-001
python simulator.py --scenario recovery --fridge FRIDGE-DEMO-001
python simulator.py --scenario demo --fridge FRIDGE-DEMO-001
```

The default API URL is the one recorded for the current deployment. Override it using `COLDPULSE_API_URL` if the API Gateway endpoint changes.

The breach/demo scenarios submit timestamped sample readings; use them only against a test fridge ID.

# ColdPulse Dashboard

React 19 + Vite frontend for the ColdPulse vaccine cold-chain monitoring prototype.

## Development

```bash
npm install
npm run dev
```

## Production build

```bash
npm run build
```

Vite writes the static production build to `dist/`. The built files are hosted in a private S3 bucket and delivered through CloudFront in the deployed AWS environment.

## API endpoint

The current deployment endpoint is configured in `src/App.jsx`. Update `API_URL` there if the API Gateway endpoint changes, then rebuild and redeploy the dashboard.

The dashboard currently displays fridge status, temperature history, recent readings, incidents, and daily JSON/CSV report data. See the root project README and `docs/` for the overall architecture and known limitations.

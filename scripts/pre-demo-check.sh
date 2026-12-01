#!/usr/bin/env bash
set -euo pipefail

EXPECTED_ACCOUNT_ID="891377315656"
REGION="us-east-1"
API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com"
BUCKET="coldpulse-dashboard-891377315656"
DISTRIBUTION_ID="E2T5765J1O7L63"
DASHBOARD_URL="https://d1zyvt9b5zjxe.cloudfront.net"

echo "=== ColdPulse pre-demo check ==="
echo

ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
echo "AWS account: ${ACCOUNT_ID}"

if [[ "${ACCOUNT_ID}" != "${EXPECTED_ACCOUNT_ID}" ]]; then
  echo "STOP: Expected account ${EXPECTED_ACCOUNT_ID}, but current account is ${ACCOUNT_ID}."
  echo "Do not deploy or apply Terraform until the account/resources are checked."
  exit 2
fi

echo
echo "=== DynamoDB tables ==="
aws dynamodb list-tables --region "${REGION}" \
  --query "TableNames[?starts_with(@, 'ColdPulse_')]" --output table

echo
echo "=== Lambda functions ==="
for NAME in ColdPulse-Temperature-Ingestion ColdPulse-Stale-Watchdog; do
  aws lambda get-function-configuration --region "${REGION}" \
    --function-name "${NAME}" \
    --query '[FunctionName,State,LastUpdateStatus]' --output table
done

echo
echo "=== API Gateway ==="
aws apigatewayv2 get-apis --region "${REGION}" \
  --query "Items[?Name=='ColdPulse-API'].[Name,ApiId,ApiEndpoint]" --output table

echo
echo "=== S3 dashboard bucket ==="
aws s3api head-bucket --bucket "${BUCKET}"
echo "Bucket exists and is accessible."

echo
echo "=== CloudFront distribution ==="
aws cloudfront get-distribution --id "${DISTRIBUTION_ID}" \
  --query 'Distribution.[Status,DistributionConfig.Enabled]' --output table

echo
echo "=== API read-only smoke check ==="
for PATH_NAME in fridges readings incidents reports/daily; do
  CODE="$(curl -sS -o /dev/null -w '%{http_code}' "${API_URL}/${PATH_NAME}")"
  printf '%-18s HTTP %s\n' "/${PATH_NAME}" "${CODE}"
  if [[ "${CODE}" != "200" ]]; then
    echo "WARNING: API endpoint /${PATH_NAME} did not return HTTP 200."
  fi
done

echo
echo "=== Dashboard URL ==="
echo "${DASHBOARD_URL}"
echo "Open this URL in your browser. No rebuild or Terraform apply is needed for the normal demo."

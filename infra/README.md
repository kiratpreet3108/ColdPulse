# Terraform infrastructure

Terraform configuration for the ColdPulse AWS resources.

## Prerequisites

- Terraform >= 1.5
- AWS CLI credentials for the target account/role
- AWS region `us-east-1`
- An existing private S3 dashboard bucket

## Plan

The dashboard bucket is intentionally treated as an existing, separately managed resource. Supply its name as a variable:

```bash
terraform init
terraform plan -var="dashboard_bucket_name=<your-private-dashboard-bucket>"
```

Review the plan before applying. The original AWS Academy deployment had some resources managed outside Terraform; inspect the existing state and live AWS resources before importing, replacing, or applying changes.

Do not commit `terraform.tfstate`, `.terraform/`, credentials, or environment-specific secrets.

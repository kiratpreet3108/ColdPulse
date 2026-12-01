# Terraform infrastructure

Terraform configuration for deploying the ColdPulse AWS resources in the current AWS Academy lab account.

## Prerequisites

- Terraform >= 1.5
- AWS CLI credentials for the target AWS Academy account/role
- AWS region `us-east-1`
- The lab role `LabRole` must exist and have permissions required by the resources and Lambda functions.

## Before deployment

The default dashboard bucket is `coldpulse-dashboard-891377315656`. S3 bucket names are globally unique. If this name is unavailable, override it with another unique name.

Review the AWS account first:

```bash
aws sts get-caller-identity
aws iam get-role --role-name LabRole
```

Then from this directory:

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan
```

Inspect the plan carefully. CloudFront distribution creation and propagation can take several minutes. Do not apply a plan that unexpectedly replaces or deletes resources.

Only after a reviewed plan:

```bash
terraform apply
```

After apply, the bucket and CloudFront distribution exist, but the dashboard files still need to be built and uploaded (see the root README / deployment guide). The bucket is private and grants CloudFront read access using OAC.

## Important

- Terraform state is local in this setup. Keep it backed up privately and never commit it.
- Do not run `terraform destroy` as a routine lab shutdown step.
- Do not commit AWS credentials, session tokens, `.terraform/`, or Terraform state.
- If AWS Academy resets/replaces the account, inspect live resources and state before continuing.

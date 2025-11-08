# Pricing API Setup Guide

## Issue: Pricing Not Working

If you're seeing "Unable to fetch real-time pricing" errors, it's likely because AWS credentials are not configured.

## Root Cause

The AWS Price List API requires AWS credentials (even though the pricing data is public). The `boto3` library needs credentials to make API calls.

## Solution: Configure AWS Credentials

You have three options to configure AWS credentials:

### Option 1: Environment Variables (Recommended for Development)

```bash
export AWS_ACCESS_KEY_ID=your_access_key_id
export AWS_SECRET_ACCESS_KEY=your_secret_access_key
export AWS_DEFAULT_REGION=us-east-1
```

### Option 2: AWS Credentials File

Create `~/.aws/credentials`:

```ini
[default]
aws_access_key_id = your_access_key_id
aws_secret_access_key = your_secret_access_key
```

And `~/.aws/config`:

```ini
[default]
region = us-east-1
```

### Option 3: Use AWS CLI

```bash
aws configure
```

This will prompt you for:
- AWS Access Key ID
- AWS Secret Access Key
- Default region (use `us-east-1` for pricing API)
- Default output format (json is fine)

## Getting AWS Credentials

1. **Create a free AWS account** at https://aws.amazon.com/
2. **Create an IAM user** with programmatic access:
   - Go to IAM → Users → Create User
   - Enable "Programmatic access"
   - Attach policy: `ReadOnlyAccess` (or create a custom policy with `pricing:GetProducts` permission)
   - Save the Access Key ID and Secret Access Key

## Verify Setup

After configuring credentials, restart your application and test:

```python
from cloud_advisor.services.aws_pricing_service import AWSPricingService

service = AWSPricingService()
if service.pricing_client:
    print("✓ AWS Pricing Service is ready!")
    # Test a pricing call
    result = service.get_fargate_pricing(1.0, 2.0, 'us-east-1')
    if result:
        print(f"✓ Pricing works! Example: ${result['price_per_hour']:.4f}/hour")
else:
    print("✗ AWS Pricing Service not initialized - check credentials")
```

## Azure Pricing

Azure pricing uses the public Retail Prices API and **does not require credentials**. It should work out of the box.

## Current Status

- ✅ `boto3` installed
- ✅ AWS Pricing Service code ready
- ⚠️ AWS credentials need to be configured
- ✅ Azure Pricing Service working (no credentials needed)

## Notes

- AWS Price List API is public data, but AWS requires authentication for API access
- You can use any AWS account (even a free tier account)
- The credentials only need read-only access to the pricing API
- Azure Retail Prices API is completely public and requires no authentication


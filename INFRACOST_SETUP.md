# Infracost Cloud Pricing API Integration

This project integrates [Infracost's Cloud Pricing API](https://www.infracost.io/docs/supported_resources/cloud_pricing_api/) to provide real-time pricing for AWS, Azure, and GCP services.

## Overview

The Infracost Cloud Pricing API provides access to over **3 million prices** from AWS, Azure, and GCP, updated weekly. This integration enables the Cloud Advisor to provide accurate, real-time pricing instead of estimated costs.

## Benefits

- **Real-time pricing**: Get current prices directly from cloud vendor APIs
- **All three clouds**: AWS, Azure, and GCP pricing in one API
- **Accurate costs**: No more outdated estimates
- **Automatic fallback**: If Infracost API is unavailable, falls back to estimated pricing

## Setup

### 1. Get Your Infracost API Key

1. Download Infracost CLI:
   ```bash
   brew install infracost
   # or
   curl -fsSL https://raw.githubusercontent.com/infracost/infracost/master/scripts/install.sh | sh
   ```

2. Login to get your API key:
   ```bash
   infracost auth login
   ```

3. Your API key will be saved. You can also find it in:
   - macOS/Linux: `~/.config/infracost/credentials.yml`
   - Windows: `%APPDATA%\infracost\credentials.yml`

### 2. Add API Key to Environment Variables

Add your Infracost API key to your `.env` file:

```bash
# .env file
INFRACOST_API_KEY=your_api_key_here
```

Or export it directly:

```bash
export INFRACOST_API_KEY=your_api_key_here
```

### 3. Verify Setup

The system will automatically:
- Use Infracost API if `INFRACOST_API_KEY` is set
- Fall back to estimated pricing if API key is missing or API is unavailable
- Log pricing source in responses (e.g., "Infracost API (real-time)" vs "Estimated (static rates)")

## How It Works

### Pricing Flow

1. **Primary**: Try to fetch real-time pricing from Infracost API
2. **Fallback**: If Infracost API fails or is unavailable, use estimated pricing
3. **Transparency**: Each pricing response includes a `pricing_source` field indicating the source

### Supported Services

Currently integrated for:
- **AWS ECS Fargate**: Container hosting costs
- **GCP Cloud Run**: Container hosting costs
- **Azure Container Apps**: Already uses Azure Retail Prices API (separate integration)

### Example Usage

When the agent calculates costs, it will:

1. Check if `INFRACOST_API_KEY` is set
2. Query Infracost API for real-time pricing
3. Use the returned prices to calculate costs
4. If API fails, fall back to estimated pricing

## API Rate Limits

Infracost API has rate limits. The integration includes:
- Automatic retry logic
- Graceful fallback to estimates
- Error logging for debugging

## Troubleshooting

### API Key Not Working

1. Verify your API key is correct:
   ```bash
   infracost auth login
   ```

2. Check if the key is set in your environment:
   ```bash
   echo $INFRACOST_API_KEY
   ```

3. Test the API directly:
   ```bash
   curl https://pricing.api.infracost.io/graphql \
     -X POST \
     -H 'X-Api-Key: YOUR_API_KEY' \
     -H 'Content-Type: application/json' \
     --data '{"query": "{ products(filter: {vendorName: \"aws\", service: \"AmazonEC2\", productFamily: \"Compute Instance\", region: \"us-east-1\", attributeFilters: [{key: \"instanceType\", value: \"m3.large\"}]}) { prices(filter: {purchaseOption: \"on_demand\"}) { USD } } }"}'
   ```

### Fallback to Estimates

If you see `"pricing_source": "Estimated (static rates)"` in responses, it means:
- Infracost API key is not set, OR
- Infracost API is unavailable, OR
- There was an error querying Infracost API

Check the logs for specific error messages.

## Next Steps

To extend Infracost integration to more services:

1. Add methods to `cloud_advisor/infracost_client.py` for new services
2. Update pricing tools in `cloud_advisor/pricing_tools.py` to use the new methods
3. Add fallback logic for each new service

## References

- [Infracost Cloud Pricing API Documentation](https://www.infracost.io/docs/supported_resources/cloud_pricing_api/)
- [Infracost GitHub](https://github.com/infracost/infracost)
- [Infracost API Endpoint](https://pricing.api.infracost.io/graphql)


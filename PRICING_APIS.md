# Pricing APIs and Accuracy

This document explains the pricing data sources and accuracy for the Cloud Advisor system.

## Current Pricing Implementation

### Azure Pricing
- **Source**: Azure Retail Prices API (Real-time)
- **API Endpoint**: `https://prices.azure.com/api/retail/prices`
- **Status**: ✅ Real-time pricing available
- **Accuracy**: High - uses official Azure pricing API
- **Coverage**: All Azure services
- **Note**: The API is publicly accessible and doesn't require authentication for read-only pricing queries

### AWS Pricing
- **Source**: Estimated pricing based on publicly available rates
- **API**: Not currently using AWS Price List API
- **Status**: ⚠️ Estimated pricing (not real-time)
- **Accuracy**: Medium - based on publicly available pricing information
- **Coverage**: Major services (ECS Fargate, RDS, ALB, S3)
- **Note**: AWS pricing is calculated using fixed rates from AWS documentation:
  - ECS Fargate: $0.04048/vCPU-hour, $0.004445/GB-hour
  - These rates are from us-east-1 and may vary by region

### GCP Pricing
- **Source**: Estimated pricing based on publicly available rates
- **API**: Not currently using GCP Cloud Billing Catalog API
- **Status**: ⚠️ Estimated pricing (not real-time)
- **Accuracy**: Medium - based on publicly available pricing information
- **Coverage**: Major services (Cloud Run, Cloud SQL, Load Balancing)
- **Note**: GCP pricing is calculated using fixed rates:
  - Cloud Run: $0.00002400/vCPU-second, $0.00000250/GB-second
  - These rates are from us-central1 and may vary by region

## Cost Calculation Accuracy

### Container Services
- **Azure Container Apps**: Uses real-time API pricing
- **AWS ECS Fargate**: Estimated from fixed hourly rates
- **GCP Cloud Run**: Estimated from fixed per-second rates
- **Accuracy**: ±5-10% for estimates, exact for Azure

### Database Services
- All providers use estimated pricing based on:
  - Instance size (small/medium/large)
  - Storage size
  - High availability multiplier (1.5x)
  - Compliance multiplier (1.2-1.3x for SOC2/HIPAA)
- **Accuracy**: ±10-15% - these are estimates

### Load Balancers
- All providers use estimated pricing
- Based on base cost + data transfer costs
- **Accuracy**: ±10% - estimates

### ML Services
- All providers use estimated pricing
- Based on base compute costs + per-request costs
- **Accuracy**: ±15-20% - estimates

## Improving Accuracy

### Option 1: Integrate AWS Price List API
```python
# AWS Price List API
# Requires AWS credentials or can use public pricing
# More complex but provides real-time pricing
```

### Option 2: Integrate GCP Cloud Billing Catalog API
```python
# GCP Cloud Billing Catalog API
# Requires GCP credentials
# Provides real-time pricing for all services
```

### Option 3: Use Third-Party Pricing Services
- Cloudability
- CloudHealth
- CloudCheckr
- These provide unified pricing across all clouds

## Recommendations

1. **For Azure**: Current implementation is accurate (real-time API)
2. **For AWS/GCP**: Consider integrating their pricing APIs for production use
3. **For Estimates**: Current accuracy (±10-15%) is acceptable for planning but should be clearly communicated to users
4. **Add Disclaimer**: Always show users that AWS/GCP pricing is estimated

## Current Implementation Status

✅ **Azure**: Real-time pricing via API
⚠️ **AWS**: Estimated pricing (needs API integration)
⚠️ **GCP**: Estimated pricing (needs API integration)

## Next Steps

1. Integrate AWS Price List API
2. Integrate GCP Cloud Billing Catalog API
3. Add pricing accuracy indicators in UI
4. Add disclaimer for estimated vs. real-time pricing
5. Consider caching pricing data to reduce API calls


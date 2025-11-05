# Quick Start Guide

## Get Started in 3 Steps

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Set Environment Variables
Create a `.env` file with your Azure OpenAI credentials:
```env
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_ENDPOINT=your_endpoint_here
AZURE_OPENAI_API_VERSION=2025-01-01-preview
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4.1-mini
ENABLE_SMART_ALERTS=true
```

### Step 3: Run the Server
```bash
python main.py
```

Server starts at: http://localhost:8000

## Test the Cloud Advisor

### Option 1: Browser
1. Open http://localhost:8000/docs
2. Try the `/cloud-advisor` endpoint
3. Send: `{"message": "I have 3 microservices with 1000 req/sec", "thread_id": "test1"}`

### Option 2: Python Script
```bash
python test_cloud_advisor.py
```

### Option 3: PowerShell
```powershell
$body = @{
    message = "I have 3 microservices: auth, payment, notifications. Expected 1000 req/sec."
    thread_id = "project1"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/cloud-advisor" -Method Post -Body $body -ContentType "application/json"
```

## Example Conversation Flow

**Message 1:**
```json
{
  "message": "I have 3 microservices with 1000 requests/sec",
  "thread_id": "my-project"
}
```

**Response:** Agent asks follow-up questions about budget, database, region...

**Message 2:**
```json
{
  "message": "Budget is $500/month, PostgreSQL 50GB, US region",
  "thread_id": "my-project"
}
```

**Response:** Agent provides:
- Specific service recommendations
- Cost comparison (Azure/AWS/GCP)
- Reasoning for each choice
- Total cost estimates

## Key Features

✅ **Maintains Context**: Use same `thread_id` to continue conversation  
✅ **Real Pricing**: Integrates with cloud pricing APIs  
✅ **Smart Questions**: Asks only what it needs to know  
✅ **Detailed Recommendations**: Specific services with costs and reasoning  

## Endpoints Summary

| Endpoint | Purpose |
|----------|---------|
| `POST /chat` | General AI chat |
| `POST /cloud-advisor` | Cloud recommendations |
| `POST /cloud-advisor/reset` | Clear conversation |
| `GET /health` | Check server status |

## Tips

1. **Use descriptive thread_ids**: `user-123-project-a` instead of `default`
2. **Provide details upfront**: More info = better recommendations
3. **Ask follow-ups**: "What about auto-scaling?" or "Compare with serverless"
4. **Check docs**: Visit `/docs` for interactive API testing

## Next Steps

- Read `cloud_advisor/README.md` for architecture details
- Customize pricing in `cloud_advisor/pricing_tools.py`
- Add more agents following the same pattern
- Deploy to production with persistent session storage

Happy building! 🚀


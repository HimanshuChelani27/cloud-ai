# Cloud Advisor Agent

An intelligent LangGraph-based agent that helps you choose the right cloud services for your architecture.

## Features

- 🤖 **Conversational Interface**: Natural conversation to gather requirements
- 💰 **Cost Comparison**: Real-time pricing from Azure, AWS, and GCP
- 🏗️ **Architecture Recommendations**: Specific service recommendations per component
- 💬 **Session Management**: Maintains conversation context per thread
- 📊 **Detailed Analysis**: Explains why specific services are recommended

## How It Works

### 1. Information Gathering
The agent asks targeted questions about:
- Microservices (type, technology, count)
- Expected traffic/load
- Database requirements
- Budget constraints
- Geographic region
- High availability needs

### 2. Analysis
Using LangGraph state management, it tracks:
- User responses
- Extracted technical requirements
- Conversation history

### 3. Recommendations
Provides:
- Specific cloud services (Azure/AWS/GCP)
- Cost estimates per service
- Side-by-side pricing comparison
- Reasoning for each recommendation

## Architecture

```
cloud_advisor/
├── __init__.py          # Package exports
├── agent.py             # LangGraph agent implementation
├── models.py            # Pydantic data models
├── pricing_tools.py     # Cloud pricing API integrations
└── README.md            # This file
```

### Key Components

#### 1. `models.py`
Defines data structures:
- `MicroserviceInfo`: Details about each microservice
- `DatabaseInfo`: Database specifications
- `ProjectRequirements`: Complete project requirements
- `CloudRecommendation`: Service recommendations
- `AdvisorResponse`: Agent response format

#### 2. `pricing_tools.py`
Integrates with:
- **Azure Retail Prices API**: Real Azure pricing
- **AWS Pricing API**: AWS service costs
- **GCP Pricing**: GCP cost estimates

#### 3. `agent.py`
LangGraph implementation with:
- **State Management**: Tracks conversation and requirements
- **Multi-Node Workflow**: 
  - `analyze_input`: Extract info from messages
  - `ask_questions`: Generate follow-up questions
  - `generate_recommendations`: Create recommendations with pricing
- **Memory**: Uses `MemorySaver` for conversation context

## API Usage

### Endpoint: `/cloud-advisor`

**Request:**
```json
{
  "message": "I have 3 microservices with 1000 req/sec",
  "thread_id": "my-project-123"
}
```

**Response:**
```json
{
  "response": "Thanks for sharing! Could you tell me more about...",
  "status": "success",
  "thread_id": "my-project-123"
}
```

### Example Conversation

**User:** "I have 3 microservices: auth, payment, notifications. 1000 requests/sec."

**Agent:** "Great! Could you tell me:
1. What's your monthly budget?
2. What database are you using?"

**User:** "Budget is $500/month, using PostgreSQL with 50GB data."

**Agent:** "Perfect! Here are my recommendations:

### 1. Microservices
- **Azure:** Container Apps - $50/month
- **AWS:** ECS Fargate - $45/month  
- **GCP:** Cloud Run - $48/month

**Why:** Fully managed container service with auto-scaling

### 2. Database
- **Azure:** Database for PostgreSQL - $100/month
- **AWS:** RDS PostgreSQL - $95/month
- **GCP:** Cloud SQL - $98/month

**Total Cost:**
- Azure: $150/month
- AWS: $140/month ✅
- GCP: $146/month

**Recommendation:** AWS for best cost/performance ratio."

## Advanced Features

### Session Management

Each `thread_id` maintains separate conversation state:
```python
# User A's project
chat("My app needs...", thread_id="user-a")

# User B's project (separate context)
chat("I have 5 services...", thread_id="user-b")
```

### Reset Session

```bash
POST /cloud-advisor/reset?thread_id=my-project
```

## Pricing Data Sources

### Azure
- **Source:** Azure Retail Prices API
- **URL:** https://prices.azure.com/api/retail/prices
- **Auth:** None required
- **Coverage:** All Azure services

### AWS
- **Source:** AWS Price List API
- **Auth:** None for public pricing
- **Coverage:** Major services (EC2, RDS, etc.)

### GCP
- **Source:** Estimated pricing
- **Note:** Can be enhanced with Cloud Billing Catalog API

## Future Enhancements

- [ ] Architecture diagram generation (Mermaid/PlantUML)
- [ ] Migration path recommendations
- [ ] Cost optimization suggestions
- [ ] Multi-cloud deployment strategies
- [ ] Security and compliance recommendations
- [ ] Real-time pricing API integration
- [ ] Database size-based recommendations
- [ ] Auto-scaling configuration advice

## Development

To extend the agent:

### Add New Cloud Provider
1. Create pricing class in `pricing_tools.py`
2. Add to `CloudPricingService`
3. Update recommendation logic in `agent.py`

### Add New Service Type
1. Add service type to pricing estimation
2. Update recommendation generation
3. Add reasoning templates

### Enhance Information Gathering
1. Add fields to `ProjectRequirements` model
2. Update questioning logic in `_ask_questions`
3. Add extraction logic in `_analyze_input`

## Testing

Run the test script:
```bash
python test_cloud_advisor.py
```

Or use curl:
```bash
curl -X POST http://localhost:8000/cloud-advisor \
  -H "Content-Type: application/json" \
  -d '{"message": "I have 3 microservices", "thread_id": "test1"}'
```

## Troubleshooting

### "Connection Error"
- Ensure the FastAPI server is running
- Check if port 8000 is available

### "No recommendations generated"
- Provide more details about your infrastructure
- Specify at least: number of services, traffic, or budget

### "Session lost"
- Sessions are in-memory by default
- Use consistent `thread_id` across requests
- For production, use persistent storage (Redis/PostgreSQL)

## License

MIT License


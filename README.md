# LangGraph Multi-Agent System with FastAPI

A FastAPI-based multi-agent system powered by Azure OpenAI featuring:
1. **General Chat Agent** - For conversational interactions
2. **Cloud Advisor Agent** - For cloud architecture recommendations

## Features

- 🤖 Two specialized LangGraph agents with Azure OpenAI
- ☁️ Cloud architecture recommendations with real pricing
- 🚀 FastAPI REST API with automatic documentation
- 💬 Synchronous and streaming chat endpoints
- 🔒 Environment-based configuration
- 📊 Health check endpoints
- 💾 Conversation state management with thread support
- 💰 Real-time cloud pricing comparison (Azure/AWS/GCP)
- 🎯 Smart alerts functionality (configurable)

## Prerequisites

- Python 3.9 or higher
- Azure OpenAI API credentials
- pip package manager

## Installation

1. **Clone or navigate to the project directory:**
```bash
cd "C:\Users\HP\Desktop\cloud AI agent"
```

2. **Create a virtual environment (recommended):**
```bash
python -m venv venv
```

3. **Activate the virtual environment:**
```bash
# Windows
.\venv\Scripts\activate
```

4. **Install dependencies:**
```bash
pip install -r requirements.txt
```

5. **Create a `.env` file in the project root with your credentials:**
```env
AZURE_OPENAI_API_KEY=your_api_key_here
AZURE_OPENAI_ENDPOINT=your_endpoint_here
AZURE_OPENAI_API_VERSION=2025-01-01-preview
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4.1-mini
ENABLE_SMART_ALERTS=true
```

## Usage

### Starting the Server

Run the FastAPI server:
```bash
python main.py
```

Or use uvicorn directly:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The server will start at `http://localhost:8000`

### API Documentation

Once the server is running, visit:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## API Endpoints

### 1. Root Endpoint
```
GET /
```
Returns API status and basic information.

### 2. Health Check
```
GET /health
```
Returns health status of the service.

### 3. General Chat (Synchronous)
```
POST /chat
```

**Request Body:**
```json
{
  "message": "Hello, how are you?",
  "thread_id": "default"
}
```

**Response:**
```json
{
  "response": "I'm doing well, thank you for asking! How can I assist you today?",
  "status": "success",
  "thread_id": "default"
}
```

### 4. Chat (Streaming)
```
POST /chat/stream
```

**Request Body:**
```json
{
  "message": "Tell me a story",
  "thread_id": "default"
}
```

Returns a server-sent events (SSE) stream with the response.

### 5. Cloud Advisor Agent ⭐ NEW
```
POST /cloud-advisor
```

Get intelligent cloud architecture recommendations with pricing.

**Request Body:**
```json
{
  "message": "I have 3 microservices handling 1000 requests/sec with PostgreSQL database",
  "thread_id": "my-project-123"
}
```

**Response:**
```json
{
  "response": "## Cloud Architecture Recommendations\n\n...",
  "status": "success",
  "thread_id": "my-project-123"
}
```

**What it does:**
- Asks targeted questions about your infrastructure
- Provides service recommendations (Azure/AWS/GCP)
- Compares costs across cloud providers
- Explains reasoning for each recommendation
- Maintains conversation context per thread

### 6. Reset Cloud Advisor Session
```
POST /cloud-advisor/reset?thread_id=my-project
```

Resets a specific conversation thread.

## Example Usage with cURL

**Basic Chat:**
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"Hello, how are you?\", \"thread_id\": \"default\"}"
```

**Cloud Advisor:**
```bash
curl -X POST "http://localhost:8000/cloud-advisor" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"I have 3 microservices with 1000 req/sec\", \"thread_id\": \"project1\"}"
```

**Health Check:**
```bash
curl http://localhost:8000/health
```

## Example Usage with Python

**General Chat:**
```python
import requests

response = requests.post(
    "http://localhost:8000/chat",
    json={"message": "What is the capital of France?", "thread_id": "chat1"}
)
print(response.json())
```

**Cloud Advisor:**
```python
import requests

# Start conversation
response = requests.post(
    "http://localhost:8000/cloud-advisor",
    json={
        "message": "I have 3 microservices: auth, payment, and notifications. Expected traffic is 1000 requests/sec.",
        "thread_id": "my-project"
    }
)
print(response.json()["response"])

# Continue conversation
response = requests.post(
    "http://localhost:8000/cloud-advisor",
    json={
        "message": "My budget is $500/month and I need US region deployment.",
        "thread_id": "my-project"  # Same thread_id maintains context
    }
)
print(response.json()["response"])
```

**Or use the test script:**
```bash
python test_cloud_advisor.py
```

## Project Structure

```
cloud AI agent/
├── main.py                      # FastAPI application with all endpoints
├── agent.py                     # General chat LangGraph agent
├── cloud_advisor/               # Cloud Advisor Agent package
│   ├── __init__.py             # Package exports
│   ├── agent.py                # Cloud advisor LangGraph agent
│   ├── models.py               # Pydantic data models
│   ├── pricing_tools.py        # Cloud pricing API integrations
│   └── README.md               # Cloud advisor documentation
├── test_cloud_advisor.py       # Test script for cloud advisor
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (create this)
├── .env.example                # Example environment file
├── .gitignore                  # Git ignore rules
└── README.md                   # This file
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `AZURE_OPENAI_API_KEY` | Your Azure OpenAI API key | Yes |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL | Yes |
| `AZURE_OPENAI_API_VERSION` | API version | Yes |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Deployment/model name | Yes |
| `ENABLE_SMART_ALERTS` | Enable smart alerts logging | No (default: false) |

## Architecture

### Multi-Agent System
The application features two specialized agents:

1. **General Chat Agent** (`agent.py`)
   - General conversational AI
   - Powered by Azure OpenAI
   - Supports streaming responses

2. **Cloud Advisor Agent** (`cloud_advisor/`)
   - Specialized in cloud architecture recommendations
   - Gathers requirements through conversation
   - Provides cost comparisons (Azure/AWS/GCP)
   - Maintains conversation state per thread
   - Integrates with cloud pricing APIs

### Technology Stack
- **FastAPI**: Modern web framework for building APIs
- **LangGraph**: Framework for building stateful, multi-actor applications with LLMs
- **LangChain**: Integration with Azure OpenAI
- **Pydantic**: Data validation using Python type annotations
- **httpx**: Async HTTP client for pricing APIs

## Troubleshooting

### Issue: "Missing required environment variable"
**Solution:** Ensure your `.env` file exists and contains all required variables.

### Issue: "Connection error to Azure OpenAI"
**Solution:** Verify your endpoint URL and API key are correct.

### Issue: "ModuleNotFoundError"
**Solution:** Make sure you've installed all dependencies with `pip install -r requirements.txt`

## Development

To run in development mode with auto-reload:
```bash
uvicorn main:app --reload
```

## License

MIT License

## Support

For issues or questions, please check the FastAPI documentation at https://fastapi.tiangolo.com/


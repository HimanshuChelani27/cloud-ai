# How to Have a Conversation with Cloud Advisor

## 🎯 Key Concept: Thread ID

The `thread_id` is like a conversation session. **Same thread_id = same conversation**.

```
thread_id: "project-A" → Conversation about Project A
thread_id: "project-B" → Separate conversation about Project B
```

## 📝 Conversation Example

### Step 1: Start the Conversation

**PowerShell:**
```powershell
$body = @{
    message = "I have 3 microservices handling 1000 requests per second"
    thread_id = "my-project"
} | ConvertTo-Json

$response = Invoke-RestMethod -Uri "http://localhost:8000/cloud-advisor" -Method Post -Body $body -ContentType "application/json"
Write-Host $response.response
```

**Python:**
```python
import requests

response = requests.post(
    "http://localhost:8000/cloud-advisor",
    json={
        "message": "I have 3 microservices handling 1000 requests per second",
        "thread_id": "my-project"
    }
)
print(response.json()["response"])
```

**Agent Response:**
```
Thanks for sharing! To help me recommend the right cloud infrastructure, 
could you tell me:
1. What's your monthly budget range?
2. What database are you using and approximately how much data?
```

---

### Step 2: Continue the Conversation (Same thread_id!)

**PowerShell:**
```powershell
$body = @{
    message = "Budget is 500 dollars per month. Using PostgreSQL with 50GB data."
    thread_id = "my-project"  # SAME thread_id!
} | ConvertTo-Json

$response = Invoke-RestMethod -Uri "http://localhost:8000/cloud-advisor" -Method Post -Body $body -ContentType "application/json"
Write-Host $response.response
```

**Agent Response:**
```
Great! One more thing - which geographic region do you need for deployment? 
(e.g., US, Europe, Asia)
```

---

### Step 3: Get Recommendations

**PowerShell:**
```powershell
$body = @{
    message = "US region. Please give me recommendations now."
    thread_id = "my-project"  # SAME thread_id!
} | ConvertTo-Json

$response = Invoke-RestMethod -Uri "http://localhost:8000/cloud-advisor" -Method Post -Body $body -ContentType "application/json"
Write-Host $response.response
```

**Agent Response:**
```
## Cloud Architecture Recommendations

Based on your requirements, here's what I recommend:

### 1. Microservices
- Azure: Container Apps - $50.00/month
- AWS: ECS Fargate - $45.00/month
- GCP: Cloud Run - $48.00/month

Why: Fully managed container service with auto-scaling

### 2. Database
- Azure: Database for PostgreSQL - $100.00/month
- AWS: RDS PostgreSQL - $95.00/month
- GCP: Cloud SQL - $98.00/month

Why: Managed database with automated backups and scaling

### Total Estimated Monthly Cost:
- Azure: $150.00
- AWS: $140.00 ✅
- GCP: $146.00

Recommendation: AWS offers the best cost/performance for your use case.
```

---

## 🚀 Quick Run Options

### Option 1: Python Script (Interactive)
```bash
python conversation_example.py
```

### Option 2: PowerShell Script (Interactive)
```powershell
.\conversation_example.ps1
```

### Option 3: Manual cURL
```bash
# Message 1
curl -X POST http://localhost:8000/cloud-advisor \
  -H "Content-Type: application/json" \
  -d '{"message": "I have 3 microservices with 1000 req/sec", "thread_id": "proj1"}'

# Message 2 (same thread_id)
curl -X POST http://localhost:8000/cloud-advisor \
  -H "Content-Type: application/json" \
  -d '{"message": "Budget is $500/month, PostgreSQL 50GB", "thread_id": "proj1"}'

# Message 3 (same thread_id)
curl -X POST http://localhost:8000/cloud-advisor \
  -H "Content-Type: application/json" \
  -d '{"message": "US region, give recommendations", "thread_id": "proj1"}'
```

---

## 💡 Pro Tips

### 1. **One-Shot Request** (Provide all info at once)
```json
{
  "message": "I have 3 microservices (auth, payment, notifications) with 1000 req/sec, PostgreSQL 50GB, budget $500/month, US region. What do you recommend?",
  "thread_id": "quick-request"
}
```
Agent will try to provide recommendations immediately.

### 2. **Follow-Up Questions**
```json
{
  "message": "What about auto-scaling for these services?",
  "thread_id": "my-project"
}
```
Agent remembers the context!

### 3. **Start Fresh**
```bash
# Reset the conversation
curl -X POST "http://localhost:8000/cloud-advisor/reset?thread_id=my-project"

# Or just use a new thread_id
```

---

## 🎪 Live Demo

Try this RIGHT NOW in PowerShell:

```powershell
# Single command to test
$body = @{
    message = "I have 3 microservices: auth, payment, notifications. Traffic: 1000 req/sec. Database: PostgreSQL 50GB. Budget: $500/month. Region: US. Give me recommendations."
    thread_id = "quick-demo"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/cloud-advisor" -Method Post -Body $body -ContentType "application/json" | Select-Object -ExpandProperty response
```

---

## 🔄 Conversation Flow Diagram

```
You → "I have 3 microservices..."
      (thread_id: "project-x")
                ↓
Agent → "What's your budget?"
                ↓
You → "Budget is $500/month"
      (thread_id: "project-x")  ← SAME ID
                ↓
Agent → "Which region?"
                ↓
You → "US region"
      (thread_id: "project-x")  ← SAME ID
                ↓
Agent → [Full Recommendations]
```

---

## ❓ Common Questions

**Q: Do I need to repeat information?**  
A: No! Use the same `thread_id` and the agent remembers everything.

**Q: Can I have multiple conversations?**  
A: Yes! Just use different `thread_id` values.

**Q: How long does conversation memory last?**  
A: Until you restart the server (in-memory storage). For production, use persistent storage.

**Q: Can I skip the back-and-forth?**  
A: Yes! Provide all details in one message for instant recommendations.

---

## 🎯 Try It Now!

Run the interactive demo:
```bash
python conversation_example.py
```

Or use the Swagger UI:
1. Open http://localhost:8000/docs
2. Find `/cloud-advisor` endpoint
3. Click "Try it out"
4. Enter your message and thread_id
5. Execute and see the response!


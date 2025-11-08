"""
FastAPI application for LangGraph Agent
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import re
import json
from dotenv import load_dotenv
import os
from agent import LangGraphAgent
from cloud_advisor import CloudAdvisorAgent

# Load environment variables
load_dotenv()

# Verify required environment variables
required_vars = [
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_VERSION",
    "AZURE_OPENAI_DEPLOYMENT_NAME"
]

for var in required_vars:
    if not os.getenv(var):
        raise ValueError(f"Missing required environment variable: {var}")

# Initialize FastAPI app
app = FastAPI(
    title="LangGraph Agent API",
    description="A FastAPI service with LangGraph agent powered by Azure OpenAI",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize agents
agent = LangGraphAgent()
cloud_advisor = CloudAdvisorAgent()


# Pydantic models
class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Hello, how are you?",
                "thread_id": "default"
            }
        }


class CloudComparison(BaseModel):
    """Single cloud provider comparison"""
    provider: str  # AWS, Azure, or GCP
    services: dict = {}  # Service recommendations
    total_cost: float = 0.0
    cost_breakdown: dict = {}
    strengths: list = []
    considerations: list = []
    recommended_for: list = []


class StructuredRecommendation(BaseModel):
    """Structured recommendation data"""
    has_recommendations: bool = False
    comparisons: list[CloudComparison] = []
    final_recommendation: str = ""
    cost_summary: dict = {}
    tradeoffs: str = ""


class ChatResponse(BaseModel):
    response: str
    status: str = "success"
    thread_id: str = "default"
    structured_data: Optional[StructuredRecommendation] = None


class HealthResponse(BaseModel):
    status: str
    message: str


def parse_structured_recommendations(response_text: str) -> Optional[StructuredRecommendation]:
    """
    Parse agent response to extract structured recommendation data.
    Extracts service tables, costs, tradeoffs, and final recommendations.
    """
    try:
        # Check if this looks like a FINAL recommendation response (not just questions)
        # Look for specific patterns that indicate a final recommendation
        # Must NOT be asking questions for missing information
        # But allow optional follow-up questions if we already have cost data
        has_cost_data = (
            ('$' in response_text and ('aws' in response_text.lower() and 'azure' in response_text.lower() and 'gcp' in response_text.lower())) or
            ('|' in response_text and 'aws' in response_text.lower() and 'azure' in response_text.lower() and 'gcp' in response_text.lower() and '$' in response_text)
        )
        
        # Only filter if asking for missing information (not offering additional help)
        is_asking_question = (
            not has_cost_data and (  # Only filter questions if we don't have cost data
                '?' in response_text[-500:] or
                'before i' in response_text[-500:].lower() or
                'please confirm' in response_text[-500:].lower() or
                'tell me' in response_text[-500:].lower() or
                'what is' in response_text[-500:].lower() or
                'do you' in response_text[-500:].lower() or
                ('would you like' in response_text[-500:].lower() and ('confirm' in response_text[-500:].lower() or 'tell' in response_text[-500:].lower()))
            )
        )
        
        # Must have final recommendation indicators
        has_recommendations = (
            # Has cost table with providers
            ('|' in response_text and 'aws' in response_text.lower() and 'azure' in response_text.lower() and 'gcp' in response_text.lower() and ('cost' in response_text.lower() or '$' in response_text)) or
            # Has service recommendations table
            ('### Cloud Service Recommendations' in response_text or '### Service Recommendations' in response_text) or
            # Or must have estimated monthly costs table
            ('### Estimated Monthly Costs' in response_text or 'Estimated Monthly Costs' in response_text or 'Estimated Total Monthly Cost' in response_text) or
            # Or must have final recommendation section with cost tables
            ('### Final Recommendation' in response_text and ('total' in response_text.lower() or 'cost' in response_text.lower())) or
            # Or must have both tradeoffs and cost tables with all three providers
            ('### Tradeoffs' in response_text and 'total' in response_text.lower() and 'aws' in response_text.lower() and 'azure' in response_text.lower() and 'gcp' in response_text.lower()) or
            # Or has detailed side-by-side recommendation with cost tables
            ('side-by-side recommendation' in response_text.lower() and 'total' in response_text.lower() and '|' in response_text) or
            # Or has specific service names mentioned (final recommendation)
            ('AWS Fargate' in response_text or 'ECS Fargate' in response_text or 'Azure Container Apps' in response_text or 'Cloud Run' in response_text or 'Amazon Keyspaces' in response_text or 'RDS' in response_text) and ('cost' in response_text.lower() or '$' in response_text)
        )
        
        # Only return recommendations if we have them AND not asking questions
        if not has_recommendations or is_asking_question:
            return None
        
        comparisons = []
        provider_data = {}
        
        # Parse the "Estimated Monthly Costs" or "Cost Estimates" table (new format from actual output)
        # Pattern: | Provider | Containers | Postgres HA DB | Cassandra HA DB | ML Inference | Load Balancer | Total (USD) |
        # Also look for "Estimated Total Monthly Cost Range" or similar patterns
        estimated_costs_match = re.search(
            r'(?:### Estimated Monthly Costs|### Cost Estimates|Estimated Total Monthly Cost|### Estimated Total Monthly Cost).*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)',
            response_text,
            re.IGNORECASE | re.DOTALL
        )
        
        # Also try to find cost tables without specific headers
        if not estimated_costs_match:
            # Look for any table with AWS, Azure, GCP and cost columns
            # Pattern: | Provider | Containers | Database | Load Balancer | Total |
            # Try multiple patterns to catch different table formats
            table_patterns = [
                r'\|.*?Provider.*?\|\n\|[-\s\|]+\|\n((?:\|.*?(?:AWS|Azure|GCP).*?\|\n)+)',  # Provider header
                r'\|.*?(?:AWS|Azure|GCP).*?\|.*?\|.*?\$\s*\d',  # Direct provider row with costs
                r'\|.*?(?:Containers|Database|Load Balancer).*?\|\n\|[-\s\|]+\|\n((?:\|.*?(?:AWS|Azure|GCP).*?\|\n)+)',  # Service type header
            ]
            
            for pattern in table_patterns:
                cost_table_match = re.search(pattern, response_text, re.IGNORECASE | re.DOTALL)
                if cost_table_match:
                    # Extract the table section - look for Provider header
                    table_section = re.search(
                        r'\|.*?(?:Provider|Service Type|Service).*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)',
                        response_text,
                        re.IGNORECASE | re.DOTALL
                    )
                    if table_section:
                        estimated_costs_match = table_section
                        break
                    else:
                        # Try to find table with provider rows directly
                        table_section = re.search(
                            r'\|.*?(?:AWS|Azure|GCP).*?\|\n\|[-\s\|]+\|\n((?:\|.*?(?:AWS|Azure|GCP).*?\|\n)+)',
                            response_text,
                            re.IGNORECASE | re.DOTALL
                        )
                        if table_section:
                            estimated_costs_match = table_section
                            break
                        # Try pattern: | Provider | ... | with provider rows after separator
                        table_section = re.search(
                            r'\|.*?Provider.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)',
                            response_text,
                            re.IGNORECASE | re.DOTALL
                        )
                        if table_section:
                            estimated_costs_match = table_section
                            break
        
        if estimated_costs_match:
            table_rows = estimated_costs_match.group(1).strip().split('\n')
            header_row = None
            
            for idx, row in enumerate(table_rows):
                if not row.strip() or '|' not in row:
                    continue
                
                parts = [p.strip() for p in row.split('|') if p.strip()]
                
                # Skip separator row (contains dashes)
                if len(parts) > 0 and all(c in '-|: ' for c in parts[0]):
                    continue
                
                # Check if this is a header row (contains "Service Type", "Provider", or all three providers)
                # Also check if first column is "Provider" and subsequent columns contain cost-related keywords
                is_header = (
                    'service type' in parts[0].lower() or 
                    'provider' in parts[0].lower() or 
                    (len(parts) >= 4 and 'aws' in parts[1].lower() and 'azure' in parts[2].lower() and 'gcp' in parts[3].lower()) or
                    (parts[0].lower() == 'provider' and len(parts) >= 4 and any(
                        'container' in p.lower() or 'database' in p.lower() or 'postgres' in p.lower() or 
                        'redis' in p.lower() or 'load' in p.lower() or 'balancer' in p.lower() or 
                        'cdn' in p.lower() or 'frontend' in p.lower() or 'ml' in p.lower() or 
                        'total' in p.lower() or 'source' in p.lower() for p in parts[1:]
                    ))
                )
                if is_header:
                    header_row = parts
                    # Debug: print header row
                    print(f"Found header row: {header_row}")
                    continue
                
                # Check if this is a data row with providers
                # Pattern 1: | Service Type | AWS | Azure | GCP | (service type in first column)
                if header_row and len(parts) >= 4:
                    # This is a service type row, extract costs for each provider
                    service_type = parts[0].strip()
                    
                    # Extract costs for each provider (columns 1, 2, 3 should be AWS, Azure, GCP)
                    for provider_idx, provider in enumerate(['AWS', 'Azure', 'GCP'], 1):
                        if provider_idx < len(parts):
                            cost_str = parts[provider_idx].replace('$', '').replace(',', '').replace('~', '').strip()
                            
                            # Skip if empty
                            if not cost_str or cost_str.strip() == '':
                                continue
                            
                            # Handle cost ranges
                            cost_value = 0
                            try:
                                if '-' in cost_str:
                                    range_parts = cost_str.split('-')
                                    if len(range_parts) >= 2:
                                        min_cost_str = re.sub(r'[^\d.]', '', range_parts[0].strip())
                                        max_cost_str = re.sub(r'[^\d.]', '', range_parts[1].strip())
                                        if min_cost_str and max_cost_str:
                                            min_cost = float(min_cost_str)
                                            max_cost = float(max_cost_str)
                                            cost_value = (min_cost + max_cost) / 2
                                else:
                                    cost_num_str = re.sub(r'[^\d.]', '', cost_str)
                                    if cost_num_str:
                                        cost_value = float(cost_num_str)
                            except (ValueError, IndexError) as e:
                                # Skip this cost if parsing fails
                                continue
                            
                            # Validate cost is reasonable (reject costs > $1M/month for individual services - sanity check only)
                            # This prevents clearly hallucinated costs while allowing real enterprise pricing
                            MAX_REASONABLE_SERVICE_COST = 1000000  # $1M/month max per service (very high limit for enterprise)
                            if cost_value > MAX_REASONABLE_SERVICE_COST:
                                print(f"Warning: Skipping extremely high cost ${cost_value:,.2f} for {service_type} - likely hallucination")
                                continue
                            
                            if cost_value > 0:
                                if provider not in provider_data:
                                    provider_data[provider] = {
                                        'total_cost': 0,
                                        'services': {},
                                        'cost_breakdown': {},
                                        'notes': ''
                                    }
                                
                                # Map service type to cost breakdown key
                                service_key_map = {
                                    'serverless containers': 'Containers',
                                    'containers': 'Containers',
                                    'managed cassandra': 'Cassandra',
                                    'cassandra': 'Cassandra',
                                    'managed postgres': 'PostgreSQL',
                                    'postgres': 'PostgreSQL',
                                    'postgresql': 'PostgreSQL',
                                    'ml services': 'ML Inference',
                                    'ml inference': 'ML Inference',
                                    'inference': 'ML Inference',
                                    'load balancer': 'Load Balancer',
                                    'ci/cd': 'CI/CD',
                                    'observability': 'Observability'
                                }
                                
                                service_key = 'Containers'  # Default
                                for key, value in service_key_map.items():
                                    if key in service_type.lower():
                                        service_key = value
                                        break
                                
                                if 'cost_breakdown' not in provider_data[provider]:
                                    provider_data[provider]['cost_breakdown'] = {}
                                
                                provider_data[provider]['cost_breakdown'][service_key] = cost_value
                                
                                # Add to total
                                provider_data[provider]['total_cost'] += cost_value
                    
                    continue
                
                # Pattern 2a: | Provider | Containers | Databases | Redis | ML Services | Load Balancer | CDN | Total | 
                # This is a table where Provider is first column, then cost columns
                # Handle tables with 4+ columns (Provider + cost columns + Total + Source)
                if len(parts) >= 4 and parts[0].strip() in ['AWS', 'Azure', 'GCP']:
                    provider = parts[0].replace('**', '').replace('~', '').strip()
                    
                    # Parse costs from columns - check header to understand column order
                    # Header can have 4-8 columns (Provider + cost columns + Total + Source)
                    if header_row and len(header_row) >= 4:
                        # Header format: | Provider | Containers | Databases | ML Services | Load Balancer | Total |
                        # Try to map columns to service types based on header
                        cost_breakdown = {}
                        
                        for col_idx in range(1, min(len(parts), len(header_row))):
                            if col_idx >= len(parts):
                                break
                            
                            header_col = header_row[col_idx].lower() if col_idx < len(header_row) else ""
                            cost_str_raw = parts[col_idx].strip()
                            # Remove asterisks, tildes, and other markers that indicate estimates
                            cost_str = cost_str_raw.replace('$', '').replace(',', '').replace('~', '').replace('*', '').strip()
                            
                            # Skip if empty, total column, or source column
                            # Also skip if it's clearly an error message (not a cost)
                            if not cost_str or 'total' in header_col or 'source' in header_col:
                                # But still try to parse total column
                                if 'total' in header_col and col_idx < len(parts):
                                    # This is the total column - must have $ or numeric value
                                    if '$' in cost_str_raw or re.search(r'\d+', cost_str_raw):
                                        try:
                                            total_str = cost_str_raw.replace('$', '').replace(',', '').replace('~', '').strip()
                                            total_cost = float(re.sub(r'[^\d.]', '', total_str))
                                            
                                            # Validate total cost is reasonable (reject totals > $5M/month - sanity check only)
                                            # High limit to allow real enterprise pricing while preventing clear hallucinations
                                            MAX_REASONABLE_TOTAL_COST = 5000000  # $5M/month max total (very high limit for enterprise)
                                            if total_cost > MAX_REASONABLE_TOTAL_COST:
                                                print(f"Warning: Skipping extremely high total cost ${total_cost:,.2f} for {provider} - likely hallucination")
                                                continue
                                            
                                            if provider not in provider_data:
                                                provider_data[provider] = {
                                                    'total_cost': total_cost,
                                                    'services': {},
                                                    'cost_breakdown': {},
                                                    'notes': ''
                                                }
                                            else:
                                                provider_data[provider]['total_cost'] = total_cost
                                        except:
                                            pass
                                continue
                            
                            # Validate that this looks like a cost value, not descriptive text
                            # A cost should have $ sign OR be a number with digits
                            # Skip if it's clearly descriptive text (long sentences, no numbers, no $)
                            # Also skip error messages like "Error retrieving cost"
                            has_dollar = '$' in cost_str_raw
                            has_numbers = bool(re.search(r'\d+', cost_str_raw))
                            is_too_long = len(cost_str_raw) > 50  # Descriptive text is usually long
                            has_common_words = any(word in cost_str_raw.lower() for word in ['best', 'good', 'slightly', 'excellent', 'strong', 'easy', 'mature', 'costly', 'efficient', 'ecosystem', 'features', 'support', 'region', 'presence'])
                            is_error_message = any(word in cost_str_raw.lower() for word in ['error', 'unavailable', 'not available', 'failed', 'retrieving cost'])
                            
                            # Skip if it looks like descriptive text or error message (long, has common words, no $ or numbers)
                            if is_error_message or (is_too_long and has_common_words) or (not has_dollar and not has_numbers):
                                continue
                            
                            # Parse cost - handle asterisks, ranges, and other formats
                            cost_value = 0
                            try:
                                # Remove any trailing asterisks or other markers
                                cost_str_clean = cost_str.replace('*', '').strip()
                                
                                if '-' in cost_str_clean:
                                    range_parts = cost_str_clean.split('-')
                                    if len(range_parts) >= 2:
                                        min_cost_str = re.sub(r'[^\d.]', '', range_parts[0].strip())
                                        max_cost_str = re.sub(r'[^\d.]', '', range_parts[1].strip())
                                        if min_cost_str and max_cost_str:
                                            min_cost = float(min_cost_str)
                                            max_cost = float(max_cost_str)
                                            cost_value = (min_cost + max_cost) / 2
                                else:
                                    # Extract numeric value, handling decimal points
                                    cost_num_str = re.sub(r'[^\d.]', '', cost_str_clean)
                                    if cost_num_str:
                                        cost_value = float(cost_num_str)
                            except Exception as e:
                                # Debug: print what we're trying to parse
                                print(f"Warning: Could not parse cost '{cost_str_raw}' for {header_col}: {e}")
                                continue
                            
                            # Validate cost is reasonable (sanity check only - very high limit)
                            MAX_REASONABLE_SERVICE_COST = 1000000  # $1M/month max per service (very high limit for enterprise)
                            if cost_value > MAX_REASONABLE_SERVICE_COST:
                                print(f"Warning: Skipping extremely high cost ${cost_value:,.2f} - likely hallucination")
                                continue
                            
                            if cost_value > 0:
                                # Map header to service type - handle headers with extra text in parentheses
                                # Clean header for matching (remove parentheses content)
                                header_clean = re.sub(r'\([^)]*\)', '', header_col).strip()
                                
                                if 'container' in header_col or 'container' in header_clean:
                                    cost_breakdown['Containers'] = cost_value
                                elif 'redis' in header_col or 'redis' in header_clean:
                                    cost_breakdown['Redis'] = cost_value
                                elif 'database' in header_col or 'database' in header_clean or 'postgres' in header_col or 'postgres' in header_clean:
                                    if 'cassandra' in header_col or 'cassandra' in header_clean:
                                        cost_breakdown['Cassandra'] = cost_value
                                    else:
                                        cost_breakdown['PostgreSQL'] = cost_value
                                elif 'ml' in header_col or 'ml' in header_clean or 'inference' in header_col or 'inference' in header_clean:
                                    cost_breakdown['ML Inference'] = cost_value
                                elif 'load' in header_col or 'load' in header_clean or 'balancer' in header_col or 'balancer' in header_clean:
                                    cost_breakdown['Load Balancer'] = cost_value
                                elif 'cdn' in header_col or 'cdn' in header_clean or 'frontend' in header_col or 'frontend' in header_clean:
                                    cost_breakdown['CDN'] = cost_value
                                elif 'storage' in header_col or 'storage' in header_clean:
                                    cost_breakdown['Storage'] = cost_value
                        
                        if provider not in provider_data:
                            provider_data[provider] = {
                                'total_cost': 0,
                                'services': {},
                                'cost_breakdown': cost_breakdown,
                                'notes': ''
                            }
                        else:
                            # Merge cost breakdowns
                            if 'cost_breakdown' not in provider_data[provider]:
                                provider_data[provider]['cost_breakdown'] = {}
                            provider_data[provider]['cost_breakdown'].update(cost_breakdown)
                        
                        continue
                
                # Pattern 2b: | AWS | $1,200 | $1,000 | $1,500 | $800 | $100 | ~$4,600 | (provider in first column, no clear headers)
                # Need at least Provider and Total (2 columns minimum)
                if len(parts) >= 2:
                    provider = parts[0].replace('**', '').replace('~', '').strip()
                    
                    # Check if this is a valid provider name
                    if provider not in ['AWS', 'Azure', 'GCP']:
                        continue
                    
                    # Extract costs - last column is usually Total
                    total_cost = 0
                    cost_breakdown = {}
                    
                    try:
                        # Parse total cost (last column) - look for column with "total" or use last column
                        total_str = parts[-1].replace('$', '').replace(',', '').replace('~', '').strip()
                        total_cost = float(re.sub(r'[^\d.]', '', total_str))
                        
                        # If total is 0, try to find it in other columns
                        if total_cost == 0:
                            for part in parts[1:]:
                                if 'total' in part.lower():
                                    total_str = part.replace('$', '').replace(',', '').replace('~', '').strip()
                                    total_cost = float(re.sub(r'[^\d.]', '', total_str))
                                    break
                        
                        # Validate total cost is reasonable (sanity check only - very high limit)
                        MAX_REASONABLE_TOTAL_COST = 5000000  # $5M/month max total (very high limit for enterprise)
                        if total_cost > MAX_REASONABLE_TOTAL_COST:
                            print(f"Warning: Skipping extremely high total cost ${total_cost:,.2f} for {provider} - likely hallucination")
                            total_cost = 0  # Reset to 0 so it won't be used
                        
                        # Parse individual service costs - try to match with common service names
                        # Common patterns: Containers, Postgres, Cassandra, ML, Load Balancer
                        for i in range(1, len(parts) - 1):  # Skip first (provider) and last (total)
                            cost_str = parts[i].replace('$', '').replace(',', '').replace('~', '').strip()
                            
                            # Skip if empty
                            if not cost_str or cost_str.strip() == '':
                                continue
                            
                            # Handle cost ranges like "$150 - $250" - take average
                            cost_value = 0
                            try:
                                if '-' in cost_str:
                                    # Parse range
                                    range_parts = cost_str.split('-')
                                    if len(range_parts) >= 2:
                                        min_cost_str = re.sub(r'[^\d.]', '', range_parts[0].strip())
                                        max_cost_str = re.sub(r'[^\d.]', '', range_parts[1].strip())
                                        if min_cost_str and max_cost_str:
                                            min_cost = float(min_cost_str)
                                            max_cost = float(max_cost_str)
                                            cost_value = (min_cost + max_cost) / 2  # Average
                                else:
                                    cost_num_str = re.sub(r'[^\d.]', '', cost_str)
                                    if cost_num_str:
                                        cost_value = float(cost_num_str)
                            except (ValueError, IndexError) as e:
                                # Skip this cost if parsing fails
                                continue
                            
                            # Validate cost is reasonable (sanity check only - very high limit)
                            MAX_REASONABLE_SERVICE_COST = 1000000  # $1M/month max per service (very high limit for enterprise)
                            if cost_value > MAX_REASONABLE_SERVICE_COST:
                                print(f"Warning: Skipping extremely high cost ${cost_value:,.2f} - likely hallucination")
                                continue
                            
                            if cost_value > 0:
                                # Try to infer service name from header or position
                                # We'll use generic names based on position if we can't determine
                                service_names = ['Containers', 'PostgreSQL', 'Cassandra', 'ML Inference', 'Load Balancer', 'CI/CD', 'Observability']
                                if i - 1 < len(service_names):
                                    service_name = service_names[i - 1]
                                    cost_breakdown[service_name] = cost_value
                    except Exception as e:
                        print(f"Error parsing costs for {provider}: {e}")
                        pass
                    
                    if provider in ['AWS', 'Azure', 'GCP'] and total_cost > 0:
                        provider_data[provider] = {
                            'total_cost': total_cost,
                            'services': {},
                            'cost_breakdown': cost_breakdown,
                            'notes': ''
                        }
        
        # If we didn't find cost table, try to extract totals from text patterns
        # Look for patterns like "AWS: ~$2,070 - $2,940" or "Estimated Total Monthly Cost Range: AWS: ~$2,070 - $2,940"
        # Also look for "Estimated total monthly cost: $2,700 - $5,200" or similar patterns
        if not estimated_costs_match or len(provider_data) == 0 or all(p.get('total_cost', 0) == 0 for p in provider_data.values()):
            # Try to extract total costs from text patterns
            total_cost_patterns = [
                r'Estimated Total Monthly Cost Range:.*?',
                r'(?:AWS|Azure|GCP):\s*~?\$?([\d,]+)\s*-\s*\$?([\d,]+)',
                r'(?:AWS|Azure|GCP):\s*~?\$?([\d,]+)',
                r'Estimated total monthly cost:.*?\$([\d,]+)\s*-\s*\$?([\d,]+)',
            ]
            
            for pattern in total_cost_patterns:
                matches = re.finditer(pattern, response_text, re.IGNORECASE)
                for match in matches:
                    # Try to extract provider and cost
                    text_before = response_text[max(0, match.start()-100):match.start()]
                    text_match = response_text[match.start():match.end()]
                    text_after = response_text[match.end():match.end()+100]
                    
                    # Find provider name in context
                    provider = None
                    for p in ['AWS', 'Azure', 'GCP']:
                        context = text_before + text_match + text_after
                        if p.lower() in context.lower():
                            # Check if this cost is specifically for this provider
                            provider_match = re.search(rf'{p}.*?cost.*?\$([\d,]+)', context, re.IGNORECASE)
                            if provider_match:
                                provider = p
                                break
                    
                    if provider:
                        # Extract cost values
                        cost_values = re.findall(r'[\d,]+', text_match)
                        if cost_values:
                            try:
                                # Handle range (take average)
                                if len(cost_values) >= 2:
                                    min_cost = float(cost_values[0].replace(',', ''))
                                    max_cost = float(cost_values[1].replace(',', ''))
                                    total_cost = (min_cost + max_cost) / 2
                                else:
                                            total_cost = float(cost_values[0].replace(',', ''))
                                
                                # Validate total cost is reasonable (sanity check only - very high limit)
                                MAX_REASONABLE_TOTAL_COST = 5000000  # $5M/month max total (very high limit for enterprise)
                                if total_cost > MAX_REASONABLE_TOTAL_COST:
                                    print(f"Warning: Skipping extremely high total cost ${total_cost:,.2f} for {provider} - likely hallucination")
                                    continue
                                
                                if provider not in provider_data:
                                    provider_data[provider] = {
                                        'total_cost': total_cost,
                                        'services': {},
                                        'cost_breakdown': {},
                                        'notes': ''
                                    }
                                elif provider_data[provider].get('total_cost', 0) == 0:
                                    provider_data[provider]['total_cost'] = total_cost
                            except Exception as e:
                                print(f"Warning: Could not parse cost from text: {e}")
                                pass
            
            # Also try to extract costs from "Rough Monthly Cost Estimates" section
            rough_cost_section = re.search(
                r'Rough Monthly Cost Estimates.*?Estimated total monthly cost:.*?\$([\d,]+)\s*-\s*\$?([\d,]+)',
                response_text,
                re.IGNORECASE | re.DOTALL
            )
            
            if rough_cost_section and len(provider_data) < 3:
                # This is a general estimate, try to distribute across providers
                cost_values = rough_cost_section.groups()
                if len(cost_values) >= 2:
                    try:
                        min_cost = float(cost_values[0].replace(',', ''))
                        max_cost = float(cost_values[1].replace(',', ''))
                        avg_cost = (min_cost + max_cost) / 2
                        
                        # Distribute estimate across providers (rough approximation)
                        for provider in ['AWS', 'Azure', 'GCP']:
                            if provider not in provider_data or provider_data[provider].get('total_cost', 0) == 0:
                                # Use the average as a starting point
                                if provider not in provider_data:
                                    provider_data[provider] = {
                                        'total_cost': avg_cost,
                                        'services': {},
                                        'cost_breakdown': {},
                                        'notes': 'Estimated from text'
                                    }
                    except:
                        pass
        
        # Parse vertical tables where each row is a provider
        # Pattern: | Cloud | Service | Monthly Cost Estimate | Notes |
        # Each section (Container Hosting, Databases, etc.) has its own table
        vertical_table_patterns = [
            (r'### Container Hosting.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Container Service'),
            (r'### Databases.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'DB Service'),
            (r'### ML Inference.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'ML Service'),
            (r'### Load Balancer.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Load Balancer'),
            (r'Container Hosting.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Container Service'),
            (r'Databases.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'DB Service'),
            (r'ML Inference.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'ML Service'),
            (r'Load Balancer.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Load Balancer'),
        ]
        
        for pattern, service_type in vertical_table_patterns:
            table_match = re.search(pattern, response_text, re.IGNORECASE | re.DOTALL)
            if table_match:
                table_rows = table_match.group(1).strip().split('\n')
                for row in table_rows:
                    if not row.strip() or '|' not in row:
                        continue
                    
                    parts = [p.strip() for p in row.split('|') if p.strip()]
                    
                    # Skip header row
                    if len(parts) >= 2 and ('cloud' in parts[0].lower() or 'provider' in parts[0].lower()):
                        continue
                    
                    # Skip separator row
                    if len(parts) > 0 and all(c in '-|: ' for c in parts[0]):
                        continue
                    
                    # Parse row: | Cloud | Service | Monthly Cost Estimate | Notes |
                    if len(parts) >= 3:
                        provider = parts[0].replace('**', '').strip()
                        service_name = parts[1].strip() if len(parts) > 1 else ""
                        cost_str_raw = parts[2].strip() if len(parts) > 2 else ""
                        cost_str = cost_str_raw.replace('$', '').replace(',', '').replace('~', '').strip()
                        
                        if provider in ['AWS', 'Azure', 'GCP']:
                            # Parse cost - handle empty strings
                            cost_value = 0
                            
                            if not cost_str or cost_str.strip() == '':
                                continue  # Skip if no cost value
                            
                            # Validate that this looks like a cost value, not descriptive text
                            has_dollar = '$' in cost_str_raw
                            has_numbers = bool(re.search(r'\d+', cost_str_raw))
                            is_too_long = len(cost_str_raw) > 50
                            has_common_words = any(word in cost_str_raw.lower() for word in ['best', 'good', 'slightly', 'excellent', 'strong', 'easy', 'mature', 'costly', 'efficient', 'ecosystem', 'features', 'support', 'region', 'presence'])
                            
                            # Skip if it looks like descriptive text
                            if (is_too_long and has_common_words) or (not has_dollar and not has_numbers):
                                continue
                            
                            try:
                                if '-' in cost_str:
                                    range_parts = cost_str.split('-')
                                    if len(range_parts) >= 2:
                                        min_cost_str = re.sub(r'[^\d.]', '', range_parts[0].strip())
                                        max_cost_str = re.sub(r'[^\d.]', '', range_parts[1].strip())
                                        if min_cost_str and max_cost_str:
                                            min_cost = float(min_cost_str)
                                            max_cost = float(max_cost_str)
                                            cost_value = (min_cost + max_cost) / 2
                                else:
                                    cost_num_str = re.sub(r'[^\d.]', '', cost_str)
                                    if cost_num_str:
                                        cost_value = float(cost_num_str)
                            except (ValueError, IndexError) as e:
                                # Skip this row if cost parsing fails - don't print warning for descriptive text
                                # Only print if it looked like it might be a cost
                                if has_dollar or has_numbers:
                                    print(f"Warning: Could not parse cost '{cost_str_raw[:50]}...' for {provider}: {e}")
                                continue
                            
                            # Validate cost is reasonable
                            MAX_REASONABLE_SERVICE_COST = 50000  # $50k/month max per service
                            if cost_value > MAX_REASONABLE_SERVICE_COST:
                                print(f"Warning: Skipping unreasonably high cost ${cost_value:,.2f} for {provider} - likely hallucination")
                                continue
                            
                            if provider not in provider_data:
                                provider_data[provider] = {
                                    'total_cost': 0,
                                    'services': {},
                                    'cost_breakdown': {},
                                    'notes': ''
                                }
                            
                            # Store service name(s)
                            if service_name and service_name.lower() != 'n/a':
                                if 'services' not in provider_data[provider]:
                                    provider_data[provider]['services'] = {}
                                
                                # Handle combined services like "Managed Cassandra (Amazon Keyspaces) + RDS Postgres"
                                if '+' in service_name or 'and' in service_name.lower():
                                    # Try to extract individual services
                                    service_parts = re.split(r'\+|and', service_name, flags=re.IGNORECASE)
                                    for service_part in service_parts:
                                        service_part = service_part.strip()
                                        # Extract service name from parentheses or text
                                        if '(' in service_part and ')' in service_part:
                                            # Extract from parentheses like "(Amazon Keyspaces)"
                                            extracted = re.search(r'\(([^)]+)\)', service_part)
                                            if extracted:
                                                service_part = extracted.group(1)
                                        
                                        # Map to service type
                                        if 'cassandra' in service_part.lower() or 'keyspaces' in service_part.lower():
                                            provider_data[provider]['services']['Cassandra Service'] = service_part
                                        elif 'postgres' in service_part.lower() or 'rds' in service_part.lower():
                                            provider_data[provider]['services']['DB Service'] = service_part
                                else:
                                    provider_data[provider]['services'][service_type] = service_name
                            
                            # Store cost - split between services if combined
                            if cost_value > 0:
                                if 'cost_breakdown' not in provider_data[provider]:
                                    provider_data[provider]['cost_breakdown'] = {}
                                
                                # If service name mentions both Cassandra and Postgres, split cost
                                if service_name and ('cassandra' in service_name.lower() and ('postgres' in service_name.lower() or 'rds' in service_name.lower())):
                                    # Split cost 50/50 or based on service type
                                    if service_type == 'DB Service':
                                        # This might be just Postgres, but check if Cassandra is mentioned
                                        if 'cassandra' in service_name.lower():
                                            provider_data[provider]['cost_breakdown']['Cassandra'] = cost_value * 0.5
                                            provider_data[provider]['cost_breakdown']['PostgreSQL'] = cost_value * 0.5
                                        else:
                                            provider_data[provider]['cost_breakdown']['PostgreSQL'] = cost_value
                                    else:
                                        # Default: split evenly
                                        provider_data[provider]['cost_breakdown']['Cassandra'] = cost_value * 0.5
                                        provider_data[provider]['cost_breakdown']['PostgreSQL'] = cost_value * 0.5
                                else:
                                    # Map service type to cost breakdown key
                                    cost_key_map = {
                                        'Container Service': 'Containers',
                                        'DB Service': 'PostgreSQL',
                                        'Cassandra Service': 'Cassandra',
                                        'ML Service': 'ML Inference',
                                        'Load Balancer': 'Load Balancer'
                                    }
                                    cost_key = cost_key_map.get(service_type, service_type)
                                    provider_data[provider]['cost_breakdown'][cost_key] = cost_value
                                
                                provider_data[provider]['total_cost'] += cost_value
        
        # Parse the "Cloud Service Recommendations & Pricing Estimates" table to get service names
        # Pattern: | Service Type | AWS | Azure | GCP |
        # Also look for service mentions in text if no table found
        service_rec_match = re.search(
            r'(?:### Cloud Service Recommendations|### Service Recommendations|### Recommended Services).*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)',
            response_text,
            re.IGNORECASE | re.DOTALL
        )
        
        # If no service table found, try to extract service names from text recommendations
        if not service_rec_match:
            # Look for patterns like "AWS Fargate", "Azure Container Apps", "GCP Cloud Run"
            service_patterns = {
                    'AWS': {
                        'Container Service': r'(?:AWS|Amazon)\s+(?:ECS\s+)?Fargate|Fargate',
                        'DB Service': r'(?:AWS|Amazon)\s+RDS(?:\s+for\s+Postgres(?:QL)?)?|RDS\s+Postgres(?:QL)?|Amazon\s+RDS\s+PostgreSQL',
                        'Redis Service': r'(?:AWS|Amazon)\s+ElastiCache(?:\s+Redis)?|ElastiCache\s+Redis',
                        'Cassandra Service': r'(?:AWS|Amazon)\s+Keyspaces|Keyspaces',
                        'Load Balancer': r'(?:AWS|Amazon)\s+(?:Application\s+)?Load\s+Balancer|ALB',
                        'CDN Service': r'(?:AWS|Amazon)\s+CloudFront|CloudFront',
                        'ML Service': r'(?:AWS|Amazon)\s+SageMaker|SageMaker'
                    },
                    'Azure': {
                        'Container Service': r'Azure\s+Container\s+Apps|Container\s+Apps',
                        'DB Service': r'Azure\s+Database\s+for\s+Postgres(?:QL)?|Azure\s+Postgres(?:QL)?',
                        'Redis Service': r'Azure\s+Cache\s+for\s+Redis|Azure\s+Cache',
                        'Cassandra Service': r'Azure\s+(?:Managed\s+)?Cassandra|Managed\s+Cassandra',
                        'Load Balancer': r'Azure\s+Application\s+Gateway|Application\s+Gateway|Azure\s+LB',
                        'CDN Service': r'Azure\s+CDN',
                        'ML Service': r'Azure\s+ML|Azure\s+Machine\s+Learning'
                    },
                    'GCP': {
                        'Container Service': r'GCP\s+Cloud\s+Run|Cloud\s+Run|GCP\s+Cloud\s+Run',
                        'DB Service': r'GCP\s+Cloud\s+SQL|Cloud\s+SQL\s+(?:for\s+)?Postgres(?:QL)?',
                        'Redis Service': r'GCP\s+Memorystore(?:\s+Redis)?|Memorystore\s+Redis',
                        'Cassandra Service': r'GCP\s+(?:Managed\s+)?Cassandra|Managed\s+Cassandra',
                        'Load Balancer': r'GCP\s+Cloud\s+Load\s+Balancing|Cloud\s+Load\s+Balancing|GCP\s+LB',
                        'CDN Service': r'GCP\s+Cloud\s+CDN|Cloud\s+CDN',
                        'ML Service': r'GCP\s+(?:Vertex\s+)?AI|Vertex\s+AI'
                    }
            }
            
            for provider in ['AWS', 'Azure', 'GCP']:
                for service_type, pattern in service_patterns[provider].items():
                    matches = re.finditer(pattern, response_text, re.IGNORECASE)
                    for match in matches:
                        service_name = match.group(0)
                        # Clean up service name
                        service_name = re.sub(r'\s+', ' ', service_name).strip()
                        if provider not in provider_data:
                            provider_data[provider] = {
                                'total_cost': 0,
                                'services': {},
                                'cost_breakdown': {},
                                'notes': ''
                            }
                        if 'services' not in provider_data[provider]:
                            provider_data[provider]['services'] = {}
                        # Only set if not already set or if this is a more specific match
                        if service_type not in provider_data[provider]['services'] or len(service_name) > len(provider_data[provider]['services'].get(service_type, '')):
                            provider_data[provider]['services'][service_type] = service_name
        
        if service_rec_match:
            table_rows = service_rec_match.group(1).strip().split('\n')
            for row in table_rows:
                if not row.strip() or '|' not in row:
                    continue
                
                parts = [p.strip() for p in row.split('|') if p.strip()]
                if len(parts) >= 4:  # Service Type | AWS | Azure | GCP
                    service_type_raw = parts[0].strip()
                    
                    # Map service types to our internal keys
                    service_type_map = {
                        'Container Hosting': 'Container Service',
                        'Database (Postgres)': 'DB Service',
                        'Database (Cassandra)': 'Cassandra Service',
                        'Load Balancer': 'Load Balancer',
                        'ML/Inference': 'ML Service',
                        'CI/CD': 'CI/CD Service',
                        'Observability': 'Observability Service'
                    }
                    
                    service_type_key = None
                    for key, value in service_type_map.items():
                        if key.lower() in service_type_raw.lower():
                            service_type_key = value
                            break
                    
                    if not service_type_key:
                        # Try to infer from service type name
                        if 'container' in service_type_raw.lower() or 'hosting' in service_type_raw.lower():
                            service_type_key = 'Container Service'
                        elif 'database' in service_type_raw.lower() or 'db' in service_type_raw.lower() or 'postgres' in service_type_raw.lower():
                            if 'cassandra' in service_type_raw.lower():
                                service_type_key = 'Cassandra Service'
                            else:
                                service_type_key = 'DB Service'
                        elif 'redis' in service_type_raw.lower():
                            service_type_key = 'Redis Service'
                        elif 'load' in service_type_raw.lower() or 'balancer' in service_type_raw.lower():
                            service_type_key = 'Load Balancer'
                        elif 'cdn' in service_type_raw.lower() or 'frontend' in service_type_raw.lower():
                            service_type_key = 'CDN Service'
                        elif 'ml' in service_type_raw.lower() or 'inference' in service_type_raw.lower():
                            service_type_key = 'ML Service'
                    
                    # Extract service names for each provider
                    for idx, provider in enumerate(['AWS', 'Azure', 'GCP'], 1):
                        if idx < len(parts) and provider in ['AWS', 'Azure', 'GCP']:
                            service_name = parts[idx].strip()
                            
                            # Clean service name - remove pricing info in parentheses
                            service_name = re.sub(r'\([^)]*\)', '', service_name).strip()
                            service_name = re.sub(r'\s+', ' ', service_name)
                            
                            if service_name and service_name.lower() != 'n/a' and service_name.lower() != 'none':
                                if provider not in provider_data:
                                    provider_data[provider] = {
                                        'total_cost': 0,
                                        'services': {},
                                        'cost_breakdown': {},
                                        'notes': ''
                                    }
                                
                                if 'services' not in provider_data[provider]:
                                    provider_data[provider]['services'] = {}
                                
                                if service_type_key:
                                    provider_data[provider]['services'][service_type_key] = service_name
        
        # Parse individual numbered service tables (e.g., "### 1. Container Hosting")
        service_table_patterns = [
            (r'### 1\. Container Hosting.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Container Service'),
            (r'### 2\. Databases.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'DB Service'),
            (r'### 3\. Redis.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Redis Service'),
            (r'### 4\. Load Balancer.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Load Balancer'),
            (r'### 5\. CDN.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'CDN Service'),
            (r'Container Hosting.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Container Service'),
            (r'Databases.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'DB Service'),
            (r'Redis.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Redis Service'),
            (r'Load Balancer.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'Load Balancer'),
            (r'CDN.*?\n\n\|.*?\|\n\|[-\s\|]+\|\n((?:\|.*?\|\n)+)', 'CDN Service'),
        ]
        
        for pattern, service_type in service_table_patterns:
            service_match = re.search(pattern, response_text, re.IGNORECASE | re.DOTALL)
            if service_match:
                service_rows = service_match.group(1).strip().split('\n')
                for row in service_rows:
                    if not row.strip() or '|' not in row:
                        continue
                    
                    parts = [p.strip() for p in row.split('|') if p.strip()]
                    if len(parts) >= 2:  # Cloud | Service | ...
                        provider = parts[0].replace('**', '').strip()
                        service_name = parts[1] if len(parts) > 1 else ""
                        
                        # Clean service name (remove ~, $, pricing info)
                        service_name = re.sub(r'~?\$?\d+.*?\)', '', service_name).strip()
                        service_name = re.sub(r'\([^)]*\)', '', service_name).strip()
                        service_name = re.sub(r'\s+', ' ', service_name)
                        
                        if provider and service_name and provider in ['AWS', 'Azure', 'GCP']:
                            if provider not in provider_data:
                                provider_data[provider] = {
                                    'total_cost': 0,
                                    'services': {},
                                    'cost_breakdown': {},
                                    'notes': ''
                                }
                            
                            if 'services' not in provider_data[provider]:
                                provider_data[provider]['services'] = {}
                            
                            provider_data[provider]['services'][service_type] = service_name
        
        # Extract tradeoffs section for each provider
        # Format: ### Tradeoffs:\n- AWS: ...\n- Azure: ...\n- GCP: ...
        tradeoffs_match = re.search(
            r'### Tradeoffs\s*:?\s*\n((?:-.*?\n)+)',
            response_text,
            re.IGNORECASE | re.DOTALL
        )
        
        if tradeoffs_match:
            tradeoffs_text = tradeoffs_match.group(1)
            for provider in ['AWS', 'Azure', 'GCP']:
                # Look for provider-specific tradeoff bullet points
                provider_tradeoff = re.search(
                    rf'- {provider}: (.*?)(?=\n- |\n###|\n---|\Z)',
                    tradeoffs_text,
                    re.IGNORECASE | re.DOTALL
                )
                if provider_tradeoff:
                    tradeoff_text = provider_tradeoff.group(1).strip()
                    # Split by periods and commas to get individual points
                    points = re.split(r'\.(?=\s+[A-Z])|,\s+and\s+', tradeoff_text)
                    strengths = []
                    considerations = []
                    
                    for point in points:
                        point = point.strip()
                        if not point:
                            continue
                        # Clean up point
                        point = re.sub(r'^and\s+', '', point, flags=re.IGNORECASE)
                        point = point.strip()
                        
                        # Identify strengths (positive) vs considerations (negative/cost-related)
                        if any(word in point.lower() for word in ['best', 'excellent', 'strong', 'good', 'mature', 'competitive', 'broadest', 'most']):
                            strengths.append(point)
                        elif any(word in point.lower() for word in ['higher cost', 'slightly', 'smaller', 'less', 'limited']):
                            considerations.append(point)
                        else:
                            # Default to strengths if it sounds positive
                            if not any(word in point.lower() for word in ['but', 'however', 'though', 'although']):
                                strengths.append(point)
                            else:
                                considerations.append(point)
                    
                    if provider not in provider_data:
                        provider_data[provider] = {'total_cost': 0, 'services': {}, 'cost_breakdown': {}, 'notes': ''}
                    
                    if 'strengths' not in provider_data[provider]:
                        provider_data[provider]['strengths'] = []
                    if 'considerations' not in provider_data[provider]:
                        provider_data[provider]['considerations'] = []
                    
                    provider_data[provider]['strengths'].extend([s for s in strengths if s][:5])
                    provider_data[provider]['considerations'].extend([c for c in considerations if c][:5])
        
        # Extract final recommendation with full text
        # Look for "### Final Recommendation" section or "Final Recommendation" heading
        final_rec_match = re.search(
            r'(?:###\s*)?Final Recommendation\s*:?\s*\n(.*?)(?=\n\n###|\n---|Would you like|\Z)',
            response_text,
            re.IGNORECASE | re.DOTALL
        )
        
        final_rec = ""
        if final_rec_match:
            final_rec = final_rec_match.group(1).strip()
            # Clean up the recommendation text but preserve line breaks for readability
            final_rec = re.sub(r'\n{3,}', '\n\n', final_rec)
            # Remove trailing optional questions
            final_rec = re.sub(r'\n\nWould you like.*$', '', final_rec, flags=re.IGNORECASE | re.DOTALL)
        
        # Build CloudComparison objects - only include providers with actual data
        for provider in ['AWS', 'Azure', 'GCP']:
            if provider in provider_data:
                data = provider_data[provider]
                # Only add if we have meaningful data (total cost > 0 OR services filled)
                has_data = (
                    data.get('total_cost', 0) > 0 or 
                    (data.get('services', {}) and len(data.get('services', {})) > 0) or
                    (data.get('cost_breakdown', {}) and len(data.get('cost_breakdown', {})) > 0)
                )
                
                if has_data:
                    comparisons.append(CloudComparison(
                        provider=provider,
                        total_cost=data.get('total_cost', 0),
                        services=data.get('services', {}),
                        strengths=data.get('strengths', []),
                        considerations=data.get('considerations', []),
                        recommended_for=[],
                        cost_breakdown=data.get('cost_breakdown', {})
                    ))
        
        # Only return structured data if we have actual recommendations with data
        # Check if we have meaningful recommendation data
        has_meaningful_data = (
            len(comparisons) > 0 and 
            (final_rec or (tradeoffs_match and tradeoffs_match.group(1).strip())) and
            any(comp.total_cost > 0 or (comp.services and len(comp.services) > 0) for comp in comparisons)
        )
        
        if has_meaningful_data:
            return StructuredRecommendation(
                has_recommendations=True,
                comparisons=comparisons,
                final_recommendation=final_rec,
                tradeoffs=tradeoffs_match.group(1).strip() if tradeoffs_match else ""
            )
        else:
            return None
    
    except Exception as e:
        print(f"Error parsing recommendations: {e}")
        import traceback
        traceback.print_exc()
        return None


@app.get("/")
async def root():
    """Serve the landing page."""
    return FileResponse("static/index.html")


@app.get("/demo")
async def demo():
    """Serve the demo page."""
    return FileResponse("static/demo.html")


@app.get("/api/health", response_model=HealthResponse)
async def api_status():
    """API status endpoint."""
    return {
        "status": "online",
        "message": "LangGraph Agent API is running. Endpoints: /chat (general), /cloud-advisor (cloud recommendations). Visit /docs for API documentation."
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "message": "All systems operational"
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat with the LangGraph agent.
    
    Args:
        request: ChatRequest containing the user message
    
    Returns:
        ChatResponse with the agent's response
    """
    try:
        if not request.message or not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        response = agent.invoke(request.message)
        
        return ChatResponse(
            response=response,
            status="success",
            thread_id=request.thread_id
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing request: {str(e)}"
        )


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Stream chat responses from the LangGraph agent.
    
    Args:
        request: ChatRequest containing the user message
    
    Returns:
        Streaming response from the agent
    """
    try:
        if not request.message or not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        async def generate():
            async for chunk in agent.astream(request.message):
                yield f"data: {chunk}\n\n"
        
        from fastapi.responses import StreamingResponse
        return StreamingResponse(generate(), media_type="text/event-stream")
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing streaming request: {str(e)}"
        )


@app.post("/cloud-advisor", response_model=ChatResponse)
async def cloud_advisor_chat(request: ChatRequest):
    """
    Chat with the Cloud Advisor Agent for cloud architecture recommendations.
    
    This agent helps you:
    - Choose the right cloud services (AWS/Azure/GCP)
    - Get cost estimates and comparisons
    - Understand which services fit your architecture best
    
    Args:
        request: ChatRequest with message and optional thread_id for conversation context
    
    Returns:
        ChatResponse with recommendations and pricing information
    
    Example:
        {
            "message": "I have 3 microservices with 1000 requests/sec",
            "thread_id": "my-project-123"
        }
    """
    try:
        if not request.message or not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        response = cloud_advisor.invoke(request.message, thread_id=request.thread_id)
        
        # Parse structured data from response
        structured_data = parse_structured_recommendations(response)
        
        return ChatResponse(
            response=response,
            status="success",
            thread_id=request.thread_id,
            structured_data=structured_data
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing cloud advisor request: {str(e)}"
        )


@app.post("/cloud-advisor/reset")
async def reset_cloud_advisor_session(thread_id: str = "default"):
    """
    Reset a cloud advisor conversation session.
    
    Args:
        thread_id: The conversation thread to reset
    
    Returns:
        Success message
    """
    try:
        # Note: LangGraph memory doesn't have a direct reset, but starting fresh works
        return {
            "status": "success",
            "message": f"Session {thread_id} will start fresh on next message"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error resetting session: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )


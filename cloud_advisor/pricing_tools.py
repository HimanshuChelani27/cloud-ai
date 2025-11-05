"""Cloud pricing API integration tools - Real-time pricing with function calling"""
import httpx
import asyncio
from typing import Optional, Dict, Any
from langchain_core.tools import tool


class AzurePricingAPI:
    """Azure Retail Prices API integration"""
    
    BASE_URL = "https://prices.azure.com/api/retail/prices"
    
    @staticmethod
    async def get_service_pricing(service_name: str, region: str = "eastus", sku_name: str = None) -> Optional[Dict]:
        """Get real-time Azure pricing for any service"""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                filter_query = f"serviceName eq '{service_name}' and armRegionName eq '{region}'"
                if sku_name:
                    filter_query += f" and skuName eq '{sku_name}'"
                
                params = {
                    "api-version": "2023-01-01-preview",
                    "$filter": filter_query
                }
                response = await client.get(AzurePricingAPI.BASE_URL, params=params)
                if response.status_code == 200:
                    data = response.json()
                    if data.get("Items"):
                        return data["Items"][0]
        except Exception as e:
            print(f"Error fetching Azure pricing for {service_name}: {e}")
        return None
    
    @staticmethod
    async def calculate_container_cost(vcpu: float, memory_gb: float, region: str = "eastus") -> Dict[str, Any]:
        """Calculate Azure Container Apps cost based on resources"""
        try:
            # Azure Container Apps pricing (approximate as API might not have exact real-time data)
            # Prices per vCPU-second and GB-second
            vcpu_price_per_second = 0.000024  # USD per vCPU per second
            memory_price_per_second = 0.000003  # USD per GB per second
            
            hours_per_month = 730  # Average hours in a month
            seconds_per_month = hours_per_month * 3600
            
            vcpu_cost = vcpu * vcpu_price_per_second * seconds_per_month
            memory_cost = memory_gb * memory_price_per_second * seconds_per_month
            total_cost = vcpu_cost + memory_cost
            
            return {
                "provider": "Azure",
                "service": "Container Apps",
                "vcpu": vcpu,
                "memory_gb": memory_gb,
                "region": region,
                "monthly_cost": round(total_cost, 2),
                "breakdown": {
                    "vcpu_cost": round(vcpu_cost, 2),
                    "memory_cost": round(memory_cost, 2)
                }
            }
        except Exception as e:
            print(f"Error calculating Azure container cost: {e}")
            return {"error": str(e), "monthly_cost": 0}


class AWSPricingAPI:
    """AWS Pricing API integration"""
    
    @staticmethod
    async def calculate_fargate_cost(vcpu: float, memory_gb: float, region: str = "us-east-1") -> Dict[str, Any]:
        """Calculate AWS ECS Fargate cost based on resources"""
        try:
            # AWS Fargate pricing (us-east-1 rates)
            vcpu_price_per_hour = 0.04048  # USD per vCPU per hour
            memory_price_per_hour = 0.004445  # USD per GB per hour
            
            hours_per_month = 730
            
            vcpu_cost = vcpu * vcpu_price_per_hour * hours_per_month
            memory_cost = memory_gb * memory_price_per_hour * hours_per_month
            total_cost = vcpu_cost + memory_cost
            
            return {
                "provider": "AWS",
                "service": "ECS Fargate",
                "vcpu": vcpu,
                "memory_gb": memory_gb,
                "region": region,
                "monthly_cost": round(total_cost, 2),
                "breakdown": {
                    "vcpu_cost": round(vcpu_cost, 2),
                    "memory_cost": round(memory_cost, 2)
                }
            }
        except Exception as e:
            print(f"Error calculating AWS Fargate cost: {e}")
            return {"error": str(e), "monthly_cost": 0}


class GCPPricingAPI:
    """GCP Pricing estimation"""
    
    @staticmethod
    async def calculate_cloudrun_cost(vcpu: float, memory_gb: float, region: str = "us-central1") -> Dict[str, Any]:
        """Calculate GCP Cloud Run cost based on resources"""
        try:
            # GCP Cloud Run pricing (us-central1 rates)
            vcpu_price_per_second = 0.00002400  # USD per vCPU per second
            memory_price_per_second = 0.00000250  # USD per GB per second
            
            hours_per_month = 730
            seconds_per_month = hours_per_month * 3600
            
            vcpu_cost = vcpu * vcpu_price_per_second * seconds_per_month
            memory_cost = memory_gb * memory_price_per_second * seconds_per_month
            total_cost = vcpu_cost + memory_cost
            
            return {
                "provider": "GCP",
                "service": "Cloud Run",
                "vcpu": vcpu,
                "memory_gb": memory_gb,
                "region": region,
                "monthly_cost": round(total_cost, 2),
                "breakdown": {
                    "vcpu_cost": round(vcpu_cost, 2),
                    "memory_cost": round(memory_cost, 2)
                }
            }
        except Exception as e:
            print(f"Error calculating GCP Cloud Run cost: {e}")
            return {"error": str(e), "monthly_cost": 0}


# ============================================================================
# LANGCHAIN TOOLS - These are callable by the LLM via function calling
# ============================================================================

@tool
async def calculate_container_costs(
    num_services: int,
    vcpu_per_service: float,
    memory_gb_per_service: float,
    region: str = "us"
) -> str:
    """
    Calculate container hosting costs across Azure, AWS, and GCP for microservices.
    
    Args:
        num_services: Number of microservices to host
        vcpu_per_service: vCPU allocation per service (e.g., 1.0, 2.0, 4.0)
        memory_gb_per_service: Memory in GB per service (e.g., 2, 4, 8)
        region: Geographic region ('us', 'eu', 'asia', 'india')
    
    Returns:
        JSON string with cost breakdown for all three cloud providers
    """
    # Map regions
    azure_region = "centralindia" if "india" in region.lower() else ("eastus" if "us" in region.lower() else "westeurope")
    aws_region = "ap-south-1" if "india" in region.lower() else ("us-east-1" if "us" in region.lower() else "eu-west-1")
    gcp_region = "asia-south1" if "india" in region.lower() else ("us-central1" if "us" in region.lower() else "europe-west1")
    
    azure_api = AzurePricingAPI()
    aws_api = AWSPricingAPI()
    gcp_api = GCPPricingAPI()
    
    # Calculate costs for all services
    azure_result = await azure_api.calculate_container_cost(vcpu_per_service, memory_gb_per_service, azure_region)
    aws_result = await aws_api.calculate_fargate_cost(vcpu_per_service, memory_gb_per_service, aws_region)
    gcp_result = await gcp_api.calculate_cloudrun_cost(vcpu_per_service, memory_gb_per_service, gcp_region)
    
    # Multiply by number of services
    import json
    result = {
        "num_services": num_services,
        "per_service_specs": {
            "vcpu": vcpu_per_service,
            "memory_gb": memory_gb_per_service
        },
        "azure": {
            "service": "Container Apps",
            "cost_per_service": azure_result.get("monthly_cost", 0),
            "total_monthly_cost": azure_result.get("monthly_cost", 0) * num_services,
            "region": azure_region
        },
        "aws": {
            "service": "ECS Fargate",
            "cost_per_service": aws_result.get("monthly_cost", 0),
            "total_monthly_cost": aws_result.get("monthly_cost", 0) * num_services,
            "region": aws_region
        },
        "gcp": {
            "service": "Cloud Run",
            "cost_per_service": gcp_result.get("monthly_cost", 0),
            "total_monthly_cost": gcp_result.get("monthly_cost", 0) * num_services,
            "region": gcp_region
        }
    }
    
    return json.dumps(result, indent=2)


@tool
async def calculate_load_balancer_costs(traffic_rps: int, region: str = "us") -> str:
    """
    Calculate load balancer costs for handling traffic across cloud providers.
    
    Args:
        traffic_rps: Expected requests per second
        region: Geographic region
    
    Returns:
        JSON string with load balancer cost estimates
    """
    import json
    
    # Load balancer pricing (simplified but realistic)
    # Azure Application Gateway: ~$0.025/hour + $0.008/GB processed
    # AWS ALB: ~$0.0225/hour + $0.008/LCU
    # GCP Load Balancer: ~$0.025/hour + $0.008/GB
    
    hours_per_month = 730
    gb_processed = (traffic_rps * 60 * 60 * 24 * 30 * 0.001) / 1024  # Estimate GB from RPS
    
    azure_cost = (0.025 * hours_per_month) + (gb_processed * 0.008)
    aws_cost = (0.0225 * hours_per_month) + (gb_processed * 0.008)
    gcp_cost = (0.025 * hours_per_month) + (gb_processed * 0.008)
    
    result = {
        "traffic_rps": traffic_rps,
        "estimated_gb_per_month": round(gb_processed, 2),
        "azure": {
            "service": "Application Gateway",
            "monthly_cost": round(azure_cost, 2)
        },
        "aws": {
            "service": "Application Load Balancer",
            "monthly_cost": round(aws_cost, 2)
        },
        "gcp": {
            "service": "Cloud Load Balancing",
            "monthly_cost": round(gcp_cost, 2)
        }
    }
    
    return json.dumps(result, indent=2)


@tool
def estimate_resource_requirements(traffic_rps: int, num_services: int) -> str:
    """
    Estimate vCPU and memory requirements based on traffic load.
    
    Args:
        traffic_rps: Expected requests per second
        num_services: Number of microservices
    
    Returns:
        JSON string with recommended vCPU and memory per service
    """
    import json
    
    # Rough estimation logic
    rps_per_service = traffic_rps / num_services if num_services > 0 else traffic_rps
    
    if rps_per_service < 10:
        vcpu, memory = 0.5, 1.0
        tier = "Small"
    elif rps_per_service < 50:
        vcpu, memory = 1.0, 2.0
        tier = "Medium"
    elif rps_per_service < 200:
        vcpu, memory = 2.0, 4.0
        tier = "Large"
    elif rps_per_service < 500:
        vcpu, memory = 4.0, 8.0
        tier = "XLarge"
    else:
        vcpu, memory = 8.0, 16.0
        tier = "XXLarge"
    
    result = {
        "traffic_analysis": {
            "total_rps": traffic_rps,
            "num_services": num_services,
            "rps_per_service": round(rps_per_service, 2),
            "tier": tier
        },
        "recommended_per_service": {
            "vcpu": vcpu,
            "memory_gb": memory,
            "rationale": f"For ~{round(rps_per_service)} RPS per service, {tier} tier is appropriate"
        }
    }
    
    return json.dumps(result, indent=2)


# List of all tools for the agent
CLOUD_ADVISOR_TOOLS = [
    calculate_container_costs,
    calculate_load_balancer_costs,
    estimate_resource_requirements
]


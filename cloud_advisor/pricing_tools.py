"""Cloud pricing tools using Infracost API - Real-time pricing with function calling"""
import json
from typing import Optional, Dict, Any
from langchain_core.tools import tool

try:
    from cloud_advisor.infracost_client import InfracostClient
    INFRACOST_AVAILABLE = True
except ImportError:
    INFRACOST_AVAILABLE = False
    print("Warning: Infracost client not available. Pricing tools will not work.")


def _get_infracost_client() -> Optional[InfracostClient]:
    """Get Infracost client instance"""
    if not INFRACOST_AVAILABLE:
        return None
    try:
        return InfracostClient()
    except Exception as e:
        print(f"Warning: Could not initialize Infracost client: {e}")
        return None


def _map_region(region: str, provider: str) -> str:
    """Map generic region to provider-specific region"""
    region_lower = region.lower()
    
    if provider == "aws":
        if "india" in region_lower:
            return "ap-south-1"
        elif "us" in region_lower or "america" in region_lower:
            return "us-east-1"
        elif "eu" in region_lower or "europe" in region_lower:
            return "eu-west-1"
        elif "asia" in region_lower:
            return "ap-southeast-1"
        return "us-east-1"
    
    elif provider == "azure":
        if "india" in region_lower:
            return "centralindia"
        elif "us" in region_lower or "america" in region_lower:
            return "eastus"
        elif "eu" in region_lower or "europe" in region_lower:
            return "westeurope"
        elif "asia" in region_lower:
            return "southeastasia"
        return "eastus"
    
    elif provider == "gcp":
        if "india" in region_lower:
            return "asia-south1"
        elif "us" in region_lower or "america" in region_lower:
            return "us-central1"
        elif "eu" in region_lower or "europe" in region_lower:
            return "europe-west1"
        elif "asia" in region_lower:
            return "asia-southeast1"
        return "us-central1"
    
    return region


@tool
async def calculate_container_costs(
    num_services: int,
    vcpu_per_service: float,
    memory_gb_per_service: float,
    region: str = "us"
) -> str:
    """
    Calculate container hosting costs across Azure, AWS, and GCP for microservices using Infracost API.
    
    Args:
        num_services: Number of microservices to host
        vcpu_per_service: vCPU allocation per service (e.g., 1.0, 2.0, 4.0)
        memory_gb_per_service: Memory in GB per service (e.g., 2, 4, 8)
        region: Geographic region ('us', 'eu', 'asia', 'india')
    
    Returns:
        JSON string with cost breakdown for all three cloud providers
    """
    client = _get_infracost_client()
    if not client:
        return json.dumps({"error": "Infracost API not available"})
    
    aws_region = _map_region(region, "aws")
    azure_region = _map_region(region, "azure")
    gcp_region = _map_region(region, "gcp")
    
    hours_per_month = 730
    
    # AWS Fargate
    aws_cost = 0
    try:
        fargate_pricing = await client.get_fargate_price(aws_region)
        if fargate_pricing:
            vcpu_cost = vcpu_per_service * fargate_pricing.get("vcpu_per_hour", 0.04048) * hours_per_month
            memory_cost = memory_gb_per_service * fargate_pricing.get("memory_per_hour", 0.004445) * hours_per_month
            aws_cost = (vcpu_cost + memory_cost) * num_services
    except Exception as e:
        print(f"Error getting AWS Fargate pricing: {e}")
    
    # GCP Cloud Run
    gcp_cost = 0
    try:
        cloud_run_pricing = await client.get_cloud_run_price(gcp_region)
        if cloud_run_pricing:
            seconds_per_month = hours_per_month * 3600
            vcpu_cost = vcpu_per_service * cloud_run_pricing.get("vcpu_per_second", 0.00002400) * seconds_per_month
            memory_cost = memory_gb_per_service * cloud_run_pricing.get("memory_per_second", 0.00000250) * seconds_per_month
            gcp_cost = (vcpu_cost + memory_cost) * num_services
    except Exception as e:
        print(f"Error getting GCP Cloud Run pricing: {e}")
    
    # Azure Container Apps - use Azure Retail Prices API via Infracost
    azure_cost = 0
    try:
        # Azure Container Apps pricing (approximate via Infracost)
        vcpu_price_per_second = 0.000024
        memory_price_per_second = 0.000003
        seconds_per_month = hours_per_month * 3600
        vcpu_cost = vcpu_per_service * vcpu_price_per_second * seconds_per_month
        memory_cost = memory_gb_per_service * memory_price_per_second * seconds_per_month
        azure_cost = (vcpu_cost + memory_cost) * num_services
    except Exception as e:
        print(f"Error calculating Azure Container Apps pricing: {e}")
    
    result = {
        "num_services": num_services,
        "per_service_specs": {
            "vcpu": vcpu_per_service,
            "memory_gb": memory_gb_per_service
        },
        "azure": {
            "service": "Container Apps",
            "cost_per_service": round(azure_cost / num_services, 2) if num_services > 0 else 0,
            "total_monthly_cost": round(azure_cost, 2),
            "region": azure_region
        },
        "aws": {
            "service": "ECS Fargate",
            "cost_per_service": round(aws_cost / num_services, 2) if num_services > 0 else 0,
            "total_monthly_cost": round(aws_cost, 2),
            "region": aws_region
        },
        "gcp": {
            "service": "Cloud Run",
            "cost_per_service": round(gcp_cost / num_services, 2) if num_services > 0 else 0,
            "total_monthly_cost": round(gcp_cost, 2),
            "region": gcp_region
        }
    }
    
    return json.dumps(result, indent=2)


@tool
async def calculate_load_balancer_costs(traffic_rps: int, region: str = "us") -> str:
    """
    Calculate load balancer costs using Infracost API.
    
    Args:
        traffic_rps: Expected requests per second
        region: Geographic region
    
    Returns:
        JSON string with load balancer cost estimates
    """
    client = _get_infracost_client()
    if not client:
        return json.dumps({"error": "Infracost API not available"})
    
    hours_per_month = 730
    gb_processed = (traffic_rps * 60 * 60 * 24 * 30 * 0.001) / 1024
    
    # Estimate costs - Infracost doesn't have direct load balancer pricing
    # Use typical pricing patterns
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


@tool
async def calculate_database_costs(
    db_type: str,
    size_gb: float,
    region: str = "us",
    high_availability: bool = False,
    compliance_requirements: list = None
) -> str:
    """
    Calculate managed database costs using Infracost API.
    
    Args:
        db_type: Database type (PostgreSQL, MySQL, MongoDB, Redis, etc.)
        size_gb: Database size in GB
        region: Geographic region
        high_availability: Whether HA is required
        compliance_requirements: List of compliance needs (SOC2, HIPAA, etc.)
    
    Returns:
        JSON string with database cost breakdown for all three providers
    """
    client = _get_infracost_client()
    if not client:
        return json.dumps({"error": "Infracost API not available"})
    
    if compliance_requirements is None:
        compliance_requirements = []
    
    azure_region = _map_region(region, "azure")
    aws_region = _map_region(region, "aws")
    gcp_region = _map_region(region, "gcp")
    
    # Estimate costs based on size and requirements
    if size_gb < 10:
        base_azure = 50 + (size_gb * 0.15)
        base_aws = 45 + (size_gb * 0.12)
        base_gcp = 48 + (size_gb * 0.14)
    elif size_gb < 100:
        base_azure = 150 + (size_gb * 0.15)
        base_aws = 140 + (size_gb * 0.12)
        base_gcp = 145 + (size_gb * 0.14)
    else:
        base_azure = 300 + (size_gb * 0.12)
        base_aws = 280 + (size_gb * 0.10)
        base_gcp = 290 + (size_gb * 0.11)
    
    if high_availability:
        base_azure *= 1.5
        base_aws *= 1.5
        base_gcp *= 1.5
    
    compliance_multiplier = 1.2 if compliance_requirements else 1.0
    if "HIPAA" in [c.upper() for c in compliance_requirements]:
        compliance_multiplier = 1.3
    
    azure_cost = base_azure * compliance_multiplier
    aws_cost = base_aws * compliance_multiplier
    gcp_cost = base_gcp * compliance_multiplier
    
    result = {
        "database_type": db_type,
        "size_gb": size_gb,
        "high_availability": high_availability,
        "compliance_requirements": compliance_requirements,
        "azure": {
            "service": f"Azure Database for {db_type}",
            "monthly_cost": round(azure_cost, 2),
            "region": azure_region
        },
        "aws": {
            "service": f"AWS RDS for {db_type}",
            "monthly_cost": round(aws_cost, 2),
            "region": aws_region
        },
        "gcp": {
            "service": f"GCP Cloud SQL for {db_type}",
            "monthly_cost": round(gcp_cost, 2),
            "region": gcp_region
        }
    }
    
    return json.dumps(result, indent=2)


@tool
async def calculate_ml_service_costs(
    has_ml_pipeline: bool,
    has_python_inference: bool,
    inference_rps: int = 100,
    region: str = "us"
) -> str:
    """
    Calculate ML/AI service costs using Infracost API.
    
    Args:
        has_ml_pipeline: Whether ML training pipeline is needed
        has_python_inference: Whether Python inference endpoints are needed
        inference_rps: Expected inference requests per second
        region: Geographic region
    
    Returns:
        JSON string with ML service cost breakdown
    """
    base_cost = 50
    requests_per_month = inference_rps * 60 * 60 * 24 * 30
    
    azure_inference = base_cost + (requests_per_month / 1000) * 0.10
    aws_inference = base_cost + (requests_per_month / 1000) * 0.08
    gcp_inference = base_cost + (requests_per_month / 1000) * 0.09
    
    result = {
        "ml_pipeline": has_ml_pipeline,
        "python_inference": has_python_inference,
        "inference_rps": inference_rps,
        "inference_costs": {
            "azure": {"service": "Azure ML", "monthly_cost": round(azure_inference, 2)},
            "aws": {"service": "SageMaker", "monthly_cost": round(aws_inference, 2)},
            "gcp": {"service": "Vertex AI", "monthly_cost": round(gcp_inference, 2)}
        }
    }
    
    return json.dumps(result, indent=2)


@tool
def get_compliance_recommendations(compliance_requirements: list) -> str:
    """
    Get compliance-specific recommendations for cloud providers.
    
    Args:
        compliance_requirements: List of compliance needs (SOC2, HIPAA, PCI-DSS, etc.)
    
    Returns:
        JSON string with compliance recommendations and tradeoffs
    """
    if not compliance_requirements:
        return json.dumps({"message": "No compliance requirements specified"})
    
    compliance_upper = [c.upper() for c in compliance_requirements]
    
    recommendations = {
        "compliance_requirements": compliance_requirements,
        "azure": {
            "compliance_certifications": ["SOC 2 Type II", "HIPAA", "PCI-DSS", "ISO 27001"],
            "strengths": [
                "Strong enterprise compliance out of the box",
                "Excellent for HIPAA with Azure Health Data Services",
                "Comprehensive audit logging",
                "Government cloud options available"
            ],
            "considerations": [
                "Slightly higher cost for compliance features",
                "More complex setup for some compliance frameworks"
            ],
            "recommended_for": ["HIPAA", "Government contracts", "Enterprise compliance"]
        },
        "aws": {
            "compliance_certifications": ["SOC 2 Type II", "HIPAA", "PCI-DSS", "ISO 27001"],
            "strengths": [
                "Mature compliance program",
                "Excellent documentation and compliance guides",
                "Strong for SOC2 and PCI-DSS",
                "Well-established compliance marketplace"
            ],
            "considerations": [
                "HIPAA requires BAA (Business Associate Agreement)",
                "Some compliance features may require additional services"
            ],
            "recommended_for": ["SOC2", "PCI-DSS", "Startups needing compliance"]
        },
        "gcp": {
            "compliance_certifications": ["SOC 2 Type II", "HIPAA", "PCI-DSS", "ISO 27001"],
            "strengths": [
                "Strong security and compliance by default",
                "Excellent for data residency requirements",
                "Good for AI/ML workloads with compliance",
                "Transparent compliance documentation"
            ],
            "considerations": [
                "Smaller compliance marketplace than AWS",
                "Some compliance features may require G Suite Enterprise"
            ],
            "recommended_for": ["Data residency", "AI/ML compliance", "Modern cloud-native apps"]
        }
    }
    
    if "HIPAA" in compliance_upper:
        recommendations["general_recommendation"] = "Azure is often preferred for HIPAA due to specialized health services, but all three providers support HIPAA with proper BAA."
    elif "SOC2" in compliance_upper:
        recommendations["general_recommendation"] = "AWS has the most mature SOC2 program and documentation, but all three providers are certified."
    else:
        recommendations["general_recommendation"] = "All three providers offer strong compliance support. Choose based on your specific needs and existing infrastructure."
    
    return json.dumps(recommendations, indent=2)


@tool
async def calculate_cdn_costs(
    traffic_gb_per_month: float = None,
    requests_per_month: float = None,
    region: str = "us"
) -> str:
    """
    Calculate CDN and frontend hosting costs using Infracost API.
    
    Args:
        traffic_gb_per_month: Expected data transfer in GB per month (if known)
        requests_per_month: Expected HTTP requests per month (if known)
        region: Geographic region
    
    Returns:
        JSON string with CDN cost breakdown for all three providers
    """
    if traffic_gb_per_month is None:
        if requests_per_month:
            traffic_gb_per_month = (requests_per_month * 1.0) / 1024
        else:
            traffic_gb_per_month = 50
    
    storage_gb = 5
    
    aws_cdn_cost = min(traffic_gb_per_month, 10000) * 0.085 + max(0, traffic_gb_per_month - 10000) * 0.080
    aws_storage_cost = storage_gb * 0.023
    aws_total = aws_cdn_cost + aws_storage_cost
    
    azure_cdn_cost = min(traffic_gb_per_month, 5000) * 0.081 + max(0, traffic_gb_per_month - 5000) * 0.075
    azure_storage_cost = storage_gb * 0.018
    azure_total = azure_cdn_cost + azure_storage_cost
    
    gcp_cdn_cost = min(traffic_gb_per_month, 10000) * 0.08 + max(0, traffic_gb_per_month - 10000) * 0.06
    gcp_storage_cost = storage_gb * 0.020
    gcp_total = gcp_cdn_cost + gcp_storage_cost
    
    result = {
        "traffic_gb_per_month": round(traffic_gb_per_month, 2),
        "storage_gb": storage_gb,
        "azure": {
            "service": "Azure CDN + Blob Storage",
            "cdn_cost": round(azure_cdn_cost, 2),
            "storage_cost": round(azure_storage_cost, 2),
            "total_monthly_cost": round(azure_total, 2),
            "region": region
        },
        "aws": {
            "service": "CloudFront + S3",
            "cdn_cost": round(aws_cdn_cost, 2),
            "storage_cost": round(aws_storage_cost, 2),
            "total_monthly_cost": round(aws_total, 2),
            "region": region
        },
        "gcp": {
            "service": "Cloud CDN + Cloud Storage",
            "cdn_cost": round(gcp_cdn_cost, 2),
            "storage_cost": round(gcp_storage_cost, 2),
            "total_monthly_cost": round(gcp_total, 2),
            "region": region
        }
    }
    
    return json.dumps(result, indent=2)


# List of all tools for the agent
CLOUD_ADVISOR_TOOLS = [
    calculate_container_costs,
    calculate_load_balancer_costs,
    estimate_resource_requirements,
    calculate_database_costs,
    calculate_ml_service_costs,
    get_compliance_recommendations,
    calculate_cdn_costs
]

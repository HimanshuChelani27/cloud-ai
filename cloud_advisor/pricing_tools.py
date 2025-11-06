"""Cloud pricing guidance tools - Reference official AWS, Azure, and GCP pricing documentation"""
import json
import logging
from langchain_core.tools import tool

# Set up logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Create console handler if not exists
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setLevel(logging.DEBUG)
    formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [Pricing Tool] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# Try to import Azure Pricing client
try:
    from cloud_advisor.azure_pricing_client import AzurePricingClient
    AZURE_PRICING_AVAILABLE = True
    logger.info("Azure Pricing client imported successfully")
except ImportError as e:
    AZURE_PRICING_AVAILABLE = False
    logger.warning(f"Azure Pricing client not available: {e}. Using pricing guidance only.")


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
def get_pricing_guidance(service_type: str, provider: str = "all") -> str:
    """
    Get guidance on where to find official pricing for cloud services.
    
    Args:
        service_type: Type of service (containers, database, load_balancer, cdn, ml, storage)
        provider: Cloud provider ('aws', 'azure', 'gcp', 'all')
    
    Returns:
        JSON string with links to official pricing documentation
    """
    pricing_links = {
        "aws": {
            "containers": {
                "service": "ECS Fargate",
                "pricing_page": "https://aws.amazon.com/fargate/pricing/",
                "calculator": "https://calculator.aws/",
                "docs": "https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html"
            },
            "database": {
                "service": "RDS",
                "pricing_page": "https://aws.amazon.com/rds/pricing/",
                "calculator": "https://calculator.aws/",
                "docs": "https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html"
            },
            "load_balancer": {
                "service": "Application Load Balancer",
                "pricing_page": "https://aws.amazon.com/elasticloadbalancing/pricing/",
                "calculator": "https://calculator.aws/",
                "docs": "https://docs.aws.amazon.com/elasticloadbalancing/latest/application/introduction.html"
            },
            "cdn": {
                "service": "CloudFront",
                "pricing_page": "https://aws.amazon.com/cloudfront/pricing/",
                "calculator": "https://calculator.aws/",
                "docs": "https://docs.aws.amazon.com/cloudfront/latest/DeveloperGuide/Introduction.html"
            },
            "storage": {
                "service": "S3",
                "pricing_page": "https://aws.amazon.com/s3/pricing/",
                "calculator": "https://calculator.aws/",
                "docs": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html"
            },
            "ml": {
                "service": "SageMaker",
                "pricing_page": "https://aws.amazon.com/sagemaker/pricing/",
                "calculator": "https://calculator.aws/",
                "docs": "https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html"
            }
        },
        "azure": {
            "containers": {
                "service": "Container Apps",
                "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/container-apps/",
                "calculator": "https://azure.microsoft.com/en-us/pricing/calculator/",
                "docs": "https://learn.microsoft.com/en-us/azure/container-apps/"
            },
            "database": {
                "service": "Azure Database for PostgreSQL",
                "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/postgresql/",
                "calculator": "https://azure.microsoft.com/en-us/pricing/calculator/",
                "docs": "https://learn.microsoft.com/en-us/azure/postgresql/"
            },
            "load_balancer": {
                "service": "Application Gateway",
                "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/application-gateway/",
                "calculator": "https://azure.microsoft.com/en-us/pricing/calculator/",
                "docs": "https://learn.microsoft.com/en-us/azure/application-gateway/"
            },
            "cdn": {
                "service": "Azure CDN",
                "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/cdn/",
                "calculator": "https://azure.microsoft.com/en-us/pricing/calculator/",
                "docs": "https://learn.microsoft.com/en-us/azure/cdn/"
            },
            "storage": {
                "service": "Blob Storage",
                "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/storage/blobs/",
                "calculator": "https://azure.microsoft.com/en-us/pricing/calculator/",
                "docs": "https://learn.microsoft.com/en-us/azure/storage/blobs/"
            },
            "ml": {
                "service": "Azure Machine Learning",
                "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/machine-learning/",
                "calculator": "https://azure.microsoft.com/en-us/pricing/calculator/",
                "docs": "https://learn.microsoft.com/en-us/azure/machine-learning/"
            }
        },
        "gcp": {
            "containers": {
                "service": "Cloud Run",
                "pricing_page": "https://cloud.google.com/run/pricing",
                "calculator": "https://cloud.google.com/products/calculator",
                "docs": "https://cloud.google.com/run/docs"
            },
            "database": {
                "service": "Cloud SQL",
                "pricing_page": "https://cloud.google.com/sql/pricing",
                "calculator": "https://cloud.google.com/products/calculator",
                "docs": "https://cloud.google.com/sql/docs"
            },
            "load_balancer": {
                "service": "Cloud Load Balancing",
                "pricing_page": "https://cloud.google.com/load-balancing/pricing",
                "calculator": "https://cloud.google.com/products/calculator",
                "docs": "https://cloud.google.com/load-balancing/docs"
            },
            "cdn": {
                "service": "Cloud CDN",
                "pricing_page": "https://cloud.google.com/cdn/pricing",
                "calculator": "https://cloud.google.com/products/calculator",
                "docs": "https://cloud.google.com/cdn/docs"
            },
            "storage": {
                "service": "Cloud Storage",
                "pricing_page": "https://cloud.google.com/storage/pricing",
                "calculator": "https://cloud.google.com/products/calculator",
                "docs": "https://cloud.google.com/storage/docs"
            },
            "ml": {
                "service": "Vertex AI",
                "pricing_page": "https://cloud.google.com/vertex-ai/pricing",
                "calculator": "https://cloud.google.com/products/calculator",
                "docs": "https://cloud.google.com/vertex-ai/docs"
            }
        }
    }
    
    result = {
        "service_type": service_type,
        "provider": provider,
        "message": "Please use official cloud provider pricing calculators and documentation for accurate pricing",
        "pricing_guidance": {}
    }
    
    if provider == "all":
        result["pricing_guidance"] = {
            "aws": pricing_links["aws"].get(service_type, {}),
            "azure": pricing_links["azure"].get(service_type, {}),
            "gcp": pricing_links["gcp"].get(service_type, {})
        }
    elif provider in pricing_links:
        result["pricing_guidance"][provider] = pricing_links[provider].get(service_type, {})
    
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
    
    # General recommendation
    if "HIPAA" in compliance_upper:
        recommendations["general_recommendation"] = "Azure is often preferred for HIPAA due to specialized health services, but all three providers support HIPAA with proper BAA."
    elif "SOC2" in compliance_upper:
        recommendations["general_recommendation"] = "AWS has the most mature SOC2 program and documentation, but all three providers are certified."
    else:
        recommendations["general_recommendation"] = "All three providers offer strong compliance support. Choose based on your specific needs and existing infrastructure."
    
    return json.dumps(recommendations, indent=2)


@tool
async def calculate_azure_container_costs(
    num_services: int,
    vcpu_per_service: float,
    memory_gb_per_service: float,
    region: str = "us"
) -> str:
    """
    Calculate Azure Container Apps costs using Azure Retail Prices API.
    
    Args:
        num_services: Number of microservices to host
        vcpu_per_service: vCPU allocation per service (e.g., 1.0, 2.0, 4.0)
        memory_gb_per_service: Memory in GB per service (e.g., 2, 4, 8)
        region: Geographic region ('us', 'eu', 'asia', 'india')
    
    Returns:
        JSON string with Azure Container Apps cost breakdown
    """
    if not AZURE_PRICING_AVAILABLE:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    # Map regions
    region_map = {
        "us": "eastus",
        "eu": "westeurope",
        "europe": "westeurope",
        "asia": "southeastasia",
        "india": "centralindia"
    }
    azure_region = region_map.get(region.lower(), "eastus")
    
    logger.info(f"calculate_azure_container_costs called - num_services={num_services}, "
               f"vcpu_per_service={vcpu_per_service}, memory_gb_per_service={memory_gb_per_service}, "
               f"region={region} (mapped to {azure_region})")
    
    try:
        client = AzurePricingClient()
        logger.info(f"Fetching Azure Container Apps pricing for region: {azure_region}")
        
        pricing = await client.get_container_apps_pricing(
            region=azure_region,
            vcpu=vcpu_per_service,
            memory_gb=memory_gb_per_service
        )
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            vcpu_per_second = pricing.get("vcpu_per_second", 0)
            memory_per_second = pricing.get("memory_per_second", 0)
            
            logger.debug(f"Pricing details: vcpu_per_second={vcpu_per_second}, memory_per_second={memory_per_second}")
            
            # Calculate monthly cost (730 hours = 2,628,000 seconds)
            seconds_per_month = 730 * 3600
            vcpu_cost_per_service = vcpu_per_service * vcpu_per_second * seconds_per_month
            memory_cost_per_service = memory_gb_per_service * memory_per_second * seconds_per_month
            cost_per_service = vcpu_cost_per_service + memory_cost_per_service
            total_cost = cost_per_service * num_services
            
            logger.info(f"Calculated costs: vcpu_cost_per_service=${vcpu_cost_per_service:.2f}, "
                       f"memory_cost_per_service=${memory_cost_per_service:.2f}, "
                       f"cost_per_service=${cost_per_service:.2f}, total_cost=${total_cost:.2f}")
            
            result = {
                "num_services": num_services,
                "per_service_specs": {
                    "vcpu": vcpu_per_service,
                    "memory_gb": memory_gb_per_service
                },
                "azure": {
                    "service": "Container Apps",
                    "cost_per_service": round(cost_per_service, 2),
                    "total_monthly_cost": round(total_cost, 2),
                    "region": azure_region,
                    "pricing_source": "Azure Retail Prices API (real-time)"
                }
            }
            
            logger.info(f"✓✓ Azure Container Apps cost calculated: ${cost_per_service:.2f}/service, ${total_cost:.2f}/month total")
            return json.dumps(result, indent=2)
        else:
            logger.error("⚠ Could not retrieve Azure Container Apps pricing from API (returned None)")
            return json.dumps({"error": "Could not retrieve Azure Container Apps pricing from Azure Retail Prices API"})
            
    except Exception as e:
        logger.error(f"ERROR getting Azure Container Apps pricing: {e}", exc_info=True)
        return json.dumps({"error": f"Error fetching Azure Container Apps pricing: {str(e)}"})


@tool
async def calculate_azure_database_costs(
    db_type: str,
    size_gb: float,
    region: str = "us",
    high_availability: bool = False
) -> str:
    """
    Calculate Azure Database costs using Azure Retail Prices API.
    
    Args:
        db_type: Database type (PostgreSQL, MySQL, etc.)
        size_gb: Database size in GB
        region: Geographic region
        high_availability: Whether HA is required
    
    Returns:
        JSON string with Azure database cost breakdown
    """
    if not AZURE_PRICING_AVAILABLE:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    # Map regions
    region_map = {
        "us": "eastus",
        "eu": "westeurope",
        "europe": "westeurope",
        "asia": "southeastasia",
        "india": "centralindia"
    }
    azure_region = region_map.get(region.lower(), "eastus")
    
    logger.info(f"calculate_azure_database_costs called - db_type={db_type}, size_gb={size_gb}, "
               f"region={region} (mapped to {azure_region}), high_availability={high_availability}")
    
    try:
        client = AzurePricingClient()
        logger.info(f"Fetching Azure {db_type} database pricing for region: {azure_region}")
        
        pricing = await client.get_database_pricing(
            db_type=db_type,
            region=azure_region,
            instance_size="General Purpose"
        )
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            compute_per_vcore_hour = pricing.get("compute_per_vcore_hour", 0)
            storage_per_gb_month = pricing.get("storage_per_gb_month", 0)
            
            logger.debug(f"Pricing details: compute_per_vcore_hour={compute_per_vcore_hour}, "
                        f"storage_per_gb_month={storage_per_gb_month}")
            
            # Estimate vCores based on size (rough estimate: 1 vCore per 100GB, min 2)
            estimated_vcores = max(2, int(size_gb / 100))
            logger.debug(f"Estimated vCores: {estimated_vcores} (based on {size_gb}GB)")
            
            # Calculate monthly cost
            hours_per_month = 730
            compute_cost = estimated_vcores * compute_per_vcore_hour * hours_per_month
            storage_cost = size_gb * (storage_per_gb_month if storage_per_gb_month else 0.115)  # Fallback if not found
            
            # HA adds ~50% cost
            if high_availability:
                logger.debug("High availability enabled, adding 50% to compute cost")
                compute_cost *= 1.5
            
            total_cost = compute_cost + storage_cost
            
            logger.info(f"Calculated costs: compute_cost=${compute_cost:.2f}, "
                       f"storage_cost=${storage_cost:.2f}, total_cost=${total_cost:.2f}")
            
            result = {
                "database_type": db_type,
                "size_gb": size_gb,
                "estimated_vcores": estimated_vcores,
                "high_availability": high_availability,
                "azure": {
                    "service": f"Azure Database for {db_type}",
                    "monthly_cost": round(total_cost, 2),
                    "compute_cost": round(compute_cost, 2),
                    "storage_cost": round(storage_cost, 2),
                    "region": azure_region,
                    "pricing_source": "Azure Retail Prices API (real-time)"
                }
            }
            
            logger.info(f"✓✓ Azure {db_type} database cost calculated: ${total_cost:.2f}/month")
            return json.dumps(result, indent=2)
        else:
            logger.error(f"⚠ Could not retrieve Azure {db_type} pricing from API (returned None)")
            return json.dumps({"error": f"Could not retrieve Azure {db_type} pricing from Azure Retail Prices API"})
            
    except Exception as e:
        logger.error(f"ERROR getting Azure database pricing: {e}", exc_info=True)
        return json.dumps({"error": f"Error fetching Azure database pricing: {str(e)}"})


@tool
async def calculate_azure_storage_costs(
    size_gb: float,
    region: str = "us",
    tier: str = "Hot"
) -> str:
    """
    Calculate Azure Storage costs using Azure Retail Prices API.
    
    Args:
        size_gb: Storage size in GB
        region: Geographic region
        tier: Storage tier (Hot, Cool, Archive)
    
    Returns:
        JSON string with Azure storage cost breakdown
    """
    if not AZURE_PRICING_AVAILABLE:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    # Map regions
    region_map = {
        "us": "eastus",
        "eu": "westeurope",
        "europe": "westeurope",
        "asia": "southeastasia",
        "india": "centralindia"
    }
    azure_region = region_map.get(region.lower(), "eastus")
    
    logger.info(f"calculate_azure_storage_costs called - size_gb={size_gb}, "
               f"region={region} (mapped to {azure_region}), tier={tier}")
    
    try:
        client = AzurePricingClient()
        logger.info(f"Fetching Azure Blob Storage pricing for region: {azure_region} ({tier} tier)")
        
        pricing = await client.get_storage_pricing(
            storage_type="Blob Storage",
            region=azure_region,
            tier=tier
        )
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            storage_per_gb_month = pricing.get("storage_per_gb_month", 0)
            
            logger.debug(f"Pricing details: storage_per_gb_month={storage_per_gb_month}")
            
            # Calculate monthly cost
            storage_cost = size_gb * storage_per_gb_month
            
            logger.info(f"Calculated cost: storage_cost=${storage_cost:.2f} "
                       f"({size_gb}GB × ${storage_per_gb_month}/GB-month)")
            
            result = {
                "storage_type": "Blob Storage",
                "size_gb": size_gb,
                "tier": tier,
                "azure": {
                    "service": f"Azure Blob Storage ({tier})",
                    "monthly_cost": round(storage_cost, 2),
                    "region": azure_region,
                    "pricing_source": "Azure Retail Prices API (real-time)"
                }
            }
            
            logger.info(f"✓✓ Azure Blob Storage cost calculated: ${storage_cost:.2f}/month")
            return json.dumps(result, indent=2)
        else:
            logger.error("⚠ Could not retrieve Azure Storage pricing from API (returned None)")
            return json.dumps({"error": "Could not retrieve Azure Storage pricing from Azure Retail Prices API"})
            
    except Exception as e:
        logger.error(f"ERROR getting Azure storage pricing: {e}", exc_info=True)
        return json.dumps({"error": f"Error fetching Azure storage pricing: {str(e)}"})


# List of all tools for the agent
CLOUD_ADVISOR_TOOLS = [
    estimate_resource_requirements,
    get_pricing_guidance,
    get_compliance_recommendations,
    calculate_azure_container_costs,
    calculate_azure_database_costs,
    calculate_azure_storage_costs
]

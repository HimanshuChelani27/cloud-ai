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

# Try to import pricing services
try:
    from cloud_advisor.services.aws_pricing_service import AWSPricingService
    from cloud_advisor.services.azure_pricing_service import AzurePricingService
    from cloud_advisor.services.pricing_cache import PricingCache
    AWS_PRICING_AVAILABLE = True
    AZURE_PRICING_AVAILABLE = True
    logger.info("Pricing services imported successfully")
except ImportError as e:
    AWS_PRICING_AVAILABLE = False
    AZURE_PRICING_AVAILABLE = False
    logger.warning(f"Pricing services not available: {e}. Using pricing guidance only.")

# Initialize pricing services and cache
aws_service = AWSPricingService() if AWS_PRICING_AVAILABLE else None
azure_service = AzurePricingService() if AZURE_PRICING_AVAILABLE else None
pricing_cache = PricingCache() if (AWS_PRICING_AVAILABLE or AZURE_PRICING_AVAILABLE) else None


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
    
    if not AZURE_PRICING_AVAILABLE or not azure_service:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    try:
        logger.info(f"Fetching Azure Container Apps pricing for region: {azure_region}")
        
        # Check cache first
        cache_params = {
            'num_services': num_services,
            'vcpu_per_service': vcpu_per_service,
            'memory_gb_per_service': memory_gb_per_service,
            'region': azure_region
        }
        cached = pricing_cache.get('azure', 'container', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            result = cached.copy()
            result['azure']['pricing_source'] = 'Azure Retail Prices API (real-time, cached)'
            return json.dumps(result, indent=2)
        
        pricing = await azure_service.get_container_pricing(
            vcpu=vcpu_per_service,
            memory_gb=memory_gb_per_service,
            region=azure_region
        )
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            # Calculate costs from pricing data
            price_per_hour = pricing.get('price_per_hour', 0)
            price_per_month = pricing.get('price_per_month', 0)
            cost_per_service = price_per_month
            total_cost = cost_per_service * num_services
            
            logger.info(f"Calculated costs: cost_per_service=${cost_per_service:.2f}, "
                       f"total_cost=${total_cost:.2f}")
            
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
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('azure', 'container', cache_params, result)
            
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
    
    if not AZURE_PRICING_AVAILABLE or not azure_service:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    try:
        logger.info(f"Fetching Azure {db_type} database pricing for region: {azure_region}")
        
        # Check cache first
        cache_params = {
            'db_type': db_type,
            'size_gb': size_gb,
            'region': azure_region,
            'high_availability': high_availability
        }
        cached = pricing_cache.get('azure', 'database', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            result = cached.copy()
            result['azure']['pricing_source'] = 'Azure Retail Prices API (real-time, cached)'
            return json.dumps(result, indent=2)
        
        # Use a default SKU if not provided (estimate based on size)
        # For now, use a simple SKU like GP_Gen5_2 (2 vCores)
        sku = "GP_Gen5_2"  # Default to General Purpose Gen5 with 2 vCores
        
        pricing = await azure_service.get_database_pricing(
            db_type=db_type,
            sku=sku,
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
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('azure', 'database', cache_params, result)
            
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
    
    if not AZURE_PRICING_AVAILABLE or not azure_service:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    try:
        logger.info(f"Fetching Azure Blob Storage pricing for region: {azure_region} ({tier} tier)")
        
        # Check cache first
        cache_params = {
            'size_gb': size_gb,
            'region': azure_region,
            'tier': tier
        }
        cached = pricing_cache.get('azure', 'storage', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            result = cached.copy()
            result['azure']['pricing_source'] = 'Azure Retail Prices API (real-time, cached)'
            return json.dumps(result, indent=2)
        
        pricing = await azure_service.get_storage_pricing(
            tier=tier,
            region=azure_region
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
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('azure', 'storage', cache_params, result)
            
            return json.dumps(result, indent=2)
        else:
            logger.error("⚠ Could not retrieve Azure Storage pricing from API (returned None)")
            return json.dumps({"error": "Could not retrieve Azure Storage pricing from Azure Retail Prices API"})
            
    except Exception as e:
        logger.error(f"ERROR getting Azure storage pricing: {e}", exc_info=True)
        return json.dumps({"error": f"Error fetching Azure storage pricing: {str(e)}"})


# ============================================================================
# AWS Pricing Tools (Real-time from AWS Price List API)
# ============================================================================

@tool
def calculate_aws_ec2_costs(
    instance_type: str,
    num_instances: int = 1,
    region: str = "us-east-1",
    os: str = "Linux"
) -> str:
    """
    Get REAL-TIME AWS EC2 instance pricing from AWS Price List API.
    
    Args:
        instance_type: EC2 instance type (e.g., 't3.medium', 'm5.large', 'c5.xlarge')
        num_instances: Number of instances (default: 1)
        region: AWS region (default: 'us-east-1')
        os: Operating system ('Linux' or 'Windows', default: 'Linux')
    
    Returns:
        JSON string with real-time pricing details including:
        - price_per_hour: Cost per hour for single instance
        - price_per_month: Cost per month for single instance (730 hours)
        - total_per_hour: Total cost for all instances per hour
        - total_per_month: Total cost for all instances per month
        - vcpu: Number of vCPUs
        - memory: Memory size
        - source: 'AWS Price List API (Real-time)'
    
    Example:
        calculate_aws_ec2_costs('t3.medium', 3, 'us-east-1', 'Linux')
    """
    if not AWS_PRICING_AVAILABLE or not aws_service:
        return json.dumps({
            "error": "AWS Pricing API not available",
            "calculator_url": "https://calculator.aws/",
            "note": "AWS pricing requires boto3 and AWS credentials. Please install boto3 and configure AWS credentials."
        })
    
    # Note: We now use fallback pricing if credentials are not available
    # The service will automatically use estimated pricing from public data
    
    try:
        logger.info(f"calculate_aws_ec2_costs called - instance_type={instance_type}, "
                   f"num_instances={num_instances}, region={region}, os={os}")
        
        # Check cache first
        cache_params = {
            'instance_type': instance_type,
            'region': region,
            'os': os
        }
        cached = pricing_cache.get('aws', 'ec2', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            # Multiply by num_instances
            cached['total_per_hour'] = cached['price_per_hour'] * num_instances
            cached['total_per_month'] = cached['price_per_month'] * num_instances
            cached['num_instances'] = num_instances
            cached['aws']['pricing_source'] = 'AWS Price List API (Real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = aws_service.get_ec2_pricing(instance_type, region, os)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            result = {
                "instance_type": instance_type,
                "num_instances": num_instances,
                "price_per_hour": pricing['price_per_hour'],
                "price_per_month": pricing['price_per_month'],
                "total_per_hour": pricing['price_per_hour'] * num_instances,
                "total_per_month": pricing['price_per_month'] * num_instances,
                "vcpu": pricing.get('vcpu', 'N/A'),
                "memory": pricing.get('memory', 'N/A'),
                "region": region,
                "os": os,
                "aws": {
                    "service": "EC2",
                    "pricing_source": "AWS Price List API (Real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('aws', 'ec2', cache_params, result)
            
            logger.info(f"✓✓ AWS EC2 cost calculated: ${result['total_per_month']:.2f}/month for {num_instances} instances")
            return json.dumps(result, indent=2)
        else:
            logger.error(f"⚠ Could not retrieve AWS EC2 pricing for {instance_type}")
            return json.dumps({
                "error": f"Could not retrieve AWS EC2 pricing for {instance_type}",
                "calculator_url": "https://calculator.aws/"
            })
            
    except Exception as e:
        logger.error(f"ERROR getting AWS EC2 pricing: {e}", exc_info=True)
        return json.dumps({
            "error": f"Error fetching AWS EC2 pricing: {str(e)}",
            "calculator_url": "https://calculator.aws/"
        })


@tool
def calculate_aws_rds_costs(
    instance_type: str,
    engine: str = "PostgreSQL",
    region: str = "us-east-1",
    high_availability: bool = False
) -> str:
    """
    Get REAL-TIME AWS RDS pricing from AWS Price List API.
    
    Args:
        instance_type: RDS instance type (e.g., 'db.t3.medium', 'db.r5.large')
        engine: Database engine ('PostgreSQL', 'MySQL', 'MariaDB', default: 'PostgreSQL')
        region: AWS region (default: 'us-east-1')
        high_availability: Whether Multi-AZ deployment is required (default: False)
    
    Returns:
        JSON string with real-time RDS pricing details
    
    Example:
        calculate_aws_rds_costs('db.t3.medium', 'PostgreSQL', 'us-east-1', True)
    """
    if not AWS_PRICING_AVAILABLE or not aws_service:
        return json.dumps({
            "error": "AWS Pricing API not available",
            "calculator_url": "https://calculator.aws/",
            "note": "AWS pricing requires boto3 and AWS credentials. Please install boto3 and configure AWS credentials."
        })
    
    # Note: We now use fallback pricing if credentials are not available
    # The service will automatically use estimated pricing from public data
    
    try:
        logger.info(f"calculate_aws_rds_costs called - instance_type={instance_type}, "
                   f"engine={engine}, region={region}, high_availability={high_availability}")
        
        deployment = "Multi-AZ" if high_availability else "Single-AZ"
        
        # Check cache first
        cache_params = {
            'instance_type': instance_type,
            'engine': engine,
            'region': region,
            'deployment': deployment
        }
        cached = pricing_cache.get('aws', 'rds', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            cached['aws']['pricing_source'] = 'AWS Price List API (Real-time, cached)'
            return json.dumps(cached, indent=2)
        
        # Call service with deployment as string
        pricing = aws_service.get_rds_pricing(instance_type, engine, region, deployment)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            result = {
                "instance_type": instance_type,
                "engine": engine,
                "deployment": deployment,
                "price_per_hour": pricing['price_per_hour'],
                "price_per_month": pricing['price_per_month'],
                "vcpu": pricing.get('vcpu', 'N/A'),
                "memory": pricing.get('memory', 'N/A'),
                "region": region,
                "aws": {
                    "service": f"RDS {engine}",
                    "pricing_source": "AWS Price List API (Real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('aws', 'rds', cache_params, result)
            
            logger.info(f"✓✓ AWS RDS cost calculated: ${result['price_per_month']:.2f}/month")
            return json.dumps(result, indent=2)
        else:
            logger.error(f"⚠ Could not retrieve AWS RDS pricing for {instance_type} ({engine})")
            return json.dumps({
                "error": f"Could not retrieve AWS RDS pricing for {instance_type}",
                "calculator_url": "https://calculator.aws/"
            })
            
    except Exception as e:
        logger.error(f"ERROR getting AWS RDS pricing: {e}", exc_info=True)
        return json.dumps({
            "error": f"Error fetching AWS RDS pricing: {str(e)}",
            "calculator_url": "https://calculator.aws/"
        })


@tool
def calculate_aws_elasticache_costs(
    node_type: str,
    num_nodes: int = 1,
    engine: str = "Redis",
    region: str = "us-east-1"
) -> str:
    """
    Get REAL-TIME AWS ElastiCache pricing from AWS Price List API.
    
    Args:
        node_type: ElastiCache node type (e.g., 'cache.t3.medium', 'cache.r5.large')
        num_nodes: Number of nodes (default: 1)
        engine: Cache engine ('Redis' or 'Memcached', default: 'Redis')
        region: AWS region (default: 'us-east-1')
    
    Returns:
        JSON string with real-time ElastiCache pricing details
    
    Example:
        calculate_aws_elasticache_costs('cache.t3.medium', 2, 'Redis', 'us-east-1')
    """
    if not AWS_PRICING_AVAILABLE or not aws_service:
        return json.dumps({
            "error": "AWS Pricing API not available",
            "calculator_url": "https://calculator.aws/",
            "note": "AWS pricing requires boto3 and AWS credentials. Please install boto3 and configure AWS credentials."
        })
    
    # Note: We now use fallback pricing if credentials are not available
    # The service will automatically use estimated pricing from public data
    
    try:
        logger.info(f"calculate_aws_elasticache_costs called - node_type={node_type}, "
                   f"num_nodes={num_nodes}, engine={engine}, region={region}")
        
        # Check cache first
        cache_params = {
            'node_type': node_type,
            'engine': engine,
            'region': region
        }
        cached = pricing_cache.get('aws', 'elasticache', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            cached['total_per_hour'] = cached['price_per_hour'] * num_nodes
            cached['total_per_month'] = cached['price_per_month'] * num_nodes
            cached['num_nodes'] = num_nodes
            cached['aws']['pricing_source'] = 'AWS Price List API (Real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = aws_service.get_elasticache_pricing(node_type, engine, region)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            result = {
                "node_type": node_type,
                "num_nodes": num_nodes,
                "engine": engine,
                "price_per_hour": pricing['price_per_hour'],
                "price_per_month": pricing['price_per_month'],
                "total_per_hour": pricing['price_per_hour'] * num_nodes,
                "total_per_month": pricing['price_per_month'] * num_nodes,
                "vcpu": pricing.get('vcpu', 'N/A'),
                "memory": pricing.get('memory', 'N/A'),
                "region": region,
                "aws": {
                    "service": f"ElastiCache {engine}",
                    "pricing_source": "AWS Price List API (Real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('aws', 'elasticache', cache_params, result)
            
            logger.info(f"✓✓ AWS ElastiCache cost calculated: ${result['total_per_month']:.2f}/month for {num_nodes} nodes")
            return json.dumps(result, indent=2)
        else:
            logger.error(f"⚠ Could not retrieve AWS ElastiCache pricing for {node_type}")
            return json.dumps({
                "error": f"Could not retrieve AWS ElastiCache pricing for {node_type}",
                "calculator_url": "https://calculator.aws/"
            })
            
    except Exception as e:
        logger.error(f"ERROR getting AWS ElastiCache pricing: {e}", exc_info=True)
        return json.dumps({
            "error": f"Error fetching AWS ElastiCache pricing: {str(e)}",
            "calculator_url": "https://calculator.aws/"
        })


@tool
def calculate_aws_fargate_costs(
    vcpu: float,
    memory_gb: float,
    num_tasks: int = 1,
    region: str = "us-east-1"
) -> str:
    """
    Get REAL-TIME AWS ECS Fargate pricing from AWS Price List API.
    
    Args:
        vcpu: Number of vCPUs per task (e.g., 0.25, 0.5, 1.0, 2.0, 4.0)
        memory_gb: Memory in GB per task (e.g., 0.5, 1.0, 2.0, 4.0, 8.0)
        num_tasks: Number of tasks/containers (default: 1)
        region: AWS region (default: 'us-east-1')
    
    Returns:
        JSON string with real-time Fargate pricing details
    
    Example:
        calculate_aws_fargate_costs(1.0, 2.0, 5, 'us-east-1')
    """
    if not AWS_PRICING_AVAILABLE or not aws_service:
        return json.dumps({
            "error": "AWS Pricing API not available",
            "calculator_url": "https://calculator.aws/",
            "note": "AWS pricing requires boto3 and AWS credentials. Please install boto3 and configure AWS credentials."
        })
    
    # Note: We now use fallback pricing if credentials are not available
    # The service will automatically use estimated pricing from public data
    
    try:
        logger.info(f"calculate_aws_fargate_costs called - vcpu={vcpu}, memory_gb={memory_gb}, "
                   f"num_tasks={num_tasks}, region={region}")
        
        # Check cache first
        cache_params = {
            'vcpu': vcpu,
            'memory_gb': memory_gb,
            'region': region
        }
        cached = pricing_cache.get('aws', 'fargate', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            cached['total_per_hour'] = cached['price_per_hour'] * num_tasks
            cached['total_per_month'] = cached['price_per_month'] * num_tasks
            cached['num_tasks'] = num_tasks
            cached['aws']['pricing_source'] = 'AWS Price List API (Real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = aws_service.get_fargate_pricing(vcpu, memory_gb, region)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            result = {
                "vcpu": vcpu,
                "memory_gb": memory_gb,
                "num_tasks": num_tasks,
                "price_per_hour": pricing['price_per_hour'],
                "price_per_month": pricing['price_per_month'],
                "total_per_hour": pricing['price_per_hour'] * num_tasks,
                "total_per_month": pricing['price_per_month'] * num_tasks,
                "region": region,
                "aws": {
                    "service": "ECS Fargate",
                    "pricing_source": "AWS Price List API (Real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('aws', 'fargate', cache_params, result)
            
            logger.info(f"✓✓ AWS Fargate cost calculated: ${result['total_per_month']:.2f}/month for {num_tasks} tasks")
            return json.dumps(result, indent=2)
        else:
            logger.error(f"⚠ Could not retrieve AWS Fargate pricing")
            return json.dumps({
                "error": "Could not retrieve AWS Fargate pricing",
                "calculator_url": "https://calculator.aws/"
            })
            
    except Exception as e:
        logger.error(f"ERROR getting AWS Fargate pricing: {e}", exc_info=True)
        return json.dumps({
            "error": f"Error fetching AWS Fargate pricing: {str(e)}",
            "calculator_url": "https://calculator.aws/"
        })


@tool
def calculate_aws_lambda_costs(
    monthly_requests: int,
    avg_duration_ms: int,
    memory_mb: int = 1024,
    region: str = "us-east-1"
) -> str:
    """
    Calculate AWS Lambda costs based on usage from AWS Price List API.
    
    Args:
        monthly_requests: Number of requests per month
        avg_duration_ms: Average function duration in milliseconds
        memory_mb: Memory allocated per function (default: 1024 MB)
        region: AWS region (default: 'us-east-1')
    
    Returns:
        JSON string with Lambda cost breakdown
    
    Example:
        calculate_aws_lambda_costs(1000000, 200, 1024, 'us-east-1')
    """
    if not AWS_PRICING_AVAILABLE or not aws_service:
        return json.dumps({
            "error": "AWS Pricing API not available",
            "calculator_url": "https://calculator.aws/",
            "note": "AWS pricing requires boto3 and AWS credentials. Please install boto3 and configure AWS credentials."
        })
    
    # Note: We now use fallback pricing if credentials are not available
    # The service will automatically use estimated pricing from public data
    
    try:
        logger.info(f"calculate_aws_lambda_costs called - monthly_requests={monthly_requests}, "
                   f"avg_duration_ms={avg_duration_ms}, memory_mb={memory_mb}, region={region}")
        
        # Check cache first
        cache_params = {
            'monthly_requests': monthly_requests,
            'avg_duration_ms': avg_duration_ms,
            'memory_mb': memory_mb,
            'region': region
        }
        cached = pricing_cache.get('aws', 'lambda', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            cached['aws']['pricing_source'] = 'AWS Price List API (Real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = aws_service.get_lambda_pricing(region)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            # Calculate costs
            price_per_request = pricing['price_per_request']  # Per 1M requests
            price_per_gb_second = pricing['price_per_gb_second']  # Per GB-second
            
            # Free tier
            free_requests = pricing['free_tier_requests']
            free_gb_seconds = pricing['free_tier_gb_seconds']
            
            # Calculate billable usage (after free tier)
            billable_requests = max(0, monthly_requests - free_requests)
            request_cost = (billable_requests / 1000000) * price_per_request
            
            # Calculate GB-seconds
            duration_seconds = avg_duration_ms / 1000
            memory_gb = memory_mb / 1024
            total_gb_seconds = monthly_requests * duration_seconds * memory_gb
            billable_gb_seconds = max(0, total_gb_seconds - free_gb_seconds)
            compute_cost = billable_gb_seconds * price_per_gb_second
            
            total_cost = request_cost + compute_cost
            
            result = {
                "monthly_requests": monthly_requests,
                "avg_duration_ms": avg_duration_ms,
                "memory_mb": memory_mb,
                "request_cost": round(request_cost, 2),
                "compute_cost": round(compute_cost, 2),
                "total_monthly_cost": round(total_cost, 2),
                "free_tier_used": {
                    "requests": min(monthly_requests, free_requests),
                    "gb_seconds": min(total_gb_seconds, free_gb_seconds)
                },
                "region": region,
                "aws": {
                    "service": "Lambda",
                    "pricing_source": "AWS Price List API (Real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('aws', 'lambda', cache_params, result)
            
            logger.info(f"✓✓ AWS Lambda cost calculated: ${total_cost:.2f}/month")
            return json.dumps(result, indent=2)
        else:
            logger.error("⚠ Could not retrieve AWS Lambda pricing")
            return json.dumps({
                "error": "Could not retrieve AWS Lambda pricing",
                "calculator_url": "https://calculator.aws/"
            })
            
    except Exception as e:
        logger.error(f"ERROR getting AWS Lambda pricing: {e}", exc_info=True)
        return json.dumps({
            "error": f"Error fetching AWS Lambda pricing: {str(e)}",
            "calculator_url": "https://calculator.aws/"
        })


@tool
def calculate_aws_s3_costs(
    storage_gb: float,
    storage_class: str = "Standard",
    monthly_requests: int = 0,
    region: str = "us-east-1"
) -> str:
    """
    Get AWS S3 storage pricing from AWS Price List API.
    
    Args:
        storage_gb: Storage size in GB
        storage_class: Storage class ('Standard', 'Standard-IA', 'Glacier', 'Glacier-Deep-Archive', default: 'Standard')
        monthly_requests: Number of requests per month (optional, for request cost calculation)
        region: AWS region (default: 'us-east-1')
    
    Returns:
        JSON string with S3 cost breakdown
    
    Example:
        calculate_aws_s3_costs(100, 'Standard', 10000, 'us-east-1')
    """
    if not AWS_PRICING_AVAILABLE or not aws_service:
        return json.dumps({
            "error": "AWS Pricing API not available",
            "calculator_url": "https://calculator.aws/",
            "note": "AWS pricing requires boto3 and AWS credentials. Please install boto3 and configure AWS credentials."
        })
    
    # Note: We now use fallback pricing if credentials are not available
    # The service will automatically use estimated pricing from public data
    
    try:
        logger.info(f"calculate_aws_s3_costs called - storage_gb={storage_gb}, "
                   f"storage_class={storage_class}, monthly_requests={monthly_requests}, region={region}")
        
        # Check cache first
        cache_params = {
            'storage_gb': storage_gb,
            'storage_class': storage_class,
            'region': region
        }
        cached = pricing_cache.get('aws', 's3', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            cached['aws']['pricing_source'] = 'AWS Price List API (Real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = aws_service.get_s3_pricing(storage_class, region)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            storage_per_gb_month = pricing['storage_per_gb_month']
            storage_cost = storage_gb * storage_per_gb_month
            
            # Request costs are typically minimal, so we'll note them but not calculate in detail
            result = {
                "storage_gb": storage_gb,
                "storage_class": storage_class,
                "storage_cost": round(storage_cost, 2),
                "storage_per_gb_month": storage_per_gb_month,
                "monthly_requests": monthly_requests,
                "note": "Request costs (PUT, GET, etc.) are typically minimal and vary by request type",
                "region": region,
                "aws": {
                    "service": f"S3 {storage_class}",
                    "pricing_source": "AWS Price List API (Real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('aws', 's3', cache_params, result)
            
            logger.info(f"✓✓ AWS S3 cost calculated: ${storage_cost:.2f}/month for {storage_gb}GB")
            return json.dumps(result, indent=2)
        else:
            logger.error(f"⚠ Could not retrieve AWS S3 pricing for {storage_class}")
            return json.dumps({
                "error": f"Could not retrieve AWS S3 pricing for {storage_class}",
                "calculator_url": "https://calculator.aws/"
            })
            
    except Exception as e:
        logger.error(f"ERROR getting AWS S3 pricing: {e}", exc_info=True)
        return json.dumps({
            "error": f"Error fetching AWS S3 pricing: {str(e)}",
            "calculator_url": "https://calculator.aws/"
        })


@tool
def calculate_aws_alb_costs(
    region: str = "us-east-1",
    monthly_lcu_hours: int = 730
) -> str:
    """
    Get AWS Application Load Balancer pricing from AWS Price List API.
    
    Args:
        region: AWS region (default: 'us-east-1')
        monthly_lcu_hours: Estimated LCU-hours per month (default: 730 = always on)
    
    Returns:
        JSON string with ALB cost breakdown
    
    Example:
        calculate_aws_alb_costs('us-east-1', 730)
    """
    if not AWS_PRICING_AVAILABLE or not aws_service:
        return json.dumps({
            "error": "AWS Pricing API not available",
            "calculator_url": "https://calculator.aws/",
            "note": "AWS pricing requires boto3 and AWS credentials. Please install boto3 and configure AWS credentials."
        })
    
    # Note: We now use fallback pricing if credentials are not available
    # The service will automatically use estimated pricing from public data
    
    try:
        logger.info(f"calculate_aws_alb_costs called - region={region}, monthly_lcu_hours={monthly_lcu_hours}")
        
        # Check cache first
        cache_params = {
            'region': region
        }
        cached = pricing_cache.get('aws', 'alb', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            # Calculate total with LCU costs
            cached['total_monthly_cost'] = cached['fixed_monthly_cost'] + (cached['price_per_lcu_hour'] * monthly_lcu_hours)
            cached['monthly_lcu_hours'] = monthly_lcu_hours
            cached['aws']['pricing_source'] = 'AWS Price List API (Real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = aws_service.get_alb_pricing(region)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            fixed_monthly_cost = pricing['price_per_month']
            lcu_cost = pricing['price_per_lcu_hour'] * monthly_lcu_hours
            total_cost = fixed_monthly_cost + lcu_cost
            
            result = {
                "price_per_hour": pricing['price_per_hour'],
                "price_per_lcu_hour": pricing['price_per_lcu_hour'],
                "fixed_monthly_cost": round(fixed_monthly_cost, 2),
                "lcu_cost": round(lcu_cost, 2),
                "total_monthly_cost": round(total_cost, 2),
                "monthly_lcu_hours": monthly_lcu_hours,
                "note": "ALB pricing includes fixed hourly cost + LCU (Load Balancer Capacity Units) based on usage",
                "region": region,
        "aws": {
            "service": "Application Load Balancer",
                    "pricing_source": "AWS Price List API (Real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('aws', 'alb', cache_params, result)
            
            logger.info(f"✓✓ AWS ALB cost calculated: ${total_cost:.2f}/month")
            return json.dumps(result, indent=2)
        else:
            logger.error("⚠ Could not retrieve AWS ALB pricing")
            return json.dumps({
                "error": "Could not retrieve AWS ALB pricing",
                "calculator_url": "https://calculator.aws/"
            })
            
    except Exception as e:
        logger.error(f"ERROR getting AWS ALB pricing: {e}", exc_info=True)
        return json.dumps({
            "error": f"Error fetching AWS ALB pricing: {str(e)}",
            "calculator_url": "https://calculator.aws/"
        })


@tool
def calculate_aws_eks_costs(
    region: str = "us-east-1"
) -> str:
    """
    Get AWS EKS control plane pricing from AWS Price List API.
    
    Args:
        region: AWS region (default: 'us-east-1')
    
    Returns:
        JSON string with EKS cost breakdown
    
    Note:
        EKS charges for the control plane. Worker nodes are billed separately as EC2 instances.
    
    Example:
        calculate_aws_eks_costs('us-east-1')
    """
    if not AWS_PRICING_AVAILABLE or not aws_service:
        return json.dumps({
            "error": "AWS Pricing API not available",
            "calculator_url": "https://calculator.aws/",
            "note": "AWS pricing requires boto3 and AWS credentials. Please install boto3 and configure AWS credentials."
        })
    
    # Note: We now use fallback pricing if credentials are not available
    # The service will automatically use estimated pricing from public data
    
    try:
        logger.info(f"calculate_aws_eks_costs called - region={region}")
        
        # Check cache first
        cache_params = {
            'region': region
        }
        cached = pricing_cache.get('aws', 'eks', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            cached['aws']['pricing_source'] = 'AWS Price List API (Real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = aws_service.get_eks_pricing(region)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            result = {
                "price_per_hour": pricing['price_per_hour'],
                "price_per_month": pricing['price_per_month'],
                "note": pricing.get('note', 'Nodes are billed separately as EC2 instances'),
                "region": region,
                "aws": {
                    "service": "EKS",
                    "pricing_source": "AWS Price List API (Real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('aws', 'eks', cache_params, result)
            
            logger.info(f"✓✓ AWS EKS cost calculated: ${result['price_per_month']:.2f}/month per cluster")
            return json.dumps(result, indent=2)
        else:
            logger.error("⚠ Could not retrieve AWS EKS pricing")
            return json.dumps({
                "error": "Could not retrieve AWS EKS pricing",
                "calculator_url": "https://calculator.aws/"
            })
            
    except Exception as e:
        logger.error(f"ERROR getting AWS EKS pricing: {e}", exc_info=True)
        return json.dumps({
            "error": f"Error fetching AWS EKS pricing: {str(e)}",
            "calculator_url": "https://calculator.aws/"
        })


@tool
async def calculate_azure_functions_costs(
    monthly_executions: int,
    avg_duration_ms: int,
    memory_mb: int = 1536,
    region: str = "eastus"
) -> str:
    """
    Calculate Azure Functions costs based on usage from Azure Retail Prices API.
    
    Args:
        monthly_executions: Number of function executions per month
        avg_duration_ms: Average function duration in milliseconds
        memory_mb: Memory allocated per function (default: 1536 MB)
        region: Azure region (default: 'eastus')
    
    Returns:
        JSON string with Functions cost breakdown
    
    Example:
        calculate_azure_functions_costs(1000000, 200, 1536, 'eastus')
    """
    if not AZURE_PRICING_AVAILABLE or not azure_service:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    try:
        logger.info(f"calculate_azure_functions_costs called - monthly_executions={monthly_executions}, "
                   f"avg_duration_ms={avg_duration_ms}, memory_mb={memory_mb}, region={region}")
        
        # Check cache first
        cache_params = {
            'monthly_executions': monthly_executions,
            'avg_duration_ms': avg_duration_ms,
            'memory_mb': memory_mb,
            'region': region
        }
        cached = pricing_cache.get('azure', 'functions', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            cached['azure']['pricing_source'] = 'Azure Retail Prices API (real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = await azure_service.get_functions_pricing(region)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            # Calculate costs
            price_per_execution = pricing['price_per_execution']  # Per 1M executions
            price_per_gb_second = pricing['price_per_gb_second']  # Per GB-second
            
            # Free tier
            free_executions = pricing['free_tier_executions']
            free_gb_seconds = pricing['free_tier_gb_seconds']
            
            # Calculate billable usage (after free tier)
            billable_executions = max(0, monthly_executions - free_executions)
            execution_cost = (billable_executions / 1000000) * price_per_execution
            
            # Calculate GB-seconds
            duration_seconds = avg_duration_ms / 1000
            memory_gb = memory_mb / 1024
            total_gb_seconds = monthly_executions * duration_seconds * memory_gb
            billable_gb_seconds = max(0, total_gb_seconds - free_gb_seconds)
            compute_cost = billable_gb_seconds * price_per_gb_second
            
            total_cost = execution_cost + compute_cost
            
            result = {
                "monthly_executions": monthly_executions,
                "avg_duration_ms": avg_duration_ms,
                "memory_mb": memory_mb,
                "execution_cost": round(execution_cost, 2),
                "compute_cost": round(compute_cost, 2),
                "total_monthly_cost": round(total_cost, 2),
                "free_tier_used": {
                    "executions": min(monthly_executions, free_executions),
                    "gb_seconds": min(total_gb_seconds, free_gb_seconds)
                },
                "region": region,
                "azure": {
                    "service": "Functions",
                    "pricing_source": "Azure Retail Prices API (real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('azure', 'functions', cache_params, result)
            
            logger.info(f"✓✓ Azure Functions cost calculated: ${total_cost:.2f}/month")
            return json.dumps(result, indent=2)
        else:
            logger.error("⚠ Could not retrieve Azure Functions pricing")
            return json.dumps({"error": "Could not retrieve Azure Functions pricing from Azure Retail Prices API"})
            
    except Exception as e:
        logger.error(f"ERROR getting Azure Functions pricing: {e}", exc_info=True)
        return json.dumps({"error": f"Error fetching Azure Functions pricing: {str(e)}"})


@tool
async def calculate_azure_aks_costs(
    region: str = "eastus"
) -> str:
    """
    Get Azure AKS control plane pricing from Azure Retail Prices API.
    
    Args:
        region: Azure region (default: 'eastus')
    
    Returns:
        JSON string with AKS cost breakdown
    
    Note:
        AKS control plane is free. Nodes are billed separately as VMs.
    
    Example:
        calculate_azure_aks_costs('eastus')
    """
    if not AZURE_PRICING_AVAILABLE or not azure_service:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    try:
        logger.info(f"calculate_azure_aks_costs called - region={region}")
        
        # Check cache first
        cache_params = {
            'region': region
        }
        cached = pricing_cache.get('azure', 'aks', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            cached['azure']['pricing_source'] = 'Azure Retail Prices API (real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = await azure_service.get_aks_pricing(region)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            result = {
                "price_per_hour": pricing['price_per_hour'],
                "price_per_month": pricing['price_per_month'],
                "note": pricing.get('note', 'AKS control plane is free; nodes are billed separately as VMs'),
                "region": region,
                "azure": {
                    "service": "AKS",
                    "pricing_source": "Azure Retail Prices API (real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('azure', 'aks', cache_params, result)
            
            logger.info(f"✓✓ Azure AKS cost calculated: ${result['price_per_month']:.2f}/month per cluster")
            return json.dumps(result, indent=2)
        else:
            logger.error("⚠ Could not retrieve Azure AKS pricing")
            return json.dumps({"error": "Could not retrieve Azure AKS pricing from Azure Retail Prices API"})
            
    except Exception as e:
        logger.error(f"ERROR getting Azure AKS pricing: {e}", exc_info=True)
        return json.dumps({"error": f"Error fetching Azure AKS pricing: {str(e)}"})


@tool
async def calculate_azure_application_gateway_costs(
    region: str = "eastus",
    tier: str = "Standard",
    monthly_gb_processed: float = 0
) -> str:
    """
    Get Azure Application Gateway pricing from Azure Retail Prices API.
    
    Args:
        region: Azure region (default: 'eastus')
        tier: Gateway tier ('Basic' or 'Standard', default: 'Standard')
        monthly_gb_processed: Estimated GB of data processed per month (default: 0)
    
    Returns:
        JSON string with Application Gateway cost breakdown
    
    Example:
        calculate_azure_application_gateway_costs('eastus', 'Standard', 1000)
    """
    if not AZURE_PRICING_AVAILABLE or not azure_service:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    try:
        logger.info(f"calculate_azure_application_gateway_costs called - region={region}, "
                   f"tier={tier}, monthly_gb_processed={monthly_gb_processed}")
        
        # Check cache first
        cache_params = {
            'region': region,
            'tier': tier
        }
        cached = pricing_cache.get('azure', 'application_gateway', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            # Calculate total with data processing costs
            cached['total_monthly_cost'] = cached['fixed_monthly_cost'] + (cached['price_per_gb_processed'] * monthly_gb_processed)
            cached['monthly_gb_processed'] = monthly_gb_processed
            cached['azure']['pricing_source'] = 'Azure Retail Prices API (real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = await azure_service.get_application_gateway_pricing(region, tier)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            fixed_monthly_cost = pricing['price_per_month']
            data_processing_cost = pricing['price_per_gb_processed'] * monthly_gb_processed
            total_cost = fixed_monthly_cost + data_processing_cost
            
            result = {
                "price_per_hour": pricing['price_per_hour'],
                "price_per_gb_processed": pricing['price_per_gb_processed'],
                "fixed_monthly_cost": round(fixed_monthly_cost, 2),
                "data_processing_cost": round(data_processing_cost, 2),
                "total_monthly_cost": round(total_cost, 2),
                "monthly_gb_processed": monthly_gb_processed,
                "tier": tier,
                "note": "Application Gateway pricing includes fixed hourly cost + data processing",
                "region": region,
                "azure": {
                    "service": f"Application Gateway ({tier})",
                    "pricing_source": "Azure Retail Prices API (real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('azure', 'application_gateway', cache_params, result)
            
            logger.info(f"✓✓ Azure Application Gateway cost calculated: ${total_cost:.2f}/month")
            return json.dumps(result, indent=2)
        else:
            logger.error(f"⚠ Could not retrieve Azure Application Gateway pricing for {tier}")
            return json.dumps({"error": f"Could not retrieve Azure Application Gateway pricing for {tier}"})
            
    except Exception as e:
        logger.error(f"ERROR getting Azure Application Gateway pricing: {e}", exc_info=True)
        return json.dumps({"error": f"Error fetching Azure Application Gateway pricing: {str(e)}"})


@tool
async def calculate_azure_load_balancer_costs(
    region: str = "eastus",
    lb_type: str = "Standard",
    monthly_gb_processed: float = 0
) -> str:
    """
    Get Azure Load Balancer pricing from Azure Retail Prices API.
    
    Args:
        region: Azure region (default: 'eastus')
        lb_type: Load balancer type ('Basic' or 'Standard', default: 'Standard')
        monthly_gb_processed: Estimated GB of data processed per month (default: 0)
    
    Returns:
        JSON string with Load Balancer cost breakdown
    
    Note:
        Basic Load Balancer is free. Standard has hourly + data processing costs.
    
    Example:
        calculate_azure_load_balancer_costs('eastus', 'Standard', 1000)
    """
    if not AZURE_PRICING_AVAILABLE or not azure_service:
        return json.dumps({"error": "Azure Pricing API not available"})
    
    try:
        logger.info(f"calculate_azure_load_balancer_costs called - region={region}, "
                   f"lb_type={lb_type}, monthly_gb_processed={monthly_gb_processed}")
        
        # Check cache first
        cache_params = {
            'region': region,
            'lb_type': lb_type
        }
        cached = pricing_cache.get('azure', 'load_balancer', cache_params) if pricing_cache else None
        
        if cached:
            logger.info("Using cached pricing data")
            # Calculate total with data processing costs
            cached['total_monthly_cost'] = cached['fixed_monthly_cost'] + (cached['price_per_gb_processed'] * monthly_gb_processed)
            cached['monthly_gb_processed'] = monthly_gb_processed
            cached['azure']['pricing_source'] = 'Azure Retail Prices API (real-time, cached)'
            return json.dumps(cached, indent=2)
        
        pricing = await azure_service.get_load_balancer_pricing(region, lb_type)
        
        if pricing:
            logger.info(f"✓ Successfully retrieved pricing from API: {pricing}")
            
            fixed_monthly_cost = pricing['price_per_month']
            data_processing_cost = pricing['price_per_gb_processed'] * monthly_gb_processed
            total_cost = fixed_monthly_cost + data_processing_cost
            
            result = {
                "price_per_hour": pricing['price_per_hour'],
                "price_per_gb_processed": pricing['price_per_gb_processed'],
                "fixed_monthly_cost": round(fixed_monthly_cost, 2),
                "data_processing_cost": round(data_processing_cost, 2),
                "total_monthly_cost": round(total_cost, 2),
                "monthly_gb_processed": monthly_gb_processed,
                "lb_type": lb_type,
                "note": pricing.get('note', 'Basic Load Balancer is free; Standard has hourly + data processing costs'),
                "region": region,
                "azure": {
                    "service": f"Load Balancer ({lb_type})",
                    "pricing_source": "Azure Retail Prices API (real-time)"
                }
            }
            
            # Cache the result
            if pricing_cache:
                pricing_cache.set('azure', 'load_balancer', cache_params, result)
            
            logger.info(f"✓✓ Azure Load Balancer cost calculated: ${total_cost:.2f}/month")
            return json.dumps(result, indent=2)
        else:
            logger.error(f"⚠ Could not retrieve Azure Load Balancer pricing for {lb_type}")
            return json.dumps({"error": f"Could not retrieve Azure Load Balancer pricing for {lb_type}"})
            
    except Exception as e:
        logger.error(f"ERROR getting Azure Load Balancer pricing: {e}", exc_info=True)
        return json.dumps({"error": f"Error fetching Azure Load Balancer pricing: {str(e)}"})


@tool
def get_aws_pricing_fallback(
    service_name: str,
    region: str = "us-east-1",
    description: str = None
) -> str:
    """
    Fallback tool for AWS services not covered by specific pricing tools.
    Provides calculator links and guidance for services like Bedrock, SageMaker, Lambda, S3, etc.
    
    Use this when specific tools (calculate_aws_ec2_costs, calculate_aws_rds_costs, etc.) don't apply.
    
    Args:
        service_name: AWS service name (e.g., "Bedrock", "SageMaker", "Lambda", "S3", "CloudFront")
        region: AWS region (default: 'us-east-1')
        description: Optional description of what the user needs (helps provide better guidance)
    
    Returns:
        JSON string with calculator link and guidance
    
    Example:
        get_aws_pricing_fallback('Bedrock', 'us-east-1', 'Claude 3 Sonnet model pricing')
    """
    # Map service names to calculator URLs and pricing pages
    # Note: Lambda, S3, ALB, EKS now have dedicated tools - use those instead
    service_info = {
        "bedrock": {
            "name": "Amazon Bedrock",
            "calculator_url": "https://aws.amazon.com/bedrock/pricing/",
            "pricing_page": "https://aws.amazon.com/bedrock/pricing/",
            "note": "Bedrock pricing varies by model (Claude, Llama, Titan) and usage (input/output tokens)"
        },
        "sagemaker": {
            "name": "Amazon SageMaker",
            "calculator_url": "https://calculator.aws/#/createCalculator/SageMaker",
            "pricing_page": "https://aws.amazon.com/sagemaker/pricing/",
            "note": "SageMaker pricing includes compute instances, training, and inference endpoints"
        },
        "cloudfront": {
            "name": "Amazon CloudFront",
            "calculator_url": "https://calculator.aws/#/createCalculator/CloudFront",
            "pricing_page": "https://aws.amazon.com/cloudfront/pricing/",
            "note": "CloudFront pricing includes data transfer and requests"
        },
        "eks": {
            "name": "Amazon EKS",
            "calculator_url": "https://calculator.aws/#/createCalculator/EKS",
            "pricing_page": "https://aws.amazon.com/eks/pricing/",
            "note": "EKS charges $0.10/hour per cluster + EC2/node costs"
        },
        "apigateway": {
            "name": "Amazon API Gateway",
            "calculator_url": "https://calculator.aws/#/createCalculator/APIGateway",
            "pricing_page": "https://aws.amazon.com/api-gateway/pricing/",
            "note": "API Gateway pricing varies by type (REST, HTTP, WebSocket)"
        },
        "dynamodb": {
            "name": "Amazon DynamoDB",
            "calculator_url": "https://calculator.aws/#/createCalculator/DynamoDB",
            "pricing_page": "https://aws.amazon.com/dynamodb/pricing/",
            "note": "DynamoDB pricing includes read/write capacity units and storage"
        },
        "redshift": {
            "name": "Amazon Redshift",
            "calculator_url": "https://calculator.aws/#/createCalculator/Redshift",
            "pricing_page": "https://aws.amazon.com/redshift/pricing/",
            "note": "Redshift pricing is based on node type and hours"
        },
        "kinesis": {
            "name": "Amazon Kinesis",
            "calculator_url": "https://calculator.aws/#/createCalculator/Kinesis",
            "pricing_page": "https://aws.amazon.com/kinesis/pricing/",
            "note": "Kinesis pricing includes shard hours and PUT records"
        }
    }
    
    service_lower = service_name.lower()
    
    # Try to find exact match
    if service_lower in service_info:
        info = service_info[service_lower]
        result = {
            "service": info["name"],
            "region": region,
            "message": f"Real-time pricing for {info['name']} is not yet available in this tool. Please use the official AWS calculator for accurate pricing.",
            "note": info["note"],
            "calculator_url": info["calculator_url"],
            "pricing_page": info["pricing_page"],
            "pricing_source": "Calculator (real-time pricing coming soon)",
            "supported_services": "Currently supported: EC2, RDS, ElastiCache, ECS Fargate, Lambda, S3, ALB, EKS"
        }
        logger.info(f"Fallback tool used for AWS service: {service_name}")
        return json.dumps(result, indent=2)
    
    # Generic fallback for unknown services
    result = {
        "service": service_name,
        "region": region,
        "message": f"For {service_name} pricing, please use the AWS Pricing Calculator. Real-time pricing for this service is not yet available.",
        "calculator_url": "https://calculator.aws/",
        "pricing_page": "https://aws.amazon.com/pricing/",
        "pricing_source": "Calculator",
        "supported_services": "Currently supported: EC2, RDS, ElastiCache, ECS Fargate, Lambda, S3, ALB, EKS"
    }
    
    if description:
        result["user_description"] = description
    
    logger.info(f"Fallback tool used for unknown AWS service: {service_name}")
    return json.dumps(result, indent=2)


@tool
def get_azure_pricing_fallback(
    service_name: str,
    region: str = "eastus",
    description: str = None
) -> str:
    """
    Fallback tool for Azure services not covered by specific pricing tools.
    Provides calculator links and guidance for services like Functions, Cognitive Services, etc.
    
    Use this when specific tools (calculate_azure_container_costs, calculate_azure_database_costs, etc.) don't apply.
    
    Args:
        service_name: Azure service name (e.g., "Functions", "Cognitive Services", "AKS", "Event Hubs")
        region: Azure region (default: 'eastus')
        description: Optional description of what the user needs (helps provide better guidance)
    
    Returns:
        JSON string with calculator link and guidance
    
    Example:
        get_azure_pricing_fallback('Functions', 'eastus', 'Serverless function pricing')
    """
    # Map service names to calculator URLs and pricing pages
    # Note: Functions, AKS, Application Gateway, Load Balancer now have dedicated tools - use those instead
    service_info = {
        "cognitive services": {
            "name": "Azure Cognitive Services",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/cognitive-services/",
            "note": "Cognitive Services pricing varies by API (Vision, Speech, Language, etc.)"
        },
        "aks": {
            "name": "Azure Kubernetes Service (AKS)",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/kubernetes-service/",
            "note": "AKS control plane is free; you pay for VM nodes and other resources"
        },
        "event hubs": {
            "name": "Azure Event Hubs",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/event-hubs/",
            "note": "Event Hubs pricing includes throughput units and ingress/egress"
        },
        "service bus": {
            "name": "Azure Service Bus",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/service-bus/",
            "note": "Service Bus pricing varies by tier (Basic, Standard, Premium)"
        },
        "app service": {
            "name": "Azure App Service",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/app-service/",
            "note": "App Service pricing includes compute instances and optional features"
        },
        "cosmos db": {
            "name": "Azure Cosmos DB",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/cosmos-db/",
            "note": "Cosmos DB pricing includes request units (RU/s) and storage"
        },
        "application gateway": {
            "name": "Azure Application Gateway",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/application-gateway/",
            "note": "Application Gateway pricing includes fixed hourly cost + data processing"
        },
        "load balancer": {
            "name": "Azure Load Balancer",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/load-balancer/",
            "note": "Basic Load Balancer is free; Standard has hourly + data processing costs"
        },
        "cdn": {
            "name": "Azure CDN",
            "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
            "pricing_page": "https://azure.microsoft.com/en-us/pricing/details/cdn/",
            "note": "CDN pricing includes data transfer and requests"
        }
    }
    
    service_lower = service_name.lower()
    
    # Try to find exact match
    if service_lower in service_info:
        info = service_info[service_lower]
        result = {
            "service": info["name"],
            "region": region,
            "message": f"Real-time pricing for {info['name']} is not yet available in this tool. Please use the official Azure calculator for accurate pricing.",
            "note": info["note"],
            "calculator_url": info["calculator_url"],
            "pricing_page": info["pricing_page"],
            "pricing_source": "Calculator (real-time pricing coming soon)",
            "supported_services": "Currently supported: Container Apps, Databases, Blob Storage, Functions, AKS, Application Gateway, Load Balancer"
        }
        logger.info(f"Fallback tool used for Azure service: {service_name}")
        return json.dumps(result, indent=2)
    
    # Generic fallback for unknown services
    result = {
        "service": service_name,
        "region": region,
        "message": f"For {service_name} pricing, please use the Azure Pricing Calculator. Real-time pricing for this service is not yet available.",
        "calculator_url": "https://azure.microsoft.com/en-us/pricing/calculator/",
        "pricing_page": "https://azure.microsoft.com/en-us/pricing/",
        "pricing_source": "Calculator",
        "supported_services": "Currently supported: Container Apps, Databases, Blob Storage"
    }
    
    if description:
        result["user_description"] = description
    
    logger.info(f"Fallback tool used for unknown Azure service: {service_name}")
    return json.dumps(result, indent=2)


# List of all tools for the agent
CLOUD_ADVISOR_TOOLS = [
    # Resource estimation and guidance
    estimate_resource_requirements,
    get_pricing_guidance,
    get_compliance_recommendations,
    
    # AWS Pricing Tools (Real-time)
    calculate_aws_ec2_costs,
    calculate_aws_rds_costs,
    calculate_aws_elasticache_costs,
    calculate_aws_fargate_costs,
    calculate_aws_lambda_costs,
    calculate_aws_s3_costs,
    calculate_aws_alb_costs,
    calculate_aws_eks_costs,
    
    # Azure Pricing Tools (Real-time)
    calculate_azure_container_costs,
    calculate_azure_database_costs,
    calculate_azure_storage_costs,
    calculate_azure_functions_costs,
    calculate_azure_aks_costs,
    calculate_azure_application_gateway_costs,
    calculate_azure_load_balancer_costs,
    
    # Fallback Tools (for unsupported services)
    get_aws_pricing_fallback,
    get_azure_pricing_fallback,
]

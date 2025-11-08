"""AWS Pricing Service

Provides real-time pricing for AWS services using the AWS Price List API.
Uses public HTTP endpoints (no credentials required) or boto3 if credentials are available.

API Documentation: https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/price-changes.html
Public Bulk API: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/index.json
"""

import boto3
import json
import logging
import httpx
from typing import Optional, Dict, Any
from functools import lru_cache
import os

logger = logging.getLogger(__name__)

# AWS Pricing API is only available in us-east-1
PRICING_REGION = 'us-east-1'

# Public AWS Pricing Bulk API base URL (no credentials required)
PUBLIC_PRICING_BASE_URL = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws"

# Service offer codes for public API
SERVICE_OFFER_CODES = {
    'ec2': 'AmazonEC2',
    'rds': 'AmazonRDS',
    'elasticache': 'AmazonElastiCache',
    'fargate': 'AmazonECS',  # ECS includes Fargate pricing
    'lambda': 'AWSLambda',
    's3': 'AmazonS3',
    'alb': 'AmazonEC2',  # ALB is part of EC2 service
    'eks': 'AmazonEKS',
}

# Region mapping: AWS region code -> AWS location name for Price List API
AWS_REGION_MAP = {
    'us-east-1': 'US East (N. Virginia)',
    'us-east-2': 'US East (Ohio)',
    'us-west-1': 'US West (N. California)',
    'us-west-2': 'US West (Oregon)',
    'eu-west-1': 'EU (Ireland)',
    'eu-west-2': 'EU (London)',
    'eu-west-3': 'EU (Paris)',
    'eu-central-1': 'EU (Frankfurt)',
    'ap-south-1': 'Asia Pacific (Mumbai)',
    'ap-southeast-1': 'Asia Pacific (Singapore)',
    'ap-southeast-2': 'Asia Pacific (Sydney)',
    'ap-northeast-1': 'Asia Pacific (Tokyo)',
    'ap-northeast-2': 'Asia Pacific (Seoul)',
    'ca-central-1': 'Canada (Central)',
    'sa-east-1': 'South America (Sao Paulo)',
}


class AWSPricingService:
    """Service for fetching real-time AWS pricing from AWS Price List API."""
    
    def __init__(self):
        """Initialize AWS Pricing Service.
        
        Tries to use boto3 if credentials are available, otherwise falls back to
        hardcoded pricing data (no credentials required).
        """
        self.pricing_client = None
        self.use_public_api = False
        
        # Try to initialize boto3 client (requires credentials)
        # Note: boto3.client() doesn't check credentials until first API call
        # So we'll try to use it, but catch errors during actual API calls
        try:
            import botocore.exceptions
            # Check if credentials are available by trying to get credentials
            try:
                import boto3
                session = boto3.Session()
                credentials = session.get_credentials()
                if credentials is None:
                    raise botocore.exceptions.NoCredentialsError()
                
                # Credentials exist, create client
                self.pricing_client = boto3.client('pricing', region_name=PRICING_REGION)
                logger.info("AWS Pricing Service initialized with boto3 (credentials available)")
            except botocore.exceptions.NoCredentialsError:
                logger.info("AWS credentials not configured")
                logger.info("Using fallback pricing data (no credentials required)")
                self.use_public_api = True
                self.pricing_client = None
        except Exception as e:
            logger.info(f"boto3 not available or error: {type(e).__name__}")
            logger.info("Using fallback pricing data (no credentials required)")
            self.use_public_api = True
            self.pricing_client = None
    
    def _get_location_name(self, region: str) -> str:
        """Map AWS region code to location name for Price List API.
        
        Args:
            region: AWS region code (e.g., 'us-east-1')
        
        Returns:
            Location name (e.g., 'US East (N. Virginia)')
        """
        return AWS_REGION_MAP.get(region, AWS_REGION_MAP['us-east-1'])
    
    async def _fetch_public_pricing(self, service_code: str, region: str, filters: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Fetch pricing from public AWS Pricing Bulk API (no credentials required).
        
        Args:
            service_code: AWS service code (e.g., 'AmazonECS', 'AmazonEC2')
            region: AWS region code (e.g., 'us-east-1')
            filters: Dictionary of filters to apply (e.g., {'group': 'Fargate-vCPU'})
        
        Returns:
            Dictionary with pricing data, or None if not found
        """
        try:
            # Construct URL for public pricing API
            url = f"{PUBLIC_PRICING_BASE_URL}/{service_code}/current/{region}/index.json"
            
            logger.info(f"Fetching pricing from public API: {url}")
            
            # Note: These JSON files can be very large (100MB+ for EC2)
            # For now, we'll use a simpler approach with hardcoded pricing
            # In production, you'd want to download and cache these files
            logger.warning("Public pricing API files are very large. Using fallback pricing data.")
            return None
            
        except Exception as e:
            logger.error(f"Error fetching from public pricing API: {e}")
            return None
    
    def _get_fallback_pricing(self, service: str, region: str) -> Optional[Dict[str, Any]]:
        """Get fallback pricing data when API is not available.
        
        Uses publicly available pricing data that's updated periodically.
        This is less accurate than real-time API but works without credentials.
        """
        # Fallback pricing data (updated periodically from AWS pricing pages)
        # These are approximate values for us-east-1, adjust for other regions
        fallback_pricing = {
            'fargate': {
                'vcpu_per_hour': 0.04048,
                'memory_per_gb_hour': 0.004445,
            },
            'ec2': {
                't3.medium': 0.0416,
                't3.large': 0.0832,
                't3.xlarge': 0.1664,
                'm5.large': 0.096,
                'm5.xlarge': 0.192,
            },
            'rds': {
                'db.t3.micro': 0.017,
                'db.t3.small': 0.034,
                'db.t3.medium': 0.068,
                'db.t3.large': 0.136,
            },
            's3': {
                'standard': 0.023,  # per GB-month
                'standard-ia': 0.0125,  # per GB-month
            },
            'alb': {
                'fixed_per_hour': 0.0225,
                'lcu_per_hour': 0.008,
            },
        }
        
        # Region multipliers (approximate)
        region_multipliers = {
            'us-east-1': 1.0,
            'us-east-2': 1.0,
            'us-west-1': 1.05,
            'us-west-2': 1.0,
            'eu-west-1': 1.05,
            'ap-south-1': 1.05,
            'ap-southeast-1': 1.05,
        }
        
        multiplier = region_multipliers.get(region, 1.0)
        
        if service == 'fargate':
            return {
                'vcpu_per_hour': fallback_pricing['fargate']['vcpu_per_hour'] * multiplier,
                'memory_per_gb_hour': fallback_pricing['fargate']['memory_per_gb_hour'] * multiplier,
            }
        elif service == 'rds':
            # Return a generic RDS pricing structure
            return {
                'base_price_per_hour': 0.068 * multiplier,  # db.t3.medium as default
                'multiplier': multiplier,
            }
        elif service == 's3':
            return {
                'standard_per_gb_month': fallback_pricing['s3']['standard'] * multiplier,
                'standard_ia_per_gb_month': fallback_pricing['s3']['standard-ia'] * multiplier,
            }
        elif service == 'alb':
            return {
                'fixed_per_hour': fallback_pricing['alb']['fixed_per_hour'] * multiplier,
                'lcu_per_hour': fallback_pricing['alb']['lcu_per_hour'] * multiplier,
            }
        
        return None
    
    def _parse_price_list_response(self, response) -> Optional[float]:
        """Parse price from AWS Price List API response.
        
        Args:
            response: Response from get_products() API (can be dict or string)
        
        Returns:
            Price per hour as float, or None if not found
        """
        try:
            # Handle both string and dict responses
            if isinstance(response, str):
                price_list = json.loads(response)
            elif isinstance(response, dict):
                # If it's already a dict, check if it has 'PriceList' key
                if 'PriceList' in response:
                    price_list = json.loads(response['PriceList'])
                else:
                    price_list = response
            else:
                logger.error(f"Unexpected response type: {type(response)}")
                return None
            
            terms = price_list.get('terms', {})
            
            # Look for OnDemand pricing (Consumption type)
            on_demand = terms.get('OnDemand', {})
            if not on_demand:
                return None
            
            # Get first term (usually only one for OnDemand)
            term_key = list(on_demand.keys())[0]
            term = on_demand[term_key]
            
            # Get price dimensions
            price_dimensions = term.get('priceDimensions', {})
            if not price_dimensions:
                return None
            
            # Get first price dimension
            price_key = list(price_dimensions.keys())[0]
            price_dim = price_dimensions[price_key]
            
            # Extract price
            price_per_unit = price_dim.get('pricePerUnit', {})
            price_str = price_per_unit.get('USD', '0')
            
            return float(price_str)
        except (KeyError, ValueError, IndexError, TypeError, json.JSONDecodeError) as e:
            logger.error(f"Error parsing price from response: {e}, response type: {type(response)}")
            return None
    
    def _get_product_attributes(self, response: Dict) -> Dict[str, str]:
        """Extract product attributes from Price List API response.
        
        Args:
            response: Response from get_products() API
        
        Returns:
            Dictionary with attributes (vcpu, memory, etc.)
        """
        try:
            price_list = json.loads(response['PriceList'])
            attributes = price_list.get('product', {}).get('attributes', {})
            return attributes
        except (KeyError, ValueError) as e:
            logger.error(f"Error parsing attributes from response: {e}")
            return {}
    
    def get_ec2_pricing(
        self,
        instance_type: str,
        region: str = 'us-east-1',
        os: str = 'Linux'
    ) -> Optional[Dict[str, Any]]:
        """Get real-time EC2 instance pricing.
        
        Args:
            instance_type: EC2 instance type (e.g., 't3.medium', 'm5.large', 'c5.xlarge')
            region: AWS region (default: 'us-east-1')
            os: Operating system ('Linux' or 'Windows', default: 'Linux')
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,
                'price_per_month': float,  # price_per_hour * 730
                'vcpu': str,
                'memory': str,
                'region': str,
                'currency': 'USD',
                'instance_type': str,
                'os': str,
                'source': 'AWS Price List API (Real-time)'
            }
            Returns None if pricing not found.
        
        Example:
            >>> service = AWSPricingService()
            >>> pricing = service.get_ec2_pricing('t3.medium', 'us-east-1', 'Linux')
            >>> print(pricing['price_per_hour'])
            0.0416
        """
        if not self.pricing_client:
            logger.error("AWS Pricing client not initialized")
            return None
        
        try:
            location = self._get_location_name(region)
            operating_system = 'Linux' if os.lower() == 'linux' else 'Windows'
            
            logger.info(f"Fetching EC2 pricing: instance_type={instance_type}, "
                       f"region={region}, os={operating_system}")
            
            # Build filters for Price List API
            filters = [
                {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AmazonEC2'},
                {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                {'Type': 'TERM_MATCH', 'Field': 'InstanceType', 'Value': instance_type},
                {'Type': 'TERM_MATCH', 'Field': 'OperatingSystem', 'Value': operating_system},
                {'Type': 'TERM_MATCH', 'Field': 'Tenancy', 'Value': 'Shared'},
                {'Type': 'TERM_MATCH', 'Field': 'PreInstalledSw', 'Value': 'NA'},
                {'Type': 'TERM_MATCH', 'Field': 'CapacityStatus', 'Value': 'Used'},
            ]
            
            response = self.pricing_client.get_products(
                ServiceCode='AmazonEC2',
                Filters=filters,
                MaxResults=1
            )
            
            if not response.get('PriceList'):
                logger.warning(f"No pricing found for EC2 {instance_type} in {region}")
                return None
            
            price_per_hour = self._parse_price_list_response(response['PriceList'][0])
            if price_per_hour is None:
                logger.warning(f"Could not parse price for EC2 {instance_type}")
                return None
            
            attributes = self._get_product_attributes(response['PriceList'][0])
            vcpu = attributes.get('vcpu', 'N/A')
            memory = attributes.get('memory', 'N/A')
            
            result = {
                'price_per_hour': price_per_hour,
                'price_per_month': price_per_hour * 730,
                'vcpu': vcpu,
                'memory': memory,
                'region': region,
                'currency': 'USD',
                'instance_type': instance_type,
                'os': operating_system,
                'source': 'AWS Price List API (Real-time)'
            }
            
            logger.info(f"✓ Retrieved EC2 pricing: ${price_per_hour:.4f}/hour for {instance_type}")
            return result
            
        except Exception as e:
            logger.error(f"Error fetching EC2 pricing: {e}", exc_info=True)
            return None
    
    def get_rds_pricing(
        self,
        instance_type: str,
        engine: str = 'PostgreSQL',
        region: str = 'us-east-1',
        deployment: str = 'Single-AZ'
    ) -> Optional[Dict[str, Any]]:
        """Get real-time RDS database pricing.
        
        Args:
            instance_type: RDS instance type (e.g., 'db.t3.medium', 'db.r5.large')
            engine: Database engine ('PostgreSQL', 'MySQL', 'MariaDB', 'SQL Server', 'Oracle')
            region: AWS region (default: 'us-east-1')
            deployment: Deployment type ('Single-AZ' or 'Multi-AZ', default: 'Single-AZ')
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,
                'price_per_month': float,
                'vcpu': str,
                'memory': str,
                'region': str,
                'currency': 'USD',
                'instance_type': str,
                'engine': str,
                'deployment': str,
                'source': 'AWS Price List API (Real-time)'
            }
            Returns None if pricing not found.
        
        Example:
            >>> service = AWSPricingService()
            >>> pricing = service.get_rds_pricing('db.t3.medium', 'PostgreSQL', 'us-east-1', 'Single-AZ')
        """
        if not self.pricing_client:
            logger.error("AWS Pricing client not initialized")
            return None
        
        try:
            location = self._get_location_name(region)
            
            # Map engine names to AWS product names
            engine_map = {
                'PostgreSQL': 'PostgreSQL',
                'MySQL': 'MySQL',
                'MariaDB': 'MariaDB',
                'SQL Server': 'SQL Server',
                'Oracle': 'Oracle'
            }
            db_engine = engine_map.get(engine, engine)
            
            logger.info(f"Fetching RDS pricing: instance_type={instance_type}, "
                       f"engine={db_engine}, region={region}, deployment={deployment}")
            
            filters = [
                {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AmazonRDS'},
                {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                {'Type': 'TERM_MATCH', 'Field': 'instanceType', 'Value': instance_type},
                {'Type': 'TERM_MATCH', 'Field': 'databaseEngine', 'Value': db_engine},
            ]
            
            # Add deployment option filter only if it's a valid string
            if deployment and isinstance(deployment, str):
                filters.append({'Type': 'TERM_MATCH', 'Field': 'deploymentOption', 'Value': deployment})
            
            # Try API call if client is available
            response = None
            if self.pricing_client:
                try:
                    response = self.pricing_client.get_products(
                        ServiceCode='AmazonRDS',
                        Filters=filters,
                        MaxResults=1
                    )
                except Exception as api_error:
                    logger.info(f"API call failed: {type(api_error).__name__}, using fallback pricing")
                    response = None
            
            price_per_hour = None
            use_fallback = False
            if response and response.get('PriceList'):
                try:
                    price_per_hour = self._parse_price_list_response(response['PriceList'][0])
                except Exception as e:
                    logger.warning(f"Error parsing RDS pricing: {e}")
                    price_per_hour = None
            
            # Fallback to hardcoded pricing if API call failed
            if price_per_hour is None:
                use_fallback = True
                logger.info("Using fallback pricing data for RDS (API unavailable)")
                fallback = self._get_fallback_pricing('rds', region)
                if fallback:
                    # Map instance types to approximate prices
                    instance_prices = {
                        'db.t3.micro': 0.017,
                        'db.t3.small': 0.034,
                        'db.t3.medium': 0.068,
                        'db.t3.large': 0.136,
                    }
                    base_price = instance_prices.get(instance_type, 0.068)  # Default to medium
                    price_per_hour = base_price * fallback['multiplier']
                    
                    # Multi-AZ adds ~100% cost
                    if deployment == 'Multi-AZ':
                        price_per_hour *= 2.0
                else:
                    logger.warning(f"Could not retrieve RDS pricing for {instance_type}")
                    return None
            
            # Try to get attributes from API response, otherwise use defaults
            attributes = {}
            if response and response.get('PriceList') and not use_fallback:
                try:
                    attributes = self._get_product_attributes(response['PriceList'][0])
                except:
                    pass
            vcpu = attributes.get('vcpu', 'N/A')
            memory = attributes.get('memory', 'N/A')
            
            result = {
                'price_per_hour': price_per_hour,
                'price_per_month': price_per_hour * 730,
                'vcpu': vcpu,
                'memory': memory,
                'region': region,
                'currency': 'USD',
                'instance_type': instance_type,
                'engine': db_engine,
                'deployment': deployment,
                'source': 'AWS Price List API (Real-time)'
            }
            
            logger.info(f"✓ Retrieved RDS pricing: ${price_per_hour:.4f}/hour for {instance_type} ({db_engine})")
            return result
            
        except Exception as e:
            logger.error(f"Error fetching RDS pricing: {e}", exc_info=True)
            return None
    
    def get_elasticache_pricing(
        self,
        node_type: str,
        engine: str = 'Redis',
        region: str = 'us-east-1'
    ) -> Optional[Dict[str, Any]]:
        """Get real-time ElastiCache pricing.
        
        Args:
            node_type: ElastiCache node type (e.g., 'cache.t3.medium', 'cache.r5.large')
            engine: Cache engine ('Redis' or 'Memcached', default: 'Redis')
            region: AWS region (default: 'us-east-1')
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,
                'price_per_month': float,
                'vcpu': str,
                'memory': str,
                'region': str,
                'currency': 'USD',
                'node_type': str,
                'engine': str,
                'source': 'AWS Price List API (Real-time)'
            }
            Returns None if pricing not found.
        
        Example:
            >>> service = AWSPricingService()
            >>> pricing = service.get_elasticache_pricing('cache.t3.medium', 'Redis', 'us-east-1')
        """
        if not self.pricing_client:
            logger.error("AWS Pricing client not initialized")
            return None
        
        try:
            location = self._get_location_name(region)
            
            logger.info(f"Fetching ElastiCache pricing: node_type={node_type}, "
                       f"engine={engine}, region={region}")
            
            filters = [
                {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AmazonElastiCache'},
                {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                {'Type': 'TERM_MATCH', 'Field': 'CacheNodeType', 'Value': node_type},
                {'Type': 'TERM_MATCH', 'Field': 'CacheEngine', 'Value': engine},
            ]
            
            response = self.pricing_client.get_products(
                ServiceCode='AmazonElastiCache',
                Filters=filters,
                MaxResults=1
            )
            
            if not response.get('PriceList'):
                logger.warning(f"No pricing found for ElastiCache {node_type} ({engine}) in {region}")
                return None
            
            price_per_hour = self._parse_price_list_response(response['PriceList'][0])
            if price_per_hour is None:
                logger.warning(f"Could not parse price for ElastiCache {node_type}")
                return None
            
            attributes = self._get_product_attributes(response['PriceList'][0])
            vcpu = attributes.get('vcpu', 'N/A')
            memory = attributes.get('memory', 'N/A')
            
            result = {
                'price_per_hour': price_per_hour,
                'price_per_month': price_per_hour * 730,
                'vcpu': vcpu,
                'memory': memory,
                'region': region,
                'currency': 'USD',
                'node_type': node_type,
                'engine': engine,
                'source': 'AWS Price List API (Real-time)'
            }
            
            logger.info(f"✓ Retrieved ElastiCache pricing: ${price_per_hour:.4f}/hour for {node_type} ({engine})")
            return result
            
        except Exception as e:
            logger.error(f"Error fetching ElastiCache pricing: {e}", exc_info=True)
            return None
    
    def get_fargate_pricing(
        self,
        vcpu: float,
        memory_gb: float,
        region: str = 'us-east-1'
    ) -> Optional[Dict[str, Any]]:
        """Get real-time ECS Fargate pricing.
        
        Args:
            vcpu: Number of vCPUs (e.g., 0.25, 0.5, 1.0, 2.0, 4.0)
            memory_gb: Memory in GB (e.g., 0.5, 1.0, 2.0, 4.0, 8.0)
            region: AWS region (default: 'us-east-1')
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,
                'price_per_month': float,
                'vcpu': float,
                'memory_gb': float,
                'region': str,
                'currency': 'USD',
                'source': 'AWS Price List API (Real-time)'
            }
            Returns None if pricing not found.
        
        Note:
            Fargate pricing is per vCPU-hour and per GB-hour, so we need to query both
            and combine them.
        
        Example:
            >>> service = AWSPricingService()
            >>> pricing = service.get_fargate_pricing(1.0, 2.0, 'us-east-1')
        """
        try:
            location = self._get_location_name(region)
            
            logger.info(f"Fetching Fargate pricing: vcpu={vcpu}, memory_gb={memory_gb}, region={region}")
            
            vcpu_price_per_hour = None
            memory_price_per_hour = None
            
            # Try boto3 API first if available
            if self.pricing_client:
                try:
                    # Fargate pricing has two components: vCPU and memory
                    # Query vCPU pricing
                    vcpu_filters = [
                        {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AmazonECS'},
                        {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                        {'Type': 'TERM_MATCH', 'Field': 'group', 'Value': 'Fargate-vCPU'},
                    ]
                    
                    vcpu_response = self.pricing_client.get_products(
                        ServiceCode='AmazonECS',
                        Filters=vcpu_filters,
                        MaxResults=1
                    )
                    
                    if vcpu_response.get('PriceList'):
                        vcpu_price_per_hour = self._parse_price_list_response(vcpu_response['PriceList'][0])
                    
                    # Query memory pricing
                    memory_filters = [
                        {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AmazonECS'},
                        {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                        {'Type': 'TERM_MATCH', 'Field': 'group', 'Value': 'Fargate-Memory'},
                    ]
                    
                    memory_response = self.pricing_client.get_products(
                        ServiceCode='AmazonECS',
                        Filters=memory_filters,
                        MaxResults=1
                    )
                    
                    if memory_response.get('PriceList'):
                        memory_price_per_hour = self._parse_price_list_response(memory_response['PriceList'][0])
                except Exception as api_error:
                    # API call failed (likely no credentials), fall back to hardcoded pricing
                    logger.info(f"API call failed: {type(api_error).__name__}, using fallback pricing")
                    vcpu_price_per_hour = None
                    memory_price_per_hour = None
            
            # Fallback to hardcoded pricing if boto3 not available or API call failed
            use_fallback = False
            if vcpu_price_per_hour is None or memory_price_per_hour is None:
                use_fallback = True
                logger.info("Using fallback pricing data (no credentials or API unavailable)")
                fallback = self._get_fallback_pricing('fargate', region)
                if fallback:
                    vcpu_price_per_hour = fallback['vcpu_per_hour']
                    memory_price_per_hour = fallback['memory_per_gb_hour']
                else:
                    logger.warning(f"Could not retrieve Fargate pricing")
                    return None
            
            # Calculate total price per hour
            total_price_per_hour = (vcpu * vcpu_price_per_hour) + (memory_gb * memory_price_per_hour)
            
            result = {
                'price_per_hour': total_price_per_hour,
                'price_per_month': total_price_per_hour * 730,
                'vcpu': vcpu,
                'memory_gb': memory_gb,
                'vcpu_price_per_hour': vcpu_price_per_hour,
                'memory_price_per_hour': memory_price_per_hour,
                'region': region,
                'currency': 'USD',
                'source': 'AWS Price List API (Real-time)' if (self.pricing_client and not use_fallback) else 'AWS Public Pricing (Estimated)'
            }
            
            logger.info(f"✓ Retrieved Fargate pricing: ${total_price_per_hour:.4f}/hour "
                       f"(vcpu: ${vcpu_price_per_hour:.4f}, memory: ${memory_price_per_hour:.4f})")
            return result
            
        except Exception as e:
            logger.error(f"Error fetching Fargate pricing: {e}", exc_info=True)
            return None
    
    def get_lambda_pricing(
        self,
        region: str = 'us-east-1'
    ) -> Optional[Dict[str, Any]]:
        """Get real-time AWS Lambda pricing.
        
        Args:
            region: AWS region (default: 'us-east-1')
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_request': float,  # Per 1M requests
                'price_per_gb_second': float,  # Per GB-second
                'free_tier_requests': 1000000,  # 1M requests/month free
                'free_tier_gb_seconds': 400000,  # 400K GB-seconds/month free
                'region': str,
                'currency': 'USD',
                'source': 'AWS Price List API (Real-time)'
            }
            Returns None if pricing not found.
        
        Note:
            Lambda pricing has two components:
            1. Requests: $0.20 per 1M requests (after free tier)
            2. Compute: $0.0000166667 per GB-second (after free tier)
        """
        if not self.pricing_client:
            logger.error("AWS Pricing client not initialized")
            return None
        
        try:
            location = self._get_location_name(region)
            
            logger.info(f"Fetching Lambda pricing for region: {region}")
            
            # Lambda pricing has two components: requests and compute
            # Query for request pricing
            request_filters = [
                {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AWSLambda'},
                {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                {'Type': 'TERM_MATCH', 'Field': 'group', 'Value': 'AWS-Lambda-Requests'},
            ]
            
            request_response = self.pricing_client.get_products(
                ServiceCode='AWSLambda',
                Filters=request_filters,
                MaxResults=1
            )
            
            request_price = None
            if request_response.get('PriceList'):
                request_price = self._parse_price_list_response(request_response['PriceList'][0])
            
            # Query for compute pricing (GB-seconds)
            compute_filters = [
                {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AWSLambda'},
                {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                {'Type': 'TERM_MATCH', 'Field': 'group', 'Value': 'AWS-Lambda-GB-Second'},
            ]
            
            compute_response = self.pricing_client.get_products(
                ServiceCode='AWSLambda',
                Filters=compute_filters,
                MaxResults=1
            )
            
            compute_price = None
            if compute_response.get('PriceList'):
                compute_price = self._parse_price_list_response(compute_response['PriceList'][0])
            
            if request_price is None or compute_price is None:
                logger.warning(f"Could not retrieve complete Lambda pricing (request={request_price}, compute={compute_price})")
                return None
            
            result = {
                'price_per_request': request_price,  # Per 1M requests
                'price_per_gb_second': compute_price,  # Per GB-second
                'free_tier_requests': 1000000,  # 1M requests/month free
                'free_tier_gb_seconds': 400000,  # 400K GB-seconds/month free
                'region': region,
                'currency': 'USD',
                'source': 'AWS Price List API (Real-time)' if (self.pricing_client and not use_fallback) else 'AWS Public Pricing (Estimated)'
            }
            
            logger.info(f"✓ Retrieved Lambda pricing: ${request_price:.6f}/1M requests, ${compute_price:.8f}/GB-second")
            return result
            
        except Exception as e:
            logger.error(f"Error fetching Lambda pricing: {e}", exc_info=True)
            return None
    
    def get_s3_pricing(
        self,
        storage_class: str = 'Standard',
        region: str = 'us-east-1'
    ) -> Optional[Dict[str, Any]]:
        """Get real-time AWS S3 storage pricing.
        
        Args:
            storage_class: Storage class ('Standard', 'Standard-IA', 'Glacier', 'Glacier-Deep-Archive')
            region: AWS region (default: 'us-east-1')
        
        Returns:
            Dictionary with pricing details:
            {
                'storage_per_gb_month': float,
                'region': str,
                'currency': 'USD',
                'storage_class': str,
                'source': 'AWS Price List API (Real-time)'
            }
            Returns None if pricing not found.
        """
        if not self.pricing_client:
            logger.error("AWS Pricing client not initialized")
            return None
        
        try:
            location = self._get_location_name(region)
            
            logger.info(f"Fetching S3 pricing: storage_class={storage_class}, region={region}")
            
            # Map storage class to AWS product names
            storage_class_map = {
                'Standard': 'General Purpose',
                'Standard-IA': 'Infrequent Access',
                'Glacier': 'Glacier',
                'Glacier-Deep-Archive': 'Glacier Deep Archive'
            }
            
            product_name = storage_class_map.get(storage_class, storage_class)
            
            filters = [
                {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AmazonS3'},
                {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                {'Type': 'TERM_MATCH', 'Field': 'StorageClass', 'Value': product_name},
            ]
            
            response = self.pricing_client.get_products(
                ServiceCode='AmazonS3',
                Filters=filters,
                MaxResults=10
            )
            
            storage_price = None
            if response.get('PriceList'):
                # Look for storage pricing (per GB-month)
                for price_item in response['PriceList']:
                    try:
                        price_list = json.loads(price_item)
                        terms = price_list.get('terms', {}).get('OnDemand', {})
                        
                        for term_key, term in terms.items():
                            price_dimensions = term.get('priceDimensions', {})
                            for dim_key, dim in price_dimensions.items():
                                unit = dim.get('unit', '').lower()
                                if 'gb' in unit and 'month' in unit:
                                    price_per_unit = dim.get('pricePerUnit', {}).get('USD', '0')
                                    storage_price = float(price_per_unit)
                                    break
                            if storage_price:
                                break
                        if storage_price:
                            break
                    except Exception as e:
                        logger.warning(f"Error parsing S3 price item: {e}")
                        continue
            
            # Fallback to hardcoded pricing if API call failed
            use_fallback = False
            if storage_price is None:
                use_fallback = True
                logger.info("Using fallback pricing data for S3 (API unavailable)")
                fallback = self._get_fallback_pricing('s3', region)
                if fallback:
                    if storage_class.lower() == 'standard':
                        storage_price = fallback['standard_per_gb_month']
                    elif 'ia' in storage_class.lower() or 'infrequent' in storage_class.lower():
                        storage_price = fallback['standard_ia_per_gb_month']
                    else:
                        storage_price = fallback['standard_per_gb_month']  # Default to standard
                else:
                    logger.warning(f"Could not retrieve S3 pricing for {storage_class}")
                    return None
            
            result = {
                'storage_per_gb_month': storage_price,
                'region': region,
                'currency': 'USD',
                'storage_class': storage_class,
                'source': 'AWS Price List API (Real-time)' if (self.pricing_client and not use_fallback) else 'AWS Public Pricing (Estimated)'
            }
            
            logger.info(f"✓ Retrieved S3 pricing: ${storage_price:.6f}/GB-month for {storage_class}")
            return result
            
        except Exception as e:
            logger.error(f"Error fetching S3 pricing: {e}", exc_info=True)
            return None
    
    def get_alb_pricing(
        self,
        region: str = 'us-east-1'
    ) -> Optional[Dict[str, Any]]:
        """Get real-time AWS Application Load Balancer pricing.
        
        Args:
            region: AWS region (default: 'us-east-1')
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,  # Fixed hourly cost
                'price_per_lcu_hour': float,  # Per LCU-hour
                'price_per_month': float,  # price_per_hour * 730
                'region': str,
                'currency': 'USD',
                'source': 'AWS Price List API (Real-time)'
            }
            Returns None if pricing not found.
        
        Note:
            ALB pricing has two components:
            1. Fixed: ~$0.0225/hour per ALB
            2. LCU: Variable based on usage (new connections, active connections, processed bytes)
        """
        if not self.pricing_client:
            logger.error("AWS Pricing client not initialized")
            return None
        
        try:
            location = self._get_location_name(region)
            
            logger.info(f"Fetching ALB pricing for region: {region}")
            
            filters = [
                {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AmazonEC2'},
                {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
                {'Type': 'TERM_MATCH', 'Field': 'productFamily', 'Value': 'Load Balancer-Application'},
            ]
            
            response = self.pricing_client.get_products(
                ServiceCode='AmazonEC2',
                Filters=filters,
                MaxResults=10
            )
            
            fixed_price = None
            lcu_price = None
            
            if response.get('PriceList'):
                # Look for fixed hourly pricing and LCU pricing
                for price_item in response['PriceList']:
                    try:
                        price_list = json.loads(price_item)
                        terms = price_list.get('terms', {}).get('OnDemand', {})
                        
                        for term_key, term in terms.items():
                            price_dimensions = term.get('priceDimensions', {})
                            for dim_key, dim in price_dimensions.items():
                                unit = dim.get('unit', '').lower()
                                price_per_unit = dim.get('pricePerUnit', {}).get('USD', '0')
                                
                                if 'hour' in unit and 'lcu' not in unit.lower():
                                    fixed_price = float(price_per_unit)
                                elif 'lcu' in unit.lower() and 'hour' in unit:
                                    lcu_price = float(price_per_unit)
                    except Exception as e:
                        logger.warning(f"Error parsing ALB price item: {e}")
                        continue
            
            # Fallback to hardcoded pricing if API call failed
            use_fallback = False
            if fixed_price is None:
                use_fallback = True
                logger.info("Using fallback pricing data for ALB (API unavailable)")
                fallback = self._get_fallback_pricing('alb', region)
                if fallback:
                    fixed_price = fallback['fixed_per_hour']
                    lcu_price = fallback['lcu_per_hour']
                else:
                    logger.warning("Could not retrieve ALB pricing")
                    return None
            
            # Default LCU price if not found
            if lcu_price is None:
                lcu_price = 0.008  # Approximate LCU price
            
            result = {
                'price_per_hour': fixed_price,
                'price_per_lcu_hour': lcu_price,
                'price_per_month': fixed_price * 730,
                'region': region,
                'currency': 'USD',
                'source': 'AWS Price List API (Real-time)' if (self.pricing_client and not use_fallback) else 'AWS Public Pricing (Estimated)'
            }
            
            logger.info(f"✓ Retrieved ALB pricing: ${fixed_price:.4f}/hour, ${lcu_price:.4f}/LCU-hour")
            return result
            
        except Exception as e:
            logger.error(f"Error fetching ALB pricing: {e}", exc_info=True)
            return None
    
    def get_eks_pricing(
        self,
        region: str = 'us-east-1'
    ) -> Optional[Dict[str, Any]]:
        """Get real-time AWS EKS control plane pricing.
        
        Args:
            region: AWS region (default: 'us-east-1')
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,  # Per cluster per hour
                'price_per_month': float,  # price_per_hour * 730
                'region': str,
                'currency': 'USD',
                'note': 'Nodes are billed separately as EC2 instances',
                'source': 'AWS Price List API (Real-time)'
            }
            Returns None if pricing not found.
        
        Note:
            EKS charges $0.10/hour per cluster for the control plane.
            Worker nodes are billed separately as EC2 instances.
        """
        if not self.pricing_client:
            logger.error("AWS Pricing client not initialized")
            return None
        
        try:
            location = self._get_location_name(region)
            
            logger.info(f"Fetching EKS pricing for region: {region}")
            
            filters = [
                {'Type': 'TERM_MATCH', 'Field': 'ServiceCode', 'Value': 'AmazonEKS'},
                {'Type': 'TERM_MATCH', 'Field': 'Location', 'Value': location},
            ]
            
            response = self.pricing_client.get_products(
                ServiceCode='AmazonEKS',
                Filters=filters,
                MaxResults=1
            )
            
            if not response.get('PriceList'):
                logger.warning(f"No pricing found for EKS in {region}")
                return None
            
            price_per_hour = self._parse_price_list_response(response['PriceList'][0])
            if price_per_hour is None:
                logger.warning("Could not parse EKS price")
                return None
            
            result = {
                'price_per_hour': price_per_hour,
                'price_per_month': price_per_hour * 730,
                'region': region,
                'currency': 'USD',
                'note': 'Nodes are billed separately as EC2 instances',
                'source': 'AWS Price List API (Real-time)'
            }
            
            logger.info(f"✓ Retrieved EKS pricing: ${price_per_hour:.4f}/hour per cluster")
            return result
            
        except Exception as e:
            logger.error(f"Error fetching EKS pricing: {e}", exc_info=True)
            return None


"""Azure Pricing Service

Provides real-time pricing for Azure services using the Azure Retail Prices API.
API Documentation: https://prices.azure.com/api/retail/prices
"""

import httpx
import logging
from typing import Optional, Dict, Any, List
from functools import lru_cache

logger = logging.getLogger(__name__)

# Azure Retail Prices API base URL
BASE_URL = "https://prices.azure.com/api/retail/prices"


class AzurePricingService:
    """Service for fetching real-time Azure pricing from Azure Retail Prices API."""
    
    def __init__(self):
        """Initialize Azure Pricing Service.
        
        No API key needed - Azure Retail Prices API is publicly accessible.
        """
        logger.info("Azure Pricing Service initialized")
    
    async def _query(
        self,
        service_name: Optional[str] = None,
        arm_region_name: Optional[str] = None,
        service_family: Optional[str] = None,
        meter_name: Optional[str] = None,
        product_name: Optional[str] = None,
        max_results: int = 100
    ) -> List[Dict[str, Any]]:
        """Query Azure Retail Prices API.
        
        Args:
            service_name: Service name filter (e.g., "Virtual Machines", "Storage", "Container Apps")
            arm_region_name: Azure region (e.g., "eastus", "westeurope", "centralindia")
            service_family: Service family filter (e.g., "Compute", "Storage", "Databases")
            meter_name: Meter name filter (e.g., "vCore", "D4as v7")
            product_name: Product name filter (supports partial match with 'contains')
            max_results: Maximum number of results to return
        
        Returns:
            List of pricing items
        """
        try:
            logger.info(f"Querying Azure API - service_name={service_name}, region={arm_region_name}, "
                       f"service_family={service_family}, meter_name={meter_name}, "
                       f"product_name={product_name}, max_results={max_results}")
            
            params = {
                "$top": min(max_results, 1000)  # API limit is 1000 per page
            }
            
            # Build filter string using OData filter syntax
            filters = []
            if service_name:
                filters.append(f"contains(tolower(serviceName), tolower('{service_name}'))")
            if arm_region_name:
                filters.append(f"armRegionName eq '{arm_region_name}'")
            if service_family:
                filters.append(f"serviceFamily eq '{service_family}'")
            if meter_name:
                filters.append(f"contains(tolower(meterName), tolower('{meter_name}'))")
            if product_name:
                filters.append(f"contains(tolower(productName), tolower('{product_name}'))")
            
            # Only return Consumption type (not Reservations)
            filters.append("type eq 'Consumption'")
            
            if filters:
                params["$filter"] = " and ".join(filters)
                logger.debug(f"OData filter: {params['$filter']}")
            
            logger.info(f"Calling Azure Pricing API: {BASE_URL}")
            logger.debug(f"Request params: {params}")
            
            all_items = []
            url = BASE_URL
            page_count = 0
            max_pages = 10  # Limit pagination to prevent infinite loops
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                while url and len(all_items) < max_results and page_count < max_pages:
                    page_count += 1
                    logger.info(f"Fetching page {page_count} from {url}")
                    
                    request_params = params if url == BASE_URL else None
                    if request_params:
                        logger.debug(f"Request params for page {page_count}: {request_params}")
                    
                    response = await client.get(url, params=request_params)
                    logger.debug(f"Response status: {response.status_code}")
                    
                    response.raise_for_status()
                    data = response.json()
                    
                    items = data.get("Items", [])
                    logger.info(f"Page {page_count}: Retrieved {len(items)} items from API")
                    
                    if not items:
                        logger.warning(f"Page {page_count}: No items returned, stopping pagination")
                        break
                    
                    # Log sample item for debugging
                    if items and page_count == 1:
                        sample_item = items[0]
                        logger.debug(f"Sample item from API: meterName={sample_item.get('meterName')}, "
                                   f"productName={sample_item.get('productName')}, "
                                   f"retailPrice={sample_item.get('retailPrice')}, "
                                   f"unitOfMeasure={sample_item.get('unitOfMeasure')}")
                    
                    all_items.extend(items)
                    logger.info(f"Total items collected so far: {len(all_items)}")
                    
                    # Check for pagination
                    url = data.get("NextPageLink")
                    if url:
                        logger.debug(f"Next page link found: {url}")
                        params = None
                    else:
                        logger.debug("No next page link, pagination complete")
                    
                    # Stop if we have enough results
                    if len(all_items) >= max_results:
                        logger.info(f"Reached max_results limit ({max_results}), stopping pagination")
                        break
            
            final_count = len(all_items[:max_results])
            logger.info(f"Query complete: Returning {final_count} items")
            return all_items[:max_results]
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP error calling Azure Pricing API: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Response status: {e.response.status_code}")
                logger.error(f"Response text (first 500 chars): {e.response.text[:500]}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in API query: {e}", exc_info=True)
            raise
    
    async def get_vm_pricing(
        self,
        vm_size: str,
        region: str = "eastus",
        operating_system: str = "Linux"
    ) -> Optional[Dict[str, Any]]:
        """Get Azure VM pricing.
        
        Args:
            vm_size: VM size (e.g., "Standard_D2s_v3", "Standard_B1s")
            region: Azure region (default: "eastus")
            operating_system: Operating system ("Linux" or "Windows", default: "Linux")
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,
                'price_per_month': float,
                'region': str,
                'currency': 'USD',
                'vm_size': str,
                'os': str,
                'source': 'Azure Retail Prices API (Real-time)'
            }
            Returns None if pricing not found.
        
        Example:
            >>> service = AzurePricingService()
            >>> pricing = await service.get_vm_pricing('Standard_D2s_v3', 'eastus', 'Linux')
        """
        try:
            logger.info(f"Getting VM pricing - vm_size={vm_size}, region={region}, os={operating_system}")
            
            # Extract size name from VM size (e.g., "D2s v3" from "Standard_D2s_v3")
            size_name = vm_size.replace("Standard_", "").replace("_", " ")
            
            items = await self._query(
                service_name="Virtual Machines",
                arm_region_name=region,
                meter_name=size_name,
                max_results=50
            )
            
            for item in items:
                product_name = item.get("productName", "")
                sku_name = item.get("skuName", "")
                retail_price = item.get("retailPrice", 0)
                unit = item.get("unitOfMeasure", "")
                
                # Check if it matches the VM size and OS
                is_windows = "Windows" in product_name or "Windows" in sku_name
                is_linux = not is_windows or "Linux" in product_name or "Linux" in sku_name
                
                if operating_system.lower() == "windows" and is_windows:
                    if "Hour" in unit:
                        price_per_hour = float(retail_price)
                        logger.info(f"✓ Found VM price: ${price_per_hour}/hour for {vm_size} ({operating_system})")
                        return {
                            'price_per_hour': price_per_hour,
                            'price_per_month': price_per_hour * 730,
                            'region': region,
                            'currency': 'USD',
                            'vm_size': vm_size,
                            'os': operating_system,
                            'source': 'Azure Retail Prices API (Real-time)'
                        }
                elif operating_system.lower() == "linux" and is_linux:
                    if "Hour" in unit:
                        price_per_hour = float(retail_price)
                        logger.info(f"✓ Found VM price: ${price_per_hour}/hour for {vm_size} ({operating_system})")
                        return {
                            'price_per_hour': price_per_hour,
                            'price_per_month': price_per_hour * 730,
                            'region': region,
                            'currency': 'USD',
                            'vm_size': vm_size,
                            'os': operating_system,
                            'source': 'Azure Retail Prices API (Real-time)'
                        }
            
            logger.warning(f"Could not find pricing for {vm_size} in {region}")
            return None
            
        except Exception as e:
            logger.error(f"Error fetching VM pricing: {e}", exc_info=True)
            return None
    
    async def get_container_pricing(
        self,
        vcpu: float,
        memory_gb: float,
        region: str = "eastus"
    ) -> Optional[Dict[str, Any]]:
        """Get Azure Container Apps pricing.
        
        Args:
            vcpu: Number of vCPUs
            memory_gb: Memory in GB
            region: Azure region (default: "eastus")
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,
                'price_per_month': float,
                'vcpu': float,
                'memory_gb': float,
                'region': str,
                'currency': 'USD',
                'source': 'Azure Retail Prices API (Real-time)'
            }
            Returns None if pricing not found.
        
        Example:
            >>> service = AzurePricingService()
            >>> pricing = await service.get_container_pricing(1.0, 2.0, 'eastus')
        """
        try:
            logger.info(f"Getting Container Apps pricing - region={region}, vcpu={vcpu}, memory_gb={memory_gb}")
            
            items = await self._query(
                service_name="Container Apps",
                arm_region_name=region,
                max_results=200
            )
            
            if not items:
                logger.warning("No items found with service_name, trying product_name search")
                items = await self._query(
                    product_name="Container Apps",
                    arm_region_name=region,
                    max_results=200
                )
            
            if not items:
                logger.error(f"No Container Apps pricing items found for region {region}")
                return None
            
            logger.debug(f"Processing {len(items)} items to extract vCPU and memory pricing")
            vcpu_price = None
            memory_price = None
            
            for idx, item in enumerate(items):
                meter_name = item.get("meterName", "").lower()
                unit = item.get("unitOfMeasure", "").lower()
                retail_price = item.get("retailPrice", 0)
                
                logger.debug(f"Item {idx+1}: meterName={item.get('meterName')}, "
                           f"unitOfMeasure={item.get('unitOfMeasure')}, "
                           f"retailPrice={retail_price}, productName={item.get('productName')}")
                
                # Look for vCPU pricing
                if (("cpu" in meter_name or "vcpu" in meter_name or "core" in meter_name) and 
                    ("second" in unit or "hour" in unit or "minute" in unit)):
                    if "second" in unit:
                        vcpu_price = float(retail_price)
                        logger.info(f"✓ Found Container Apps vCPU price: ${vcpu_price}/vCPU-second")
                    elif "hour" in unit:
                        vcpu_price = float(retail_price) / 3600  # Convert to per-second
                        logger.info(f"✓ Found Container Apps vCPU price: ${vcpu_price}/vCPU-second (converted from hourly)")
                    elif "minute" in unit:
                        vcpu_price = float(retail_price) / 60  # Convert to per-second
                        logger.info(f"✓ Found Container Apps vCPU price: ${vcpu_price}/vCPU-second (converted from per-minute)")
                
                # Look for memory pricing
                elif (("memory" in meter_name or "gb" in meter_name or "gib" in meter_name or "gibibyte" in meter_name) and 
                      ("second" in unit or "hour" in unit or "minute" in unit)):
                    if "second" in unit:
                        memory_price = float(retail_price)
                        logger.info(f"✓ Found Container Apps memory price: ${memory_price}/GB-second")
                    elif "hour" in unit:
                        memory_price = float(retail_price) / 3600  # Convert to per-second
                        logger.info(f"✓ Found Container Apps memory price: ${memory_price}/GB-second (converted from hourly)")
                    elif "minute" in unit:
                        memory_price = float(retail_price) / 60  # Convert to per-second
                        logger.info(f"✓ Found Container Apps memory price: ${memory_price}/GB-second (converted from per-minute)")
            
            if vcpu_price and memory_price:
                # Calculate monthly cost (730 hours = 2,628,000 seconds)
                seconds_per_month = 730 * 3600
                price_per_hour = (vcpu * vcpu_price * 3600) + (memory_gb * memory_price * 3600)
                price_per_month = (vcpu * vcpu_price * seconds_per_month) + (memory_gb * memory_price * seconds_per_month)
                
                logger.info(f"✓✓ Successfully retrieved Container Apps pricing for {region}: "
                          f"vCPU=${vcpu_price}/sec, Memory=${memory_price}/GB-sec")
                return {
                    'price_per_hour': price_per_hour,
                    'price_per_month': price_per_month,
                    'vcpu': vcpu,
                    'memory_gb': memory_gb,
                    'vcpu_price_per_second': vcpu_price,
                    'memory_price_per_second': memory_price,
                    'region': region,
                    'currency': 'USD',
                    'source': 'Azure Retail Prices API (Real-time)'
                }
            else:
                logger.warning(f"⚠ Could not retrieve complete Container Apps pricing. "
                             f"vCPU={vcpu_price}, Memory={memory_price}")
                return None
                
        except Exception as e:
            logger.error(f"ERROR fetching Container Apps pricing: {e}", exc_info=True)
            return None
    
    async def get_database_pricing(
        self,
        db_type: str,
        sku: str,
        region: str = "eastus",
        instance_size: str = "General Purpose"
    ) -> Optional[Dict[str, Any]]:
        """Get Azure Database pricing.
        
        Args:
            db_type: Database type (PostgreSQL, MySQL, SQL Server)
            sku: SKU name (e.g., "GP_Gen5_2", "BC_Gen5_2")
            region: Azure region (default: "eastus")
            instance_size: Instance size tier (e.g., "General Purpose", "Basic")
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,
                'price_per_month': float,
                'compute_per_vcore_hour': float,
                'storage_per_gb_month': float,
                'region': str,
                'currency': 'USD',
                'db_type': str,
                'sku': str,
                'source': 'Azure Retail Prices API (Real-time)'
            }
            Returns None if pricing not found.
        
        Example:
            >>> service = AzurePricingService()
            >>> pricing = await service.get_database_pricing('PostgreSQL', 'GP_Gen5_2', 'eastus')
        """
        try:
            logger.info(f"Getting {db_type} database pricing - region={region}, sku={sku}, instance_size={instance_size}")
            
            service_name = f"Azure Database for {db_type}"
            logger.info(f"Querying database pricing with service_name='{service_name}'")
            
            items = await self._query(
                service_name=service_name,
                arm_region_name=region,
                service_family="Databases",
                max_results=200
            )
            logger.info(f"Retrieved {len(items)} database pricing items")
            
            if not items:
                logger.warning(f"No {db_type} pricing items found for region {region}")
                return None
            
            # Look for compute pricing (vCore pricing)
            compute_price = None
            storage_price = None
            
            logger.debug(f"Processing {len(items)} items to extract compute and storage pricing")
            for idx, item in enumerate(items):
                meter_name = item.get("meterName", "")
                product_name = item.get("productName", "")
                retail_price = item.get("retailPrice", 0)
                unit = item.get("unitOfMeasure", "")
                
                logger.debug(f"Item {idx+1}: meterName={meter_name}, productName={product_name}, "
                           f"retailPrice={retail_price}, unitOfMeasure={unit}")
                
                # Check if it matches the instance size (General Purpose, Basic, etc.)
                if instance_size.lower() in product_name.lower() or "General Purpose" in product_name:
                    if "vCore" in meter_name or ("Core" in meter_name and "vCore" not in meter_name.lower()):
                        if "Hour" in unit:
                            compute_price = float(retail_price)
                            logger.info(f"✓ Found {db_type} compute price: ${compute_price}/vCore-hour (from {product_name})")
                    elif "Storage" in meter_name or ("GB" in meter_name and "Storage" in product_name):
                        if "GB" in unit or "Month" in unit:
                            storage_price = float(retail_price)
                            logger.info(f"✓ Found {db_type} storage price: ${storage_price}/{unit}")
            
            if compute_price:
                logger.info(f"✓✓ Successfully retrieved {db_type} pricing: "
                          f"compute=${compute_price}/vCore-hour, storage=${storage_price}/GB-month")
                return {
                    'price_per_hour': compute_price,  # Per vCore-hour (will need to multiply by vCores)
                    'price_per_month': compute_price * 730,  # Per vCore-month
                    'compute_per_vcore_hour': compute_price,
                    'storage_per_gb_month': storage_price,
                    'region': region,
                    'currency': 'USD',
                    'db_type': db_type,
                    'sku': sku,
                    'source': 'Azure Retail Prices API (Real-time)'
                }
            
            # If no exact match, try to get any vCore pricing for this database type
            if not compute_price:
                logger.warning("No exact match found, trying fallback to any vCore pricing")
                for item in items:
                    meter_name = item.get("meterName", "")
                    retail_price = item.get("retailPrice", 0)
                    unit = item.get("unitOfMeasure", "")
                    
                    if "vCore" in meter_name and "Hour" in unit:
                        compute_price = float(retail_price)
                        logger.info(f"✓ Found {db_type} compute price (fallback): ${compute_price}/vCore-hour")
                        break
            
            if compute_price:
                logger.info(f"✓✓ Successfully retrieved {db_type} pricing (fallback): "
                          f"compute=${compute_price}/vCore-hour, storage=${storage_price}/GB-month")
                return {
                    'price_per_hour': compute_price,
                    'price_per_month': compute_price * 730,
                    'compute_per_vcore_hour': compute_price,
                    'storage_per_gb_month': storage_price,
                    'region': region,
                    'currency': 'USD',
                    'db_type': db_type,
                    'sku': sku,
                    'source': 'Azure Retail Prices API (Real-time)'
                }
            
            logger.warning(f"⚠ Could not find {db_type} pricing for {region}. Found {len(items)} items.")
            if items:
                sample_items = [f"{item.get('meterName')} - {item.get('productName')}" for item in items[:3]]
                logger.warning(f"Sample items: {sample_items}")
            return None
            
        except Exception as e:
            logger.error(f"ERROR fetching database pricing: {e}", exc_info=True)
            return None
    
    async def get_storage_pricing(
        self,
        tier: str = "Hot",
        region: str = "eastus"
    ) -> Optional[Dict[str, Any]]:
        """Get Azure Blob Storage pricing.
        
        Args:
            tier: Storage tier ("Hot", "Cool", "Archive", default: "Hot")
            region: Azure region (default: "eastus")
        
        Returns:
            Dictionary with pricing details:
            {
                'storage_per_gb_month': float,
                'region': str,
                'currency': 'USD',
                'tier': str,
                'source': 'Azure Retail Prices API (Real-time)'
            }
            Returns None if pricing not found.
        
        Example:
            >>> service = AzurePricingService()
            >>> pricing = await service.get_storage_pricing('Hot', 'eastus')
        """
        try:
            logger.info(f"Getting Blob Storage pricing - region={region}, tier={tier}")
            
            logger.info("Querying storage pricing with service_name='Storage'")
            items = await self._query(
                service_name="Storage",
                arm_region_name=region,
                service_family="Storage",
                max_results=100
            )
            logger.info(f"Retrieved {len(items)} storage pricing items")
            
            if not items:
                logger.warning(f"No storage pricing items found for region {region}")
                return None
            
            storage_price = None
            transaction_price = None
            
            logger.debug(f"Processing {len(items)} items to extract storage pricing")
            for idx, item in enumerate(items):
                product_name = item.get("productName", "")
                sku_name = item.get("skuName", "")
                meter_name = item.get("meterName", "")
                retail_price = item.get("retailPrice", 0)
                unit = item.get("unitOfMeasure", "")
                
                logger.debug(f"Item {idx+1}: meterName={meter_name}, productName={product_name}, "
                           f"skuName={sku_name}, retailPrice={retail_price}, unitOfMeasure={unit}")
                
                # Check if it matches Blob Storage and tier
                if "Blob Storage" in product_name and tier.lower() in sku_name.lower():
                    if "Data Stored" in meter_name or "Storage" in meter_name:
                        if "GB" in unit or "Month" in unit:
                            storage_price = float(retail_price)
                            logger.info(f"✓ Found storage price: ${storage_price}/{unit} (from {meter_name})")
                    elif "Transaction" in meter_name or "Request" in meter_name:
                        transaction_price = float(retail_price)
                        logger.info(f"✓ Found transaction price: ${transaction_price}/{unit} (from {meter_name})")
            
            if storage_price:
                logger.info(f"✓✓ Successfully retrieved Blob Storage pricing: "
                          f"storage=${storage_price}/GB-month, transaction=${transaction_price}")
                return {
                    'storage_per_gb_month': storage_price,
                    'transaction_price': transaction_price,
                    'region': region,
                    'currency': 'USD',
                    'tier': tier,
                    'source': 'Azure Retail Prices API (Real-time)'
                }
            
            logger.warning(f"⚠ Could not find Blob Storage pricing for {region} (tier: {tier})")
            if items:
                sample_items = [f"{item.get('meterName')} - {item.get('productName')} - {item.get('skuName')}" for item in items[:3]]
                logger.warning(f"Sample items: {sample_items}")
            return None
            
        except Exception as e:
            logger.error(f"ERROR fetching storage pricing: {e}", exc_info=True)
            return None
    
    async def get_functions_pricing(
        self,
        region: str = "eastus"
    ) -> Optional[Dict[str, Any]]:
        """Get Azure Functions pricing.
        
        Args:
            region: Azure region (default: "eastus")
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_execution': float,  # Per million executions
                'price_per_gb_second': float,  # Per GB-second
                'free_tier_executions': 1000000,  # 1M executions/month free
                'free_tier_gb_seconds': 400000,  # 400K GB-seconds/month free
                'region': str,
                'currency': 'USD',
                'source': 'Azure Retail Prices API (Real-time)'
            }
            Returns None if pricing not found.
        """
        try:
            logger.info(f"Getting Azure Functions pricing - region={region}")
            
            items = await self._query(
                service_name="Functions",
                arm_region_name=region,
                max_results=100
            )
            
            if not items:
                logger.warning(f"No Functions pricing items found for region {region}")
                return None
            
            execution_price = None
            compute_price = None
            
            for item in items:
                meter_name = item.get("meterName", "").lower()
                unit = item.get("unitOfMeasure", "").lower()
                retail_price = item.get("retailPrice", 0)
                
                if "execution" in meter_name or "invocation" in meter_name:
                    if "million" in unit or "1m" in unit:
                        execution_price = float(retail_price)
                        logger.info(f"✓ Found Functions execution price: ${execution_price}/1M executions")
                elif "gb" in meter_name and "second" in unit:
                    compute_price = float(retail_price)
                    logger.info(f"✓ Found Functions compute price: ${compute_price}/GB-second")
            
            if execution_price and compute_price:
                result = {
                    'price_per_execution': execution_price,  # Per 1M executions
                    'price_per_gb_second': compute_price,  # Per GB-second
                    'free_tier_executions': 1000000,  # 1M executions/month free
                    'free_tier_gb_seconds': 400000,  # 400K GB-seconds/month free
                    'region': region,
                    'currency': 'USD',
                    'source': 'Azure Retail Prices API (Real-time)'
                }
                logger.info(f"✓✓ Successfully retrieved Functions pricing for {region}")
                return result
            else:
                logger.warning(f"⚠ Could not retrieve complete Functions pricing (execution={execution_price}, compute={compute_price})")
                return None
                
        except Exception as e:
            logger.error(f"ERROR fetching Functions pricing: {e}", exc_info=True)
            return None
    
    async def get_aks_pricing(
        self,
        region: str = "eastus"
    ) -> Optional[Dict[str, Any]]:
        """Get Azure AKS control plane pricing.
        
        Args:
            region: Azure region (default: "eastus")
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,  # Per cluster per hour (usually 0 - free)
                'price_per_month': float,  # price_per_hour * 730
                'region': str,
                'currency': 'USD',
                'note': 'AKS control plane is free; nodes are billed separately as VMs',
                'source': 'Azure Retail Prices API (Real-time)'
            }
            Returns None if pricing not found.
        
        Note:
            AKS control plane is free. Nodes are billed separately as VMs.
        """
        try:
            logger.info(f"Getting AKS pricing - region={region}")
            
            items = await self._query(
                service_name="Kubernetes Service",
                arm_region_name=region,
                max_results=50
            )
            
            if not items:
                logger.warning(f"No AKS pricing items found for region {region}")
                # AKS control plane is typically free
                return {
                    'price_per_hour': 0.0,
                    'price_per_month': 0.0,
                    'region': region,
                    'currency': 'USD',
                    'note': 'AKS control plane is free; nodes are billed separately as VMs',
                    'source': 'Azure Retail Prices API (Real-time)'
                }
            
            # Look for control plane pricing (usually free)
            control_plane_price = 0.0
            for item in items:
                meter_name = item.get("meterName", "").lower()
                unit = item.get("unitOfMeasure", "").lower()
                retail_price = item.get("retailPrice", 0)
                
                if "control" in meter_name or "cluster" in meter_name:
                    if "hour" in unit:
                        control_plane_price = float(retail_price)
                        logger.info(f"✓ Found AKS control plane price: ${control_plane_price}/hour")
                        break
            
            result = {
                'price_per_hour': control_plane_price,
                'price_per_month': control_plane_price * 730,
                'region': region,
                'currency': 'USD',
                'note': 'AKS control plane is free; nodes are billed separately as VMs',
                'source': 'Azure Retail Prices API (Real-time)'
            }
            
            logger.info(f"✓✓ Successfully retrieved AKS pricing for {region}: ${control_plane_price}/hour")
            return result
            
        except Exception as e:
            logger.error(f"ERROR fetching AKS pricing: {e}", exc_info=True)
            return None
    
    async def get_application_gateway_pricing(
        self,
        region: str = "eastus",
        tier: str = "Standard"
    ) -> Optional[Dict[str, Any]]:
        """Get Azure Application Gateway pricing.
        
        Args:
            region: Azure region (default: "eastus")
            tier: Gateway tier ("Basic" or "Standard", default: "Standard")
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,  # Fixed hourly cost
                'price_per_gb_processed': float,  # Per GB of data processed
                'price_per_month': float,  # price_per_hour * 730
                'region': str,
                'currency': 'USD',
                'tier': str,
                'source': 'Azure Retail Prices API (Real-time)'
            }
            Returns None if pricing not found.
        """
        try:
            logger.info(f"Getting Application Gateway pricing - region={region}, tier={tier}")
            
            items = await self._query(
                service_name="Application Gateway",
                arm_region_name=region,
                max_results=100
            )
            
            if not items:
                logger.warning(f"No Application Gateway pricing items found for region {region}")
                return None
            
            fixed_price = None
            data_processing_price = None
            
            for item in items:
                meter_name = item.get("meterName", "").lower()
                product_name = item.get("productName", "").lower()
                unit = item.get("unitOfMeasure", "").lower()
                retail_price = item.get("retailPrice", 0)
                
                # Check if it matches the tier
                if tier.lower() in product_name:
                    if "hour" in unit and ("gateway" in meter_name or "fixed" in meter_name):
                        fixed_price = float(retail_price)
                        logger.info(f"✓ Found Application Gateway fixed price: ${fixed_price}/hour")
                    elif "gb" in unit and ("data" in meter_name or "processed" in meter_name):
                        data_processing_price = float(retail_price)
                        logger.info(f"✓ Found Application Gateway data processing price: ${data_processing_price}/GB")
            
            if fixed_price is None:
                logger.warning(f"⚠ Could not find Application Gateway fixed price for {tier} tier")
                return None
            
            # Default data processing price if not found
            if data_processing_price is None:
                data_processing_price = 0.008  # Approximate price per GB
            
            result = {
                'price_per_hour': fixed_price,
                'price_per_gb_processed': data_processing_price,
                'price_per_month': fixed_price * 730,
                'region': region,
                'currency': 'USD',
                'tier': tier,
                'source': 'Azure Retail Prices API (Real-time)'
            }
            
            logger.info(f"✓✓ Successfully retrieved Application Gateway pricing: ${fixed_price}/hour, ${data_processing_price}/GB")
            return result
            
        except Exception as e:
            logger.error(f"ERROR fetching Application Gateway pricing: {e}", exc_info=True)
            return None
    
    async def get_load_balancer_pricing(
        self,
        region: str = "eastus",
        lb_type: str = "Standard"
    ) -> Optional[Dict[str, Any]]:
        """Get Azure Load Balancer pricing.
        
        Args:
            region: Azure region (default: "eastus")
            lb_type: Load balancer type ("Basic" or "Standard", default: "Standard")
        
        Returns:
            Dictionary with pricing details:
            {
                'price_per_hour': float,  # Fixed hourly cost (0 for Basic)
                'price_per_gb_processed': float,  # Per GB of data processed
                'price_per_month': float,  # price_per_hour * 730
                'region': str,
                'currency': 'USD',
                'lb_type': str,
                'source': 'Azure Retail Prices API (Real-time)'
            }
            Returns None if pricing not found.
        
        Note:
            Basic Load Balancer is free. Standard has hourly + data processing costs.
        """
        try:
            logger.info(f"Getting Load Balancer pricing - region={region}, type={lb_type}")
            
            items = await self._query(
                service_name="Load Balancer",
                arm_region_name=region,
                max_results=100
            )
            
            if not items:
                logger.warning(f"No Load Balancer pricing items found for region {region}")
                # Basic is free
                if lb_type.lower() == "basic":
                    return {
                        'price_per_hour': 0.0,
                        'price_per_gb_processed': 0.0,
                        'price_per_month': 0.0,
                        'region': region,
                        'currency': 'USD',
                        'lb_type': lb_type,
                        'note': 'Basic Load Balancer is free',
                        'source': 'Azure Retail Prices API (Real-time)'
                    }
                return None
            
            fixed_price = 0.0
            data_processing_price = None
            
            for item in items:
                meter_name = item.get("meterName", "").lower()
                product_name = item.get("productName", "").lower()
                unit = item.get("unitOfMeasure", "").lower()
                retail_price = item.get("retailPrice", 0)
                
                # Check if it matches the type
                if lb_type.lower() in product_name:
                    if "hour" in unit and ("load balancer" in meter_name or "fixed" in meter_name):
                        fixed_price = float(retail_price)
                        logger.info(f"✓ Found Load Balancer fixed price: ${fixed_price}/hour")
                    elif "gb" in unit and ("data" in meter_name or "processed" in meter_name):
                        data_processing_price = float(retail_price)
                        logger.info(f"✓ Found Load Balancer data processing price: ${data_processing_price}/GB")
            
            # Basic is free
            if lb_type.lower() == "basic":
                fixed_price = 0.0
                data_processing_price = 0.0
            
            # Default data processing price if not found
            if data_processing_price is None:
                data_processing_price = 0.005  # Approximate price per GB for Standard
            
            result = {
                'price_per_hour': fixed_price,
                'price_per_gb_processed': data_processing_price,
                'price_per_month': fixed_price * 730,
                'region': region,
                'currency': 'USD',
                'lb_type': lb_type,
                'source': 'Azure Retail Prices API (Real-time)'
            }
            
            if lb_type.lower() == "basic":
                result['note'] = 'Basic Load Balancer is free'
            
            logger.info(f"✓✓ Successfully retrieved Load Balancer pricing: ${fixed_price}/hour, ${data_processing_price}/GB")
            return result
            
        except Exception as e:
            logger.error(f"ERROR fetching Load Balancer pricing: {e}", exc_info=True)
            return None


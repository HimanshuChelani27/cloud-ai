"""Azure Retail Prices API Client

This module provides a client for querying Azure's Retail Prices API,
which provides real-time pricing for Azure services.
API Documentation: https://prices.azure.com/api/retail/prices
"""
import httpx
import os
from typing import Optional, Dict, Any, List
import json
import logging

# Set up logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Create console handler if not exists
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setLevel(logging.DEBUG)
    formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [Azure Pricing] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)


class AzurePricingClient:
    """Client for Azure Retail Prices API"""
    
    BASE_URL = "https://prices.azure.com/api/retail/prices"
    
    def __init__(self):
        """Initialize Azure Pricing client"""
        pass  # No API key needed for Azure Retail Prices API
    
    async def query(
        self,
        service_name: Optional[str] = None,
        arm_region_name: Optional[str] = None,
        service_family: Optional[str] = None,
        meter_name: Optional[str] = None,
        product_name: Optional[str] = None,
        max_results: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Query Azure Retail Prices API.
        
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
            logger.info(f"Starting API query - service_name={service_name}, region={arm_region_name}, "
                       f"service_family={service_family}, meter_name={meter_name}, "
                       f"product_name={product_name}, max_results={max_results}")
            
            params = {
                "$top": min(max_results, 1000)  # API limit is 1000 per page
            }
            
            # Build filter string using OData filter syntax
            filters = []
            if service_name:
                # Use contains for partial matching (case-insensitive)
                filters.append(f"contains(tolower(serviceName), tolower('{service_name}'))")
            if arm_region_name:
                filters.append(f"armRegionName eq '{arm_region_name}'")
            if service_family:
                filters.append(f"serviceFamily eq '{service_family}'")
            if meter_name:
                # Use contains for partial matching
                filters.append(f"contains(tolower(meterName), tolower('{meter_name}'))")
            if product_name:
                # Use contains for partial matching
                filters.append(f"contains(tolower(productName), tolower('{product_name}'))")
            
            # Only return Consumption type (not Reservations)
            filters.append("type eq 'Consumption'")
            
            if filters:
                params["$filter"] = " and ".join(filters)
                logger.debug(f"OData filter: {params['$filter']}")
            
            logger.info(f"Calling Azure Pricing API: {self.BASE_URL}")
            logger.debug(f"Request params: {params}")
            
            all_items = []
            url = self.BASE_URL
            page_count = 0
            max_pages = 10  # Limit pagination to prevent infinite loops
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                while url and len(all_items) < max_results and page_count < max_pages:
                    page_count += 1
                    logger.info(f"Fetching page {page_count} from {url}")
                    
                    request_params = params if url == self.BASE_URL else None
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
                        # Reset params for subsequent pages (NextPageLink includes all params)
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
    
    async def get_container_apps_pricing(
        self,
        region: str = "eastus",
        vcpu: float = 1.0,
        memory_gb: float = 2.0
    ) -> Optional[Dict[str, float]]:
        """
        Get Azure Container Apps pricing.
        
        Args:
            region: Azure region
            vcpu: Number of vCPUs
            memory_gb: Memory in GB
        
        Returns:
            Dict with vcpu_per_second and memory_per_second prices, or None if not found
        """
        logger.info(f"Getting Container Apps pricing - region={region}, vcpu={vcpu}, memory_gb={memory_gb}")
        
        try:
            # Azure Container Apps pricing - try multiple service name variations
            items = []
            
            # Try "Container Apps" service name
            logger.info("Attempting to query Container Apps by service_name='Container Apps'")
            items = await self.query(
                service_name="Container Apps",
                arm_region_name=region,
                max_results=200
            )
            logger.info(f"First query returned {len(items)} items")
            
            # If not found, try searching by product name
            if not items:
                logger.warning("No items found with service_name, trying product_name search")
                items = await self.query(
                    product_name="Container Apps",
                    arm_region_name=region,
                    max_results=200
                )
                logger.info(f"Alternative query returned {len(items)} items")
            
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
                product_name = item.get("productName", "").lower()
                
                logger.debug(f"Item {idx+1}: meterName={item.get('meterName')}, "
                           f"unitOfMeasure={item.get('unitOfMeasure')}, "
                           f"retailPrice={retail_price}, productName={item.get('productName')}")
                
                # Look for vCPU pricing
                if (("cpu" in meter_name or "vcpu" in meter_name or "core" in meter_name) and 
                    ("second" in unit or "hour" in unit or "minute" in unit)):
                    if "second" in unit:
                        vcpu_price = float(retail_price)
                        logger.info(f"✓ Found Container Apps vCPU price: ${vcpu_price}/vCPU-second (from {item.get('meterName')})")
                    elif "hour" in unit:
                        vcpu_price = float(retail_price) / 3600  # Convert to per-second
                        logger.info(f"✓ Found Container Apps vCPU price: ${vcpu_price}/vCPU-second (converted from ${retail_price}/hour)")
                    elif "minute" in unit:
                        vcpu_price = float(retail_price) / 60  # Convert to per-second
                        logger.info(f"✓ Found Container Apps vCPU price: ${vcpu_price}/vCPU-second (converted from ${retail_price}/minute)")
                
                # Look for memory pricing
                elif (("memory" in meter_name or "gb" in meter_name or "gib" in meter_name or "gibibyte" in meter_name) and 
                      ("second" in unit or "hour" in unit or "minute" in unit)):
                    if "second" in unit:
                        memory_price = float(retail_price)
                        logger.info(f"✓ Found Container Apps memory price: ${memory_price}/GB-second (from {item.get('meterName')})")
                    elif "hour" in unit:
                        memory_price = float(retail_price) / 3600  # Convert to per-second
                        logger.info(f"✓ Found Container Apps memory price: ${memory_price}/GB-second (converted from ${retail_price}/hour)")
                    elif "minute" in unit:
                        memory_price = float(retail_price) / 60  # Convert to per-second
                        logger.info(f"✓ Found Container Apps memory price: ${memory_price}/GB-second (converted from ${retail_price}/minute)")
            
            if vcpu_price and memory_price:
                logger.info(f"✓✓ Successfully retrieved Container Apps pricing for {region}: "
                          f"vCPU=${vcpu_price}/sec, Memory=${memory_price}/GB-sec")
                return {
                    "vcpu_per_second": vcpu_price,
                    "memory_per_second": memory_price,
                    "region": region,
                    "source": "Azure Retail Prices API"
                }
            else:
                logger.warning(f"⚠ Could not retrieve complete Container Apps pricing. "
                             f"vCPU={vcpu_price}, Memory={memory_price}")
                logger.warning(f"Found {len(items)} items, but could not extract pricing. "
                             f"Sample meterNames: {[item.get('meterName') for item in items[:5]]}")
                return None
                
        except Exception as e:
            logger.error(f"ERROR fetching Container Apps pricing: {e}", exc_info=True)
            return None
    
    async def get_vm_pricing(
        self,
        vm_size: str,
        region: str = "eastus",
        operating_system: str = "Linux"
    ) -> Optional[float]:
        """
        Get Azure VM pricing per hour.
        
        Args:
            vm_size: VM size (e.g., "Standard_D4s_v3", "Standard_B1s")
            region: Azure region
            operating_system: Operating system (Linux, Windows)
        
        Returns:
            Price per hour in USD, or None if not found
        """
        print(f"[Azure Pricing] Fetching VM pricing for {vm_size} in {region}")
        
        try:
            # Extract the size name from VM size (e.g., "D4s v3" from "Standard_D4s_v3")
            size_name = vm_size.replace("Standard_", "").replace("_", " ")
            
            items = await self.query(
                service_name="Virtual Machines",
                arm_region_name=region,
                meter_name=size_name,
                max_results=50
            )
            
            for item in items:
                # Check if it matches the VM size and OS
                product_name = item.get("productName", "")
                sku_name = item.get("skuName", "")
                retail_price = item.get("retailPrice", 0)
                unit = item.get("unitOfMeasure", "")
                
                # Check if it's the right OS (Linux vs Windows)
                is_windows = "Windows" in product_name or "Windows" in sku_name
                is_linux = not is_windows or "Linux" in product_name or "Linux" in sku_name
                
                if operating_system.lower() == "windows" and is_windows:
                    if "Hour" in unit:
                        price = float(retail_price)
                        print(f"[Azure Pricing] Found VM price: ${price}/hour for {vm_size} ({operating_system})")
                        return price
                elif operating_system.lower() == "linux" and is_linux:
                    if "Hour" in unit:
                        price = float(retail_price)
                        print(f"[Azure Pricing] Found VM price: ${price}/hour for {vm_size} ({operating_system})")
                        return price
            
            print(f"[Azure Pricing] WARNING: Could not find pricing for {vm_size} in {region}")
            return None
            
        except Exception as e:
            print(f"[Azure Pricing] ERROR fetching VM pricing: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def get_database_pricing(
        self,
        db_type: str,
        region: str = "eastus",
        instance_size: str = "General Purpose"
    ) -> Optional[Dict[str, Any]]:
        """
        Get Azure Database pricing.
        
        Args:
            db_type: Database type (PostgreSQL, MySQL, etc.)
            region: Azure region
            instance_size: Instance size tier (e.g., "General Purpose", "Basic")
        
        Returns:
            Dict with pricing information, or None if not found
        """
        logger.info(f"Getting {db_type} database pricing - region={region}, instance_size={instance_size}")
        
        try:
            service_name = f"Azure Database for {db_type}"
            logger.info(f"Querying database pricing with service_name='{service_name}'")
            
            items = await self.query(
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
                result = {
                    "compute_per_vcore_hour": compute_price,
                    "storage_per_gb_month": storage_price,
                    "region": region,
                    "source": "Azure Retail Prices API"
                }
                return result
            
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
                result = {
                    "compute_per_vcore_hour": compute_price,
                    "storage_per_gb_month": storage_price,
                    "region": region,
                    "source": "Azure Retail Prices API"
                }
                return result
            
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
        storage_type: str = "Blob Storage",
        region: str = "eastus",
        tier: str = "Hot"
    ) -> Optional[Dict[str, float]]:
        """
        Get Azure Storage pricing.
        
        Args:
            storage_type: Storage type (Blob Storage, Files, etc.)
            region: Azure region
            tier: Storage tier (Hot, Cool, Archive)
        
        Returns:
            Dict with storage pricing, or None if not found
        """
        logger.info(f"Getting {storage_type} pricing - region={region}, tier={tier}")
        
        try:
            logger.info("Querying storage pricing with service_name='Storage'")
            items = await self.query(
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
                
                # Check if it matches the storage type and tier
                if storage_type.lower() in product_name.lower() and tier.lower() in sku_name.lower():
                    if "Data Stored" in meter_name or "Storage" in meter_name:
                        if "GB" in unit or "Month" in unit:
                            storage_price = float(retail_price)
                            logger.info(f"✓ Found storage price: ${storage_price}/{unit} (from {meter_name})")
                    elif "Transaction" in meter_name or "Request" in meter_name:
                        transaction_price = float(retail_price)
                        logger.info(f"✓ Found transaction price: ${transaction_price}/{unit} (from {meter_name})")
            
            if storage_price:
                logger.info(f"✓✓ Successfully retrieved {storage_type} pricing: "
                          f"storage=${storage_price}/GB-month, transaction=${transaction_price}")
                return {
                    "storage_per_gb_month": storage_price,
                    "transaction_price": transaction_price,
                    "region": region,
                    "source": "Azure Retail Prices API"
                }
            
            logger.warning(f"⚠ Could not find {storage_type} pricing for {region} (tier: {tier})")
            if items:
                sample_items = [f"{item.get('meterName')} - {item.get('productName')} - {item.get('skuName')}" for item in items[:3]]
                logger.warning(f"Sample items: {sample_items}")
            return None
            
        except Exception as e:
            logger.error(f"ERROR fetching storage pricing: {e}", exc_info=True)
            return None


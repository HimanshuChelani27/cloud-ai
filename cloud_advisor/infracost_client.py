"""Infracost Cloud Pricing API Client

This module provides a client for querying Infracost's Cloud Pricing API,
which provides real-time pricing for AWS, Azure, and GCP services.
Documentation: https://www.infracost.io/docs/supported_resources/cloud_pricing_api/
"""
import httpx
import os
from typing import Optional, Dict, Any, List
from dataclasses import dataclass


@dataclass
class InfracostProduct:
    """Represents a product from Infracost API"""
    vendor_name: str
    service: str
    product_family: str
    region: str
    attributes: Dict[str, str]
    prices: List[Dict[str, Any]]


class InfracostClient:
    """Client for Infracost Cloud Pricing API (GraphQL)"""
    
    BASE_URL = "https://pricing.api.infracost.io/graphql"
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Infracost client.
        
        Args:
            api_key: Infracost API key. If not provided, will try to get from INFRACOST_API_KEY env var.
        """
        self.api_key = api_key or os.getenv("INFRACOST_API_KEY")
        if not self.api_key:
            raise ValueError("Infracost API key is required. Set INFRACOST_API_KEY environment variable or pass api_key parameter.")
    
    async def query(self, query: str, variables: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Execute a GraphQL query against Infracost API.
        
        Args:
            query: GraphQL query string
            variables: Optional query variables
        
        Returns:
            JSON response from the API
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {
                    "X-Api-Key": self.api_key,
                    "Content-Type": "application/json"
                }
                payload = {"query": query}
                if variables:
                    payload["variables"] = variables
                
                response = await client.post(self.BASE_URL, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                
                if "errors" in data:
                    raise Exception(f"GraphQL errors: {data['errors']}")
                
                return data.get("data", {})
        except httpx.HTTPError as e:
            print(f"Infracost API HTTP error: {e}")
            raise
        except Exception as e:
            print(f"Infracost API error: {e}")
            raise
    
    async def get_product_price(
        self,
        vendor_name: str,
        service: str,
        product_family: str,
        region: str,
        attribute_filters: List[Dict[str, str]],
        purchase_option: str = "on_demand"
    ) -> Optional[float]:
        """
        Get price for a specific product.
        
        Args:
            vendor_name: Cloud vendor (aws, azure, gcp)
            service: Service name (e.g., AmazonEC2, Virtual Machines, Compute Engine)
            product_family: Product family (e.g., Compute Instance, Storage, Database)
            region: Region (e.g., us-east-1, eastus, us-east1)
            attribute_filters: List of attribute filters like [{"key": "instanceType", "value": "m3.large"}]
            purchase_option: Purchase option (on_demand, reserved, spot, etc.)
        
        Returns:
            Price in USD, or None if not found
        """
        # Build attribute filters for GraphQL
        attr_filters_str = ", ".join([
            f'{{key: "{f["key"]}", value: "{f["value"]}"}}'
            for f in attribute_filters
        ])
        
        query = f"""
        query {{
            products(
                filter: {{
                    vendorName: "{vendor_name}",
                    service: "{service}",
                    productFamily: "{product_family}",
                    region: "{region}",
                    attributeFilters: [{attr_filters_str}]
                }}
            ) {{
                prices(filter: {{purchaseOption: "{purchase_option}"}}) {{
                    USD
                }}
            }}
        }}
        """
        
        try:
            data = await self.query(query)
            products = data.get("products", [])
            
            if products and products[0].get("prices"):
                price = products[0]["prices"][0].get("USD")
                if price:
                    return float(price)
            
            return None
        except Exception as e:
            print(f"Error getting product price: {e}")
            return None
    
    async def get_ec2_instance_price(
        self,
        instance_type: str,
        region: str = "us-east-1",
        operating_system: str = "Linux",
        tenancy: str = "Shared"
    ) -> Optional[float]:
        """
        Get EC2 instance price per hour.
        
        Args:
            instance_type: EC2 instance type (e.g., m3.large, t3.medium)
            region: AWS region
            operating_system: Operating system (Linux, Windows, etc.)
            tenancy: Tenancy (Shared, Dedicated, Host)
        
        Returns:
            Price per hour in USD, or None if not found
        """
        attribute_filters = [
            {"key": "instanceType", "value": instance_type},
            {"key": "operatingSystem", "value": operating_system},
            {"key": "tenancy", "value": tenancy},
            {"key": "capacitystatus", "value": "Used"},
            {"key": "preInstalledSw", "value": "NA"}
        ]
        
        return await self.get_product_price(
            vendor_name="aws",
            service="AmazonEC2",
            product_family="Compute Instance",
            region=region,
            attribute_filters=attribute_filters,
            purchase_option="on_demand"
        )
    
    async def get_fargate_price(
        self,
        region: str = "us-east-1"
    ) -> Optional[Dict[str, float]]:
        """
        Get ECS Fargate pricing (vCPU and memory per hour).
        
        Args:
            region: AWS region
        
        Returns:
            Dict with vcpu_per_hour and memory_per_hour prices, or None if not found
        """
        # Fargate pricing is typically per vCPU-hour and per GB-hour
        # Try to get pricing for Fargate compute
        
        # vCPU pricing
        vcpu_filters = [
            {"key": "usagetype", "value": "Fargate-vCPU-Hours"},
            {"key": "regionCode", "value": region}
        ]
        
        vcpu_price = await self.get_product_price(
            vendor_name="aws",
            service="AmazonECS",
            product_family="Compute",
            region=region,
            attribute_filters=vcpu_filters,
            purchase_option="on_demand"
        )
        
        # Memory pricing
        memory_filters = [
            {"key": "usagetype", "value": "Fargate-GB-Hours"},
            {"key": "regionCode", "value": region}
        ]
        
        memory_price = await self.get_product_price(
            vendor_name="aws",
            service="AmazonECS",
            product_family="Compute",
            region=region,
            attribute_filters=memory_filters,
            purchase_option="on_demand"
        )
        
        if vcpu_price and memory_price:
            return {
                "vcpu_per_hour": vcpu_price,
                "memory_per_hour": memory_price
            }
        
        return None
    
    async def get_azure_vm_price(
        self,
        vm_size: str,
        region: str = "eastus",
        operating_system: str = "Linux"
    ) -> Optional[float]:
        """
        Get Azure VM price per hour.
        
        Args:
            vm_size: VM size (e.g., Standard_B1s, Standard_D2s_v3)
            region: Azure region
            operating_system: Operating system (Linux, Windows)
        
        Returns:
            Price per hour in USD, or None if not found
        """
        attribute_filters = [
            {"key": "armSkuName", "value": vm_size},
            {"key": "productName", "value": f"Virtual Machines {vm_size} Series"},
            {"key": "meterName", "value": "Compute Hours"}
        ]
        
        return await self.get_product_price(
            vendor_name="azure",
            service="Virtual Machines",
            product_family="Compute",
            region=region,
            attribute_filters=attribute_filters,
            purchase_option="Consumption"
        )
    
    async def get_gcp_compute_price(
        self,
        machine_type: str,
        region: str = "us-east1"
    ) -> Optional[float]:
        """
        Get GCP Compute Engine price per hour.
        
        Args:
            machine_type: Machine type (e.g., n1-standard-1, e2-medium)
            region: GCP region
        
        Returns:
            Price per hour in USD, or None if not found
        """
        attribute_filters = [
            {"key": "machineType", "value": machine_type},
            {"key": "description", "value": "Instance Core running"}
        ]
        
        return await self.get_product_price(
            vendor_name="gcp",
            service="Compute Engine",
            product_family="Compute Instance",
            region=region,
            attribute_filters=attribute_filters,
            purchase_option="on_demand"
        )
    
    async def get_cloud_run_price(
        self,
        region: str = "us-central1"
    ) -> Optional[Dict[str, float]]:
        """
        Get Cloud Run pricing (vCPU and memory per second).
        
        Args:
            region: GCP region
        
        Returns:
            Dict with vcpu_per_second and memory_per_second prices, or None if not found
        """
        # Cloud Run pricing is per vCPU-second and per GB-second
        # This is a simplified query - actual Cloud Run pricing might be more complex
        
        # Try to get Cloud Run compute pricing
        vcpu_filters = [
            {"key": "description", "value": "Cloud Run vCPU Time"},
            {"key": "region", "value": region}
        ]
        
        vcpu_price = await self.get_product_price(
            vendor_name="gcp",
            service="Cloud Run",
            product_family="Compute",
            region=region,
            attribute_filters=vcpu_filters,
            purchase_option="on_demand"
        )
        
        memory_filters = [
            {"key": "description", "value": "Cloud Run Memory Time"},
            {"key": "region", "value": region}
        ]
        
        memory_price = await self.get_product_price(
            vendor_name="gcp",
            service="Cloud Run",
            product_family="Compute",
            region=region,
            attribute_filters=memory_filters,
            purchase_option="on_demand"
        )
        
        if vcpu_price and memory_price:
            return {
                "vcpu_per_second": vcpu_price,
                "memory_per_second": memory_price
            }
        
        return None


"""Pricing Cache Service

Provides caching for pricing data to reduce redundant API calls.
Supports Redis for distributed caching with fallback to in-memory dict.
"""

import json
import hashlib
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import os

logger = logging.getLogger(__name__)

# Try to import Redis
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available, using in-memory cache only")


class PricingCache:
    """Cache service for pricing data with Redis support and in-memory fallback."""
    
    def __init__(self, redis_url: Optional[str] = None, default_ttl: int = 86400):
        """Initialize Pricing Cache.
        
        Args:
            redis_url: Redis connection URL (e.g., 'redis://localhost:6379/0')
                      If None, uses REDIS_URL env var or in-memory cache
            default_ttl: Default TTL in seconds (default: 86400 = 24 hours)
        """
        self.default_ttl = default_ttl
        self.redis_client = None
        self.memory_cache: Dict[str, Dict[str, Any]] = {}
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'invalidations': 0
        }
        
        # Try to connect to Redis
        if REDIS_AVAILABLE:
            try:
                redis_url = redis_url or os.getenv('REDIS_URL', 'redis://localhost:6379/0')
                self.redis_client = redis.from_url(redis_url, decode_responses=True)
                # Test connection
                self.redis_client.ping()
                logger.info(f"Connected to Redis at {redis_url}")
            except Exception as e:
                logger.warning(f"Could not connect to Redis: {e}. Using in-memory cache.")
                self.redis_client = None
        else:
            logger.info("Using in-memory cache (Redis not available)")
    
    def _make_key(self, provider: str, service: str, params: Dict[str, Any]) -> str:
        """Generate cache key from provider, service, and params.
        
        Args:
            provider: Cloud provider ('aws', 'azure', 'gcp')
            service: Service name ('ec2', 'rds', 'container', etc.)
            params: Parameters dict
        
        Returns:
            Cache key string: 'pricing:{provider}:{service}:{params_hash}'
        """
        # Sort params for consistent hashing
        params_str = json.dumps(params, sort_keys=True)
        params_hash = hashlib.md5(params_str.encode()).hexdigest()[:16]
        return f"pricing:{provider}:{service}:{params_hash}"
    
    def get(self, provider: str, service: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get cached pricing data.
        
        Args:
            provider: Cloud provider ('aws', 'azure', 'gcp')
            service: Service name ('ec2', 'rds', 'container', etc.)
            params: Parameters dict
        
        Returns:
            Cached pricing data dict, or None if not found/expired
        """
        cache_key = self._make_key(provider, service, params)
        
        try:
            if self.redis_client:
                # Try Redis first
                cached_data = self.redis_client.get(cache_key)
                if cached_data:
                    self.stats['hits'] += 1
                    logger.debug(f"Cache HIT (Redis): {cache_key}")
                    return json.loads(cached_data)
                else:
                    self.stats['misses'] += 1
                    logger.debug(f"Cache MISS (Redis): {cache_key}")
                    return None
            else:
                # Use in-memory cache
                if cache_key in self.memory_cache:
                    cache_entry = self.memory_cache[cache_key]
                    # Check if expired
                    if datetime.now() < cache_entry['expires_at']:
                        self.stats['hits'] += 1
                        logger.debug(f"Cache HIT (Memory): {cache_key}")
                        return cache_entry['data']
                    else:
                        # Expired, remove it
                        del self.memory_cache[cache_key]
                        self.stats['misses'] += 1
                        logger.debug(f"Cache MISS (Memory - expired): {cache_key}")
                        return None
                else:
                    self.stats['misses'] += 1
                    logger.debug(f"Cache MISS (Memory): {cache_key}")
                    return None
        except Exception as e:
            logger.error(f"Error getting from cache: {e}", exc_info=True)
            self.stats['misses'] += 1
            return None
    
    def set(
        self,
        provider: str,
        service: str,
        params: Dict[str, Any],
        data: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Set cached pricing data.
        
        Args:
            provider: Cloud provider ('aws', 'azure', 'gcp')
            service: Service name ('ec2', 'rds', 'container', etc.)
            params: Parameters dict
            data: Pricing data to cache
            ttl: TTL in seconds (default: self.default_ttl)
        
        Returns:
            True if successful, False otherwise
        """
        cache_key = self._make_key(provider, service, params)
        ttl = ttl or self.default_ttl
        
        try:
            if self.redis_client:
                # Store in Redis
                cached_data = json.dumps(data)
                self.redis_client.setex(cache_key, ttl, cached_data)
                self.stats['sets'] += 1
                logger.debug(f"Cache SET (Redis): {cache_key} (TTL: {ttl}s)")
                return True
            else:
                # Store in memory
                expires_at = datetime.now() + timedelta(seconds=ttl)
                self.memory_cache[cache_key] = {
                    'data': data,
                    'expires_at': expires_at
                }
                self.stats['sets'] += 1
                logger.debug(f"Cache SET (Memory): {cache_key} (TTL: {ttl}s)")
                return True
        except Exception as e:
            logger.error(f"Error setting cache: {e}", exc_info=True)
            return False
    
    def invalidate(self, provider: str, service: str, params: Dict[str, Any]) -> bool:
        """Invalidate cached pricing data.
        
        Args:
            provider: Cloud provider ('aws', 'azure', 'gcp')
            service: Service name ('ec2', 'rds', 'container', etc.)
            params: Parameters dict
        
        Returns:
            True if successful, False otherwise
        """
        cache_key = self._make_key(provider, service, params)
        
        try:
            if self.redis_client:
                deleted = self.redis_client.delete(cache_key)
                if deleted:
                    self.stats['invalidations'] += 1
                    logger.debug(f"Cache INVALIDATED (Redis): {cache_key}")
                    return True
                return False
            else:
                if cache_key in self.memory_cache:
                    del self.memory_cache[cache_key]
                    self.stats['invalidations'] += 1
                    logger.debug(f"Cache INVALIDATED (Memory): {cache_key}")
                    return True
                return False
        except Exception as e:
            logger.error(f"Error invalidating cache: {e}", exc_info=True)
            return False
    
    def invalidate_provider(self, provider: str) -> int:
        """Invalidate all cached data for a provider.
        
        Args:
            provider: Cloud provider ('aws', 'azure', 'gcp')
        
        Returns:
            Number of keys invalidated
        """
        pattern = f"pricing:{provider}:*"
        count = 0
        
        try:
            if self.redis_client:
                # Use SCAN to find all matching keys
                cursor = 0
                while True:
                    cursor, keys = self.redis_client.scan(cursor, match=pattern, count=100)
                    if keys:
                        deleted = self.redis_client.delete(*keys)
                        count += deleted
                    if cursor == 0:
                        break
                self.stats['invalidations'] += count
                logger.info(f"Invalidated {count} cache keys for provider: {provider}")
                return count
            else:
                # In-memory: iterate and delete matching keys
                keys_to_delete = [k for k in self.memory_cache.keys() if k.startswith(f"pricing:{provider}:")]
                for key in keys_to_delete:
                    del self.memory_cache[key]
                    count += 1
                self.stats['invalidations'] += count
                logger.info(f"Invalidated {count} cache keys for provider: {provider}")
                return count
        except Exception as e:
            logger.error(f"Error invalidating provider cache: {e}", exc_info=True)
            return count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache stats:
            {
                'hits': int,
                'misses': int,
                'sets': int,
                'invalidations': int,
                'hit_rate': float,
                'backend': 'redis' or 'memory'
            }
        """
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0.0
        
        return {
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'sets': self.stats['sets'],
            'invalidations': self.stats['invalidations'],
            'hit_rate': round(hit_rate, 2),
            'backend': 'redis' if self.redis_client else 'memory',
            'memory_cache_size': len(self.memory_cache) if not self.redis_client else 0
        }


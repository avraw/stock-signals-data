import os
import json
import logging
from typing import Optional, Any, Union
import redis
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'))
logger = logging.getLogger(__name__)

class RedisCache:
    _instance: Optional['RedisCache'] = None
    _client: Optional[redis.Redis] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(RedisCache, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize Redis connection"""
        try:
            self._client = redis.Redis(
                host=os.getenv('REDIS_HOST', 'localhost'),
                port=int(os.getenv('REDIS_PORT', 6379)),
                db=int(os.getenv('REDIS_DB', 0)),
                password=os.getenv('REDIS_PASSWORD', None),
                decode_responses=True,
                socket_timeout=5,
                retry_on_timeout=True
            )
            
            # Test the connection
            self._client.ping()
            logger.info("Successfully connected to Redis")
            
        except redis.ConnectionError as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error initializing Redis: {str(e)}")
            raise

    @property
    def client(self) -> redis.Redis:
        """Get Redis client instance"""
        if not self._client:
            raise RuntimeError("Redis client not initialized")
        return self._client

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            value = self.client.get(key)
            if value:
                return json.loads(value)
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Failed to decode cached value for key {key}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error retrieving from cache for key {key}: {str(e)}")
            return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL in seconds"""
        try:
            serialized_value = json.dumps(value)
            return self.client.set(key, serialized_value, ex=ttl)
        except (TypeError, json.JSONEncodeError) as e:
            logger.error(f"Failed to serialize value for key {key}: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Error setting cache for key {key}: {str(e)}")
            return False

    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            return bool(self.client.delete(key))
        except Exception as e:
            logger.error(f"Error deleting key {key} from cache: {str(e)}")
            return False

    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment value by amount"""
        try:
            return self.client.incrby(key, amount)
        except Exception as e:
            logger.error(f"Error incrementing key {key}: {str(e)}")
            return None

    def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        try:
            return bool(self.client.exists(key))
        except Exception as e:
            logger.error(f"Error checking existence of key {key}: {str(e)}")
            return False

    def ttl(self, key: str) -> int:
        """Get TTL for key in seconds"""
        try:
            return self.client.ttl(key)
        except Exception as e:
            logger.error(f"Error getting TTL for key {key}: {str(e)}")
            return -1

    def clear_cache(self, pattern: str = "*") -> bool:
        """Clear all keys matching pattern"""
        try:
            keys = self.client.keys(pattern)
            if keys:
                return bool(self.client.delete(*keys))
            return True
        except Exception as e:
            logger.error(f"Error clearing cache with pattern {pattern}: {str(e)}")
            return False

    def close(self):
        """Close Redis connection"""
        if self._client:
            self._client.close()
            logger.info("Redis connection closed")

# Cache key generators
def get_daily_price_cache_key(symbol: str, date: str) -> str:
    """Generate cache key for daily price data"""
    return f"daily_price:{symbol}:{date}"

def get_company_info_cache_key(symbol: str) -> str:
    """Generate cache key for company info"""
    return f"company_info:{symbol}"

# Example usage:
# cache = RedisCache()
# cache.set("test_key", {"value": 42}, ttl=3600)  # Cache for 1 hour
# value = cache.get("test_key")

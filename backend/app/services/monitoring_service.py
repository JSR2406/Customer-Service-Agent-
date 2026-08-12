import time
import logging
import functools
from typing import Callable, Any, Dict
from datetime import datetime
from contextlib import asynccontextmanager
import asyncio

logger = logging.getLogger(__name__)

class MonitoringService:
    """Service for monitoring and metrics collection."""
    
    def __init__(self):
        self.metrics: Dict[str, Any] = {
            "requests_total": 0,
            "requests_success": 0,
            "requests_error": 0,
            "chat_requests": 0,
            "inventory_requests": 0,
            "auth_requests": 0,
            "avg_response_time": 0.0,
            "errors_by_type": {},
        }
        self._lock = asyncio.Lock()
    
    async def record_request(self, endpoint: str, success: bool, response_time: float):
        """Record a request metric."""
        async with self._lock:
            self.metrics["requests_total"] += 1
            if success:
                self.metrics["requests_success"] += 1
            else:
                self.metrics["requests_error"] += 1
            
            # Update average response time
            total = self.metrics["requests_total"]
            current_avg = self.metrics["avg_response_time"]
            self.metrics["avg_response_time"] = (
                (current_avg * (total - 1) + response_time) / total
            )
            
            # Track by endpoint
            if endpoint == "/chat":
                self.metrics["chat_requests"] += 1
            elif endpoint == "/inventory":
                self.metrics["inventory_requests"] += 1
            elif endpoint.startswith("/auth"):
                self.metrics["auth_requests"] += 1
    
    async def record_error(self, error_type: str, endpoint: str):
        """Record an error metric."""
        async with self._lock:
            if error_type not in self.metrics["errors_by_type"]:
                self.metrics["errors_by_type"][error_type] = 0
            self.metrics["errors_by_type"][error_type] += 1
            logger.error(f"Error in {endpoint}: {error_type}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        return self.metrics.copy()
    
    def reset_metrics(self):
        """Reset all metrics."""
        self.metrics = {
            "requests_total": 0,
            "requests_success": 0,
            "requests_error": 0,
            "chat_requests": 0,
            "inventory_requests": 0,
            "auth_requests": 0,
            "avg_response_time": 0.0,
            "errors_by_type": {},
        }

# Global monitoring instance
monitoring = MonitoringService()

def monitor_endpoint(endpoint_name: str):
    """Decorator to monitor endpoint performance."""
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            success = False
            try:
                result = await func(*args, **kwargs)
                success = True
                return result
            except Exception as e:
                await monitoring.record_error(type(e).__name__, endpoint_name)
                raise
            finally:
                response_time = time.time() - start_time
                await monitoring.record_request(endpoint_name, success, response_time)
        return wrapper
    return decorator

@asynccontextmanager
async def track_operation(operation_name: str):
    """Context manager to track operation timing."""
    start_time = time.time()
    success = False
    try:
        yield
        success = True
    except Exception as e:
        await monitoring.record_error(type(e).__name__, operation_name)
        raise
    finally:
        response_time = time.time() - start_time
        await monitoring.record_request(operation_name, success, response_time)

def get_monitoring_service() -> MonitoringService:
    return monitoring
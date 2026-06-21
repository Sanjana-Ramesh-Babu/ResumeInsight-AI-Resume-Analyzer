"""
Multithreaded API and geolocation operations.
Provides non-blocking API calls and location lookups.
"""

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, Dict, Tuple
from geopy.geocoders import Nominatim
import geocoder
import socket
import threading

logger = logging.getLogger(__name__)


class AsyncGeolocation:
    """
    Thread-safe geolocation service with caching.
    """
    
    def __init__(self, num_threads: int = 2):
        """
        Initialize the geolocation service
        
        Args:
            num_threads: Number of worker threads
        """
        self.executor = ThreadPoolExecutor(max_workers=num_threads, thread_name_prefix='geo_')
        self.geolocator = Nominatim(user_agent="resume_analyzer")
        self.cache = {}
        self.cache_lock = threading.Lock()
    
    def get_ip_location(self) -> Optional[Dict[str, any]]:
        """
        Get current IP-based location
        
        Returns:
            Dictionary with location coordinates
        """
        try:
            g = geocoder.ip('me')
            location = {
                'latlong': g.latlng,
                'coordinates': g.coords,
                'provider': 'ip_geocoding'
            }
            logger.info("IP location retrieved successfully")
            return location
        except Exception as e:
            logger.error(f"Error getting IP location: {str(e)}")
            return None
    
    def get_address_from_coords(self, latlong: Tuple[float, float]) -> Optional[Dict[str, str]]:
        """
        Get address information from coordinates
        
        Args:
            latlong: Tuple of (latitude, longitude)
            
        Returns:
            Dictionary with address components
        """
        # Check cache first
        with self.cache_lock:
            if latlong in self.cache:
                logger.info(f"Location data found in cache")
                return self.cache[latlong]
        
        try:
            location = self.geolocator.reverse(latlong, language='en')
            address = location.raw['address']
            
            result = {
                'city': address.get('city', ''),
                'state': address.get('state', ''),
                'country': address.get('country', ''),
                'address': str(location)
            }
            
            # Cache the result
            with self.cache_lock:
                self.cache[latlong] = result
            
            logger.info(f"Address retrieved for coordinates {latlong}")
            return result
        
        except Exception as e:
            logger.error(f"Error getting address from coordinates: {str(e)}")
            return None
    
    def get_location_async(self):
        """
        Asynchronously get current IP-based location
        
        Returns:
            Future object
        """
        return self.executor.submit(self.get_ip_location)
    
    def get_address_async(self, latlong: Tuple[float, float]):
        """
        Asynchronously get address from coordinates
        
        Args:
            latlong: Tuple of (latitude, longitude)
            
        Returns:
            Future object
        """
        return self.executor.submit(self.get_address_from_coords, latlong)
    
    def get_full_location(self) -> Optional[Dict[str, any]]:
        """
        Get complete location information (IP location + address)
        
        Returns:
            Dictionary with all location information
        """
        try:
            ip_loc = self.get_ip_location()
            if not ip_loc or not ip_loc['latlong']:
                return ip_loc
            
            address = self.get_address_from_coords(ip_loc['latlong'])
            
            return {
                **ip_loc,
                **address
            }
        except Exception as e:
            logger.error(f"Error getting full location: {str(e)}")
            return None
    
    def clear_cache(self):
        """Clear the location cache"""
        with self.cache_lock:
            self.cache.clear()
        logger.info("Location cache cleared")
    
    def shutdown(self):
        """Shutdown the executor"""
        self.executor.shutdown(wait=True)


class SystemInfo:
    """
    Retrieve system and network information efficiently.
    """
    
    @staticmethod
    def get_hostname() -> Optional[str]:
        """Get the system hostname"""
        try:
            return socket.gethostname()
        except Exception as e:
            logger.error(f"Error getting hostname: {str(e)}")
            return None
    
    @staticmethod
    def get_ip_address(hostname: Optional[str] = None) -> Optional[str]:
        """
        Get the IP address
        
        Args:
            hostname: Optional hostname (uses socket.gethostname() if not provided)
            
        Returns:
            IP address string
        """
        try:
            if not hostname:
                hostname = socket.gethostname()
            return socket.gethostbyname(hostname)
        except Exception as e:
            logger.error(f"Error getting IP address: {str(e)}")
            return None
    
    @staticmethod
    def get_system_info() -> Dict[str, str]:
        """
        Get complete system information
        
        Returns:
            Dictionary with system details
        """
        import platform
        import os
        
        try:
            return {
                'hostname': socket.gethostname(),
                'ip_address': socket.gethostbyname(socket.gethostname()),
                'os': platform.system(),
                'os_version': platform.release(),
                'user': os.getlogin()
            }
        except Exception as e:
            logger.error(f"Error getting system info: {str(e)}")
            return {}


class AsyncSystemInfo:
    """
    Asynchronous system information retrieval.
    """
    
    def __init__(self, num_threads: int = 2):
        """
        Initialize async system info service
        
        Args:
            num_threads: Number of worker threads
        """
        self.executor = ThreadPoolExecutor(max_workers=num_threads, thread_name_prefix='sysinfo_')
    
    def get_system_info_async(self):
        """
        Get system information asynchronously
        
        Returns:
            Future object
        """
        return self.executor.submit(SystemInfo.get_system_info)
    
    def get_ip_address_async(self, hostname: Optional[str] = None):
        """
        Get IP address asynchronously
        
        Args:
            hostname: Optional hostname
            
        Returns:
            Future object
        """
        return self.executor.submit(SystemInfo.get_ip_address, hostname)
    
    def shutdown(self):
        """Shutdown the executor"""
        self.executor.shutdown(wait=True)


# Global instances
_geolocation = None
_async_sysinfo = None


def get_geolocation() -> AsyncGeolocation:
    """Get or create the global geolocation service"""
    global _geolocation
    if _geolocation is None:
        _geolocation = AsyncGeolocation()
    return _geolocation


def get_async_sysinfo() -> AsyncSystemInfo:
    """Get or create the global async system info service"""
    global _async_sysinfo
    if _async_sysinfo is None:
        _async_sysinfo = AsyncSystemInfo()
    return _async_sysinfo


def cleanup_services():
    """Cleanup all services"""
    global _geolocation, _async_sysinfo
    
    if _geolocation:
        _geolocation.shutdown()
    if _async_sysinfo:
        _async_sysinfo.shutdown()
    
    logger.info("All async services cleaned up")

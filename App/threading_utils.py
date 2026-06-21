"""
Multithreading utilities for resume analysis operations.
Provides thread pool management for I/O-bound tasks like PDF reading, database operations, and API calls.
"""

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, List, Any, Dict, Optional
import logging
from queue import Queue
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ThreadPoolManager:
    """
    Centralized thread pool manager for the application.
    Manages multiple thread pools for different operations.
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize thread pools for different operations"""
        if self._initialized:
            return
        
        # Thread pools for different types of operations
        self.pdf_pool = ThreadPoolExecutor(max_workers=3, thread_name_prefix='pdf_')
        self.db_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix='db_')
        self.api_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix='api_')
        self.general_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix='general_')
        
        self._initialized = True
        logger.info("ThreadPoolManager initialized with thread pools")
    
    def submit_pdf_task(self, func: Callable, *args, **kwargs):
        """Submit a PDF-related task to the dedicated pool"""
        return self.pdf_pool.submit(func, *args, **kwargs)
    
    def submit_db_task(self, func: Callable, *args, **kwargs):
        """Submit a database-related task to the dedicated pool"""
        return self.db_pool.submit(func, *args, **kwargs)
    
    def submit_api_task(self, func: Callable, *args, **kwargs):
        """Submit an API-related task to the dedicated pool"""
        return self.api_pool.submit(func, *args, **kwargs)
    
    def submit_general_task(self, func: Callable, *args, **kwargs):
        """Submit a general task to the general pool"""
        return self.general_pool.submit(func, *args, **kwargs)
    
    def shutdown(self, wait: bool = True):
        """Shutdown all thread pools"""
        logger.info("Shutting down thread pools...")
        self.pdf_pool.shutdown(wait=wait)
        self.db_pool.shutdown(wait=wait)
        self.api_pool.shutdown(wait=wait)
        self.general_pool.shutdown(wait=wait)


class BatchProcessor:
    """
    Process multiple items in parallel using a thread pool.
    Useful for batch operations like processing multiple resumes.
    """
    
    def __init__(self, max_workers: int = 4):
        """
        Initialize batch processor
        
        Args:
            max_workers: Maximum number of worker threads
        """
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.results = []
        self.errors = []
    
    def process_batch(self, func: Callable, items: List[Any], show_progress: bool = False) -> List[Any]:
        """
        Process a batch of items in parallel
        
        Args:
            func: Function to apply to each item
            items: List of items to process
            show_progress: Whether to show progress (for use with streamlit)
            
        Returns:
            List of results in the same order as input items
        """
        futures = {self.executor.submit(func, item): idx for idx, item in enumerate(items)}
        results = [None] * len(items)
        
        for future in as_completed(futures):
            idx = futures[future]
            try:
                results[idx] = future.result()
                if show_progress:
                    logger.info(f"Processed item {idx + 1}/{len(items)}")
            except Exception as e:
                logger.error(f"Error processing item {idx}: {str(e)}")
                self.errors.append((idx, str(e)))
                results[idx] = None
        
        return results
    
    def shutdown(self):
        """Shutdown the executor"""
        self.executor.shutdown(wait=True)


class ThreadSafeCounter:
    """Thread-safe counter for tracking operations"""
    
    def __init__(self, initial: int = 0):
        self.value = initial
        self.lock = threading.Lock()
    
    def increment(self) -> int:
        with self.lock:
            self.value += 1
            return self.value
    
    def decrement(self) -> int:
        with self.lock:
            self.value -= 1
            return self.value
    
    def get(self) -> int:
        with self.lock:
            return self.value
    
    def reset(self):
        with self.lock:
            self.value = 0


class ParallelExecutor:
    """
    Execute multiple functions in parallel and collect results.
    Useful for parallel I/O operations.
    """
    
    def __init__(self, max_workers: int = 4):
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
    
    def run_parallel(self, tasks: Dict[str, tuple]) -> Dict[str, Any]:
        """
        Run multiple tasks in parallel
        
        Args:
            tasks: Dictionary with task names as keys and (function, args, kwargs) tuples as values
                   Example: {'task1': (func1, (arg1, arg2), {'kwarg1': val1})}
        
        Returns:
            Dictionary with task names and their results
        """
        futures = {}
        results = {}
        
        # Submit all tasks
        for task_name, (func, args, kwargs) in tasks.items():
            future = self.executor.submit(func, *args, **kwargs)
            futures[task_name] = future
        
        # Collect results
        for task_name, future in futures.items():
            try:
                results[task_name] = future.result()
            except Exception as e:
                logger.error(f"Error in task {task_name}: {str(e)}")
                results[task_name] = None
        
        return results
    
    def shutdown(self):
        """Shutdown the executor"""
        self.executor.shutdown(wait=True)


# Global instance for easy access
_pool_manager = None

def get_pool_manager() -> ThreadPoolManager:
    """Get or create the global thread pool manager"""
    global _pool_manager
    if _pool_manager is None:
        _pool_manager = ThreadPoolManager()
    return _pool_manager


def async_task(func: Callable, *args, **kwargs):
    """
    Submit a task to be executed asynchronously
    
    Args:
        func: Function to execute
        *args: Positional arguments
        **kwargs: Keyword arguments
        
    Returns:
        Future object
    """
    manager = get_pool_manager()
    return manager.submit_general_task(func, *args, **kwargs)


def run_in_thread(func: Callable) -> Callable:
    """
    Decorator to run a function in a separate thread
    
    Args:
        func: Function to decorate
        
    Returns:
        Decorated function that runs in a thread
    """
    def wrapper(*args, **kwargs):
        thread = threading.Thread(target=func, args=args, kwargs=kwargs, daemon=False)
        thread.start()
        return thread
    return wrapper

"""
Multithreaded database operations for resume analysis.
Provides thread-safe database operations with connection pooling.
"""

import threading
import logging
from typing import Optional, List, Tuple, Any, Callable
from queue import Queue
import pymysql
from threading_utils import get_pool_manager, ThreadSafeCounter

logger = logging.getLogger(__name__)


class DatabaseConnectionPool:
    """
    Thread-safe database connection pool for managing MySQL connections.
    Reuses connections across threads to improve performance.
    """
    
    def __init__(self, host: str, user: str, password: str, database: str, pool_size: int = 5):
        """
        Initialize the connection pool
        
        Args:
            host: Database host
            user: Database user
            password: Database password
            database: Database name
            pool_size: Number of connections to maintain
        """
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.pool_size = pool_size
        self.pool = Queue(maxsize=pool_size)
        self.lock = threading.Lock()
        self.active_connections = ThreadSafeCounter(0)
        
        # Initialize pool with connections
        self._initialize_pool()
        logger.info(f"Database connection pool initialized with {pool_size} connections")
    
    def _initialize_pool(self):
        """Initialize the connection pool with database connections"""
        for _ in range(self.pool_size):
            try:
                conn = pymysql.connect(
                    host=self.host,
                    user=self.user,
                    password=self.password,
                    db=self.database
                )
                self.pool.put(conn)
            except Exception as e:
                logger.error(f"Error initializing database connection: {str(e)}")
    
    def get_connection(self) -> Optional[pymysql.Connection]:
        """
        Get a connection from the pool (blocking)
        
        Returns:
            Database connection
        """
        try:
            conn = self.pool.get(timeout=5)
            self.active_connections.increment()
            
            # Test connection and reconnect if needed
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.close()
            except:
                conn = pymysql.connect(
                    host=self.host,
                    user=self.user,
                    password=self.password,
                    db=self.database
                )
            
            return conn
        except Exception as e:
            logger.error(f"Error getting database connection: {str(e)}")
            return None
    
    def return_connection(self, conn: pymysql.Connection):
        """
        Return a connection to the pool
        
        Args:
            conn: Database connection to return
        """
        try:
            self.pool.put(conn, block=False)
            self.active_connections.decrement()
        except Exception as e:
            logger.error(f"Error returning connection to pool: {str(e)}")
            try:
                conn.close()
            except:
                pass
    
    def close_all(self):
        """Close all connections in the pool"""
        while not self.pool.empty():
            try:
                conn = self.pool.get(block=False)
                conn.close()
            except:
                pass
        logger.info("All database connections closed")


class MultiThreadedDatabase:
    """
    Thread-safe database wrapper for executing queries and transactions.
    """
    
    def __init__(self, conn_pool: DatabaseConnectionPool):
        """
        Initialize the database wrapper
        
        Args:
            conn_pool: DatabaseConnectionPool instance
        """
        self.pool = conn_pool
    
    def execute_query(self, query: str, params: Tuple = ()) -> Optional[List[Tuple]]:
        """
        Execute a SELECT query and return results
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            List of result tuples
        """
        conn = self.pool.get_connection()
        if not conn:
            return None
        
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)
            results = cursor.fetchall()
            cursor.close()
            logger.info(f"Query executed successfully, {len(results)} rows returned")
            return results
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            return None
        finally:
            self.pool.return_connection(conn)
    
    def execute_update(self, query: str, params: Tuple = ()) -> bool:
        """
        Execute an INSERT, UPDATE, or DELETE query
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            True if successful, False otherwise
        """
        conn = self.pool.get_connection()
        if not conn:
            return False
        
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            cursor.close()
            logger.info(f"Update query executed successfully, {cursor.rowcount} rows affected")
            return True
        except Exception as e:
            logger.error(f"Error executing update query: {str(e)}")
            conn.rollback()
            return False
        finally:
            self.pool.return_connection(conn)
    
    def execute_many(self, query: str, params_list: List[Tuple]) -> bool:
        """
        Execute multiple INSERT, UPDATE, or DELETE queries (batch operation)
        
        Args:
            query: SQL query string
            params_list: List of parameter tuples
            
        Returns:
            True if successful, False otherwise
        """
        conn = self.pool.get_connection()
        if not conn:
            return False
        
        try:
            cursor = conn.cursor()
            cursor.executemany(query, params_list)
            conn.commit()
            cursor.close()
            logger.info(f"Batch query executed successfully, {len(params_list)} records processed")
            return True
        except Exception as e:
            logger.error(f"Error executing batch query: {str(e)}")
            conn.rollback()
            return False
        finally:
            self.pool.return_connection(conn)
    
    def execute_transaction(self, operations: List[Tuple[str, Tuple]]) -> bool:
        """
        Execute multiple operations as a single transaction
        
        Args:
            operations: List of (query, params) tuples
            
        Returns:
            True if all operations succeed, False otherwise
        """
        conn = self.pool.get_connection()
        if not conn:
            return False
        
        try:
            cursor = conn.cursor()
            for query, params in operations:
                cursor.execute(query, params)
            conn.commit()
            cursor.close()
            logger.info(f"Transaction executed successfully with {len(operations)} operations")
            return True
        except Exception as e:
            logger.error(f"Error executing transaction: {str(e)}")
            conn.rollback()
            return False
        finally:
            self.pool.return_connection(conn)
    
    async_execute = None  # Placeholder for async support


class ParallelDatabaseOperations:
    """
    Execute multiple database operations in parallel using thread pool.
    """
    
    def __init__(self, db: MultiThreadedDatabase, max_workers: int = 3):
        """
        Initialize parallel operations handler
        
        Args:
            db: MultiThreadedDatabase instance
            max_workers: Maximum number of worker threads
        """
        self.db = db
        self.max_workers = max_workers
    
    def parallel_insert(self, inserts: List[Tuple[str, Tuple]]) -> int:
        """
        Insert multiple records in parallel
        
        Args:
            inserts: List of (query, params) tuples
            
        Returns:
            Number of successful inserts
        """
        manager = get_pool_manager()
        futures = [manager.submit_db_task(self.db.execute_update, query, params) 
                   for query, params in inserts]
        
        success_count = sum(1 for future in futures if future.result())
        logger.info(f"Parallel insert completed: {success_count}/{len(inserts)} successful")
        return success_count
    
    def parallel_queries(self, queries: List[Tuple[str, Tuple]]) -> List[Optional[List]]:
        """
        Execute multiple queries in parallel
        
        Args:
            queries: List of (query, params) tuples
            
        Returns:
            List of query results
        """
        manager = get_pool_manager()
        futures = [manager.submit_db_task(self.db.execute_query, query, params) 
                   for query, params in queries]
        
        results = [future.result() for future in futures]
        logger.info(f"Parallel queries completed: {len([r for r in results if r])} successful")
        return results


# Global instances
_connection_pool = None
_database = None


def init_database(host: str, user: str, password: str, database: str, pool_size: int = 5):
    """
    Initialize the global database connection pool and wrapper
    
    Args:
        host: Database host
        user: Database user
        password: Database password
        database: Database name
        pool_size: Number of connections in pool
    """
    global _connection_pool, _database
    
    _connection_pool = DatabaseConnectionPool(host, user, password, database, pool_size)
    _database = MultiThreadedDatabase(_connection_pool)
    
    logger.info("Database initialized with connection pooling")


def get_database() -> Optional[MultiThreadedDatabase]:
    """Get the global database instance"""
    global _database
    return _database


def get_connection_pool() -> Optional[DatabaseConnectionPool]:
    """Get the global connection pool"""
    global _connection_pool
    return _connection_pool


def close_database():
    """Close all database connections"""
    global _connection_pool
    if _connection_pool:
        _connection_pool.close_all()

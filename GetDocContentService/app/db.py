

import pyodbc
from contextlib import contextmanager

from app.config import get_settings
from app.logging_config import get_logger
from app.exceptions import DatabaseError

logger = get_logger()


def build_connection_string():
    """Bouwt SQL Server connection string"""
    settings = get_settings()
    
    connection_string = (
        f"DRIVER={{{settings.db_driver}}};"
        f"SERVER={settings.db_server};"
        f"DATABASE={settings.db_name};"
        f"UID={settings.db_user};"
        f"PWD={settings.db_password};"
        f"Connection Timeout=5;"          # voorkomt 30-40s “hang”
        f"Encrypt=yes;"                   # afhankelijk van server policy
        f"TrustServerCertificate=yes;"
    )
    return connection_string

SQL_ATTR_CONNECTION_TIMEOUT = 113

def get_connection():
    """Maakt nieuwe database connectie"""
    try:
        conn_str = build_connection_string()
        conn = pyodbc.connect(conn_str,timeout=5,attrs_before={SQL_ATTR_CONNECTION_TIMEOUT: 5}, autocommit=False,)
        conn.autocommit = False #om transacties zelf te beheren
        logger.debug("Database connectie succesvol")
        return conn
    except pyodbc.Error as e:
        logger.error(f"Database connectie failed: {e}")
        raise DatabaseError(f"Database connection failed: {e}") from e


@contextmanager
def get_connection_context():
    """Context manager voor database connectie"""
    conn = get_connection()
    try:
        yield conn #open conn bij with en sluit na with
    finally:
        conn.close()
        logger.debug("Database connectie gesloten")


def execute_query(conn, query, params=None):
    #voert SELECT query uit
    cursor = conn.cursor()
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        results = cursor.fetchall()
        logger.debug(f"Query returned {len(results)} rows")
        return results
        
    except pyodbc.Error as e:
        logger.error(f"Query failed: {e}")
        logger.error(f"Query was: {query}")
        raise DatabaseError(str(e)) from e
    finally:
        cursor.close()


def execute_non_query(conn, query, params=None):
    #voert INSERT/UPDATE/DELETE uit 
    cursor = conn.cursor()
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        rows_affected = cursor.rowcount
        logger.debug(f"Query affected {rows_affected} rows")
        return rows_affected
        
    except pyodbc.Error as e:
        logger.error(f"Query failed: {e}")
        logger.error(f"Query was: {query}")
        raise DatabaseError(str(e)) from e
        raise
    finally:
        cursor.close()

def execute_scalar(conn, query, params= None): #voor 1 row/column return
    cursor = conn.cursor()
    
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        row = cursor.fetchone()
        result = row[0] if row else None
        return result
        
    except pyodbc.Error as e:
        logger.error(f"Query failed: {e}")
        logger.error(f"Query was: {query}")
        raise DatabaseError(str(e)) from e
    finally:
        cursor.close()

@contextmanager
def transaction(conn): #voor commits en rollbacks
    try:
        yield conn
        conn.commit()
        logger.debug("Transaction committed")
    except Exception as e:
        conn.rollback()
        logger.error(f"Transaction rolled back: {e}")
        raise

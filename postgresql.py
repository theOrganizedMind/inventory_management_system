import os
import logging
from dotenv import load_dotenv
import psycopg2

load_dotenv()

LOGGER = logging.getLogger(__name__)
SAFE_DB_ERROR_MESSAGE = (
    "The database request could not be completed. Verify your local PostgreSQL setup and try again."
)

HOST = os.getenv("POSTGRESQL_HOST")
PORT = os.getenv("POSTGRESQL_PORT")
DATABASE = os.getenv("DATABASE")
USER = os.getenv("POSTGRESQL_USER")
PASSWORD = os.getenv("POSTGRESQL_PASSWORD")


class DatabaseOperationError(RuntimeError):
    """Raised when a database operation fails with a user-safe message."""


def get_db_connection():
    """Create and return a PostgreSQL connection using environment settings."""
    try:
        return psycopg2.connect(
            host=HOST,
            port=PORT,
            database=DATABASE,
            user=USER,
            password=PASSWORD,
            connect_timeout=5,
        )
    except (psycopg2.Error, ValueError, OverflowError):
        LOGGER.warning("Failed to connect to PostgreSQL.")
        raise DatabaseOperationError(SAFE_DB_ERROR_MESSAGE) from None


def fetch_all(query, params=None, include_columns=False):
    """Execute a query and return rows, optionally including column names."""
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                rows = cur.fetchall()
                if include_columns:
                    columns = [desc[0] for desc in cur.description]
                    return rows, columns
                return rows
    except DatabaseOperationError:
        raise
    except psycopg2.Error:
        LOGGER.warning("PostgreSQL query execution failed.")
        raise DatabaseOperationError(SAFE_DB_ERROR_MESSAGE) from None


def execute_non_query(query, params=None):
    """Execute one parameterized mutation and return the affected row count."""
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                affected = cur.rowcount
            conn.commit()
            return affected
    except DatabaseOperationError:
        raise
    except psycopg2.Error:
        LOGGER.warning("PostgreSQL non-query execution failed.")
        raise DatabaseOperationError(SAFE_DB_ERROR_MESSAGE) from None


def record_stock_change(name, quantity, category=None):
    """Record a sale or receipt and its stock change in one transaction."""
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT item_id, quantity, price FROM inventory
                       WHERE LOWER(product_name) = LOWER(%s)
                       ORDER BY item_id LIMIT 1 FOR UPDATE""",
                    (name,),
                )
                row = cur.fetchone()
                if row is None:
                    raise ValueError("Item not found in inventory.")
                item_id, stock, price = row
                updated = stock - quantity if category is not None else stock + quantity
                if quantity <= 0 or not 0 <= updated <= 2147483647:
                    raise ValueError("Check available stock and quantity.")
                cur.execute(
                    "UPDATE inventory SET quantity = %s WHERE item_id = %s",
                    (updated, item_id),
                )
                if category is not None:
                    cur.execute(
                        "INSERT INTO sales (product_name, quantity, category) VALUES (%s, %s, %s)",
                        (name, quantity, category),
                    )
                else:
                    cur.execute(
                        "INSERT INTO orders (product_name, quantity, price) VALUES (%s, %s, %s)",
                        (name, quantity, price),
                    )
    except psycopg2.Error:
        LOGGER.warning("PostgreSQL stock transaction failed.")
        raise DatabaseOperationError(SAFE_DB_ERROR_MESSAGE) from None


def execute_script(script):
    """Execute raw SQL script content such as CREATE TABLE statements."""
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(script)
            conn.commit()
    except DatabaseOperationError:
        raise
    except psycopg2.Error:
        LOGGER.warning("PostgreSQL script execution failed.")
        raise DatabaseOperationError(SAFE_DB_ERROR_MESSAGE) from None


def is_database_available():
    """Return True when a connection can be established, otherwise False."""
    try:
        with get_db_connection() as _conn:
            return True
    except DatabaseOperationError:
        return False

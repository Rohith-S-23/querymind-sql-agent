import os
import re
import mysql.connector
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def _get_secret(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val.strip()
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default


class DatabaseManager:
    def __init__(self):
        self.config = {
            "host": _get_secret("DB_HOST", "localhost"),
            "port": int(_get_secret("DB_PORT", "3306")),
            "user": _get_secret("DB_USER", "root"),
            "password": _get_secret("DB_PASSWORD", ""),
            "database": _get_secret("DB_NAME", "retail_analytics"),
            "ssl_disabled": False,
            "connection_timeout": 10,
        }
        # Verify initial connection on startup & ensure tables exist on fresh cloud DBs
        conn = mysql.connector.connect(**self.config)
        try:
            self._ensure_demo_schema(conn)
            self._ensure_auth_tables_with_conn(conn)
        finally:
            conn.close()

    def _ensure_demo_schema(self, conn):
        """Creates and seeds retail_analytics tables if business tables do not exist yet."""
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES;")
        existing_tables = {row[0].lower() for row in cursor.fetchall()}
        if {"stores", "products", "sales"}.issubset(existing_tables):
            cursor.close()
            return

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stores (
                store_id INT PRIMARY KEY AUTO_INCREMENT,
                store_name VARCHAR(100),
                city VARCHAR(100),
                region VARCHAR(50)
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id INT PRIMARY KEY AUTO_INCREMENT,
                product_name VARCHAR(100),
                category VARCHAR(50),
                unit_price DECIMAL(10, 2),
                cost_price DECIMAL(10, 2)
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                sale_id INT PRIMARY KEY AUTO_INCREMENT,
                store_id INT,
                product_id INT,
                quantity INT,
                total_revenue DECIMAL(12, 2),
                profit DECIMAL(12, 2),
                is_returned TINYINT(1) DEFAULT 0,
                sale_date DATE,
                FOREIGN KEY (store_id) REFERENCES stores(store_id),
                FOREIGN KEY (product_id) REFERENCES products(product_id)
            );
        """)

        cursor.execute("SELECT COUNT(*) FROM stores;")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO stores (store_name, city, region) VALUES (%s, %s, %s);",
                [
                    ("Chennai Central Hub", "Chennai", "South"),
                    ("Coimbatore Tech Mart", "Coimbatore", "South"),
                    ("Bengaluru Flagship", "Bengaluru", "South"),
                    ("Mumbai Metro Store", "Mumbai", "West"),
                ],
            )
            cursor.executemany(
                "INSERT INTO products (product_name, category, unit_price, cost_price) VALUES (%s, %s, %s, %s);",
                [
                    ("ProBook Laptop 15", "Electronics", 65000.00, 52000.00),
                    ("NoiseCancel Headphones", "Accessories", 8500.00, 5200.00),
                    ("SmartWatch Ultra", "Wearables", 14000.00, 9500.00),
                    ("4K IPS Monitor", "Electronics", 24000.00, 18500.00),
                ],
            )
            cursor.executemany(
                "INSERT INTO sales (store_id, product_id, quantity, total_revenue, profit, is_returned, sale_date) VALUES (%s, %s, %s, %s, %s, %s, %s);",
                [
                    (1, 1, 5, 325000.00, 65000.00, 0, "2026-11-02"),
                    (2, 2, 18, 153000.00, 59400.00, 1, "2026-11-05"),
                    (3, 3, 12, 168000.00, 54000.00, 0, "2026-11-10"),
                    (4, 4, 8, 192000.00, 44000.00, 1, "2026-11-14"),
                    (2, 1, 4, 260000.00, 52000.00, 0, "2026-11-20"),
                    (1, 3, 15, 210000.00, 67500.00, 0, "2026-12-01"),
                ],
            )
        conn.commit()
        cursor.close()

    def _ensure_auth_tables_with_conn(self, conn):
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_users (
                email VARCHAR(255) PRIMARY KEY,
                name VARCHAR(150) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_sessions (
                token VARCHAR(128) PRIMARY KEY,
                email VARCHAR(255) NOT NULL,
                name VARCHAR(150) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        cursor.close()

    def ensure_auth_tables(self):
        """Creates persistent user and session tables in Cloud MySQL."""
        conn = mysql.connector.connect(**self.config)
        try:
            self._ensure_auth_tables_with_conn(conn)
        finally:
            conn.close()

    def register_user(self, name: str, email: str, password_hash: str) -> tuple[bool, str]:
        self.ensure_auth_tables()
        conn = mysql.connector.connect(**self.config)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT email FROM app_users WHERE email = %s;", (email,))
            if cursor.fetchone():
                cursor.close()
                return False, "An account with this email already exists. Please Sign In."
            cursor.execute(
                "INSERT INTO app_users (email, name, password_hash) VALUES (%s, %s, %s);",
                (email, name, password_hash),
            )
            conn.commit()
            cursor.close()
            return True, "Account created"
        finally:
            conn.close()

    def authenticate_user(self, email: str, password_hash: str):
        self.ensure_auth_tables()
        conn = mysql.connector.connect(**self.config)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name, email FROM app_users WHERE email = %s AND password_hash = %s;",
                (email, password_hash),
            )
            row = cursor.fetchone()
            cursor.close()
            if row:
                return {"name": row[0], "email": row[1]}
            return None
        finally:
            conn.close()

    def save_session_token(self, token: str, user_obj: dict):
        self.ensure_auth_tables()
        conn = mysql.connector.connect(**self.config)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "REPLACE INTO app_sessions (token, email, name) VALUES (%s, %s, %s);",
                (token, user_obj["email"], user_obj["name"]),
            )
            conn.commit()
            cursor.close()
        finally:
            conn.close()

    def get_session_user(self, token: str):
        if not token:
            return None
        self.ensure_auth_tables()
        conn = mysql.connector.connect(**self.config)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT name, email FROM app_sessions WHERE token = %s;", (token,))
            row = cursor.fetchone()
            cursor.close()
            if row:
                return {"name": row[0], "email": row[1]}
            return None
        finally:
            conn.close()

    def delete_session_token(self, token: str):
        if not token:
            return
        self.ensure_auth_tables()
        conn = mysql.connector.connect(**self.config)
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM app_sessions WHERE token = %s;", (token,))
            conn.commit()
            cursor.close()
        finally:
            conn.close()

    def get_schema_summary(self):
        """Fetches compact business schema (excluding internal auth tables) and cleanly closes connection."""
        conn = mysql.connector.connect(**self.config)
        try:
            cursor = conn.cursor()
            cursor.execute("SHOW TABLES;")
            tables = [
                row[0]
                for row in cursor.fetchall()
                if row[0].lower() not in {"app_users", "app_sessions"}
            ]

            lines = []
            for table in tables:
                cursor.execute(f"DESCRIBE {table};")
                cols = [f"{r[0]}({r[1]})" for r in cursor.fetchall()]
                lines.append(f"{table}: {', '.join(cols)}")
            cursor.close()
            return "\n".join(lines)
        finally:
            conn.close()

    def execute_query(self, sql: str, allow_write: bool = False):
        clean_sql = re.sub(r"--.*?$|/\*.*?\*/", "", sql, flags=re.MULTILINE | re.DOTALL).strip().rstrip(";")

        # Block multi-statement SQL injection
        if ";" in clean_sql:
            return None, "Security Guardrail Blocked: Multiple SQL statements are not permitted."

        # Catastrophic DDL/System commands are ALWAYS blocked even in Admin Write Mode
        catastrophic = r"\b(DROP|TRUNCATE|ALTER|CREATE|GRANT|REVOKE|EXEC|SHUTDOWN)\b"
        if re.search(catastrophic, clean_sql, re.IGNORECASE):
            return None, "Security Guardrail Blocked: Destructive DDL/system SQL keyword detected."

        # Protect internal auth tables from AI-generated SQL access
        if re.search(r"\b(app_users|app_sessions)\b", clean_sql, re.IGNORECASE):
            return None, "Security Guardrail Blocked: Access to internal authentication tables is restricted."

        is_read_query = bool(re.match(r"^\s*(SELECT|WITH)\b", clean_sql, re.IGNORECASE))

        if not allow_write:
            if not is_read_query:
                return None, "Security Guardrail Blocked: Only read-only SELECT queries are permitted. Unlock Company Write Access in the sidebar to modify records."
            write_ops = r"\b(INSERT|UPDATE|DELETE|REPLACE|MERGE)\b"
            if re.search(write_ops, clean_sql, re.IGNORECASE):
                return None, "Security Guardrail Blocked: Write operation detected while Read-Only Mode is active."
        else:
            if not re.match(r"^\s*(SELECT|WITH|INSERT|UPDATE|DELETE)\b", clean_sql, re.IGNORECASE):
                return None, "Security Guardrail Blocked: Only SELECT, INSERT, UPDATE, or DELETE queries are permitted."

        conn = None
        try:
            conn = mysql.connector.connect(**self.config)
            cursor = conn.cursor()
            cursor.execute(clean_sql)

            if is_read_query:
                rows = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                cursor.close()
                return pd.DataFrame(rows, columns=columns), None
            else:
                conn.commit()
                affected = cursor.rowcount
                cursor.close()
                return pd.DataFrame([{"Operation": "Write Executed", "Affected Rows": affected}]), None
        except Exception as e:
            if conn and conn.is_connected():
                conn.rollback()
            return None, str(e)
        finally:
            if conn and conn.is_connected():
                conn.close()
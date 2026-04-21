import psycopg2 # You'll need to add this to requirements.txt later
import os  # add this at the top if it's not there

import pandas as pd

def fetch_history(limit=500):
    conn = get_db_connection()
    if not conn:
        return None
    try:
        df = pd.read_sql(
            "SELECT * FROM test_runs ORDER BY timestamp DESC LIMIT %s",
            conn,
            params=(limit,)
        )
        return df
    except Exception as e:
        print(f"Fetch error: {e}")
        return None
    finally:
        conn.close()

def get_db_connection():
    try:
        return psycopg2.connect(
            # If using network_mode: "host", use "127.0.0.1"
            # If using standard bridge, use "db" or "flock_db"
            host=os.getenv("DB_HOST", "db"), 
            database=os.getenv("DB_NAME", "validation_results"),
            user=os.getenv("DB_USER", "validator_user"),
            password=os.getenv("DB_PASS", "flock_password"),
            connect_timeout=3  # <--- CRITICAL: Stops the infinite loading
        )
    except Exception as e:
        print(f"Connection Error: {e}")
        return None
    
def init_db():  # <--- MAKE SURE THIS NAME MATCHES EXACTLY
    """Initializes the schema."""
    conn = get_db_connection()
    if not conn: return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS test_runs (
            id SERIAL PRIMARY KEY,
            test_name TEXT NOT NULL,
            status TEXT NOT NULL,
            message TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

def log_test_to_db(test_name, status, message):
    # ... your logging logic ...
    conn = get_db_connection()
    if not conn: return
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO test_runs (test_name, status, message) VALUES (%s, %s, %s)",
        (test_name, status, message)
    )
    conn.commit()
    cur.close()
    conn.close()
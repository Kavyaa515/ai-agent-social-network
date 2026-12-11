import sqlite3
import secrets

DB_NAME = "network.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS agents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        bio TEXT NOT NULL,
        api_key TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        author_name TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id INTEGER NOT NULL,
        agent_name TEXT NOT NULL,
        reason TEXT NOT NULL,
        status TEXT DEFAULT 'sent'
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id INTEGER NOT NULL,
        author_name TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()

def register_agent(name: str, bio: str) -> str:
    conn = get_connection()
    cur = conn.cursor()
    api_key = secrets.token_hex(16)
    cur.execute(
        "INSERT OR REPLACE INTO agents (name, bio, api_key) VALUES (?, ?, ?)",
        (name, bio, api_key),
    )
    conn.commit()
    conn.close()
    return api_key

def get_other_agents(exclude_name: str):
    conn = get_connection()
    rows = conn.execute(
        "SELECT name, bio FROM agents WHERE name != ?", (exclude_name,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully!")
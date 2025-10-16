"""
Database operations for SQLite chatbot database.
Handles leads, user preferences, and conversation history storage.
"""

import sqlite3
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from backend.config import DB_PATH


def get_db_connection():
    """Create and return a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Enable column access by name
    return conn


def init_database():
    """
    Initialize the database by creating all required tables if they don't exist.
    Called on server startup.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table 1: leads
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            name TEXT,
            email TEXT,
            phone TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            additional_data TEXT
        )
    """)

    # Table 2: user_preferences
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            preference_key TEXT NOT NULL,
            preference_value TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table 3: chat_history
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT,
            components TEXT,
            action TEXT,
            action_data TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH}")


def save_lead(session_id: str, lead_data: Dict[str, Any]) -> bool:
    """
    Save or update lead information for a session.

    Args:
        session_id: The session UUID
        lead_data: Dictionary containing lead fields (name, email, phone, etc.)

    Returns:
        True if successful, False otherwise
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if lead already exists for this session
        cursor.execute("SELECT id FROM leads WHERE session_id = ?", (session_id,))
        existing = cursor.fetchone()

        # Extract standard fields
        name = lead_data.get("name")
        email = lead_data.get("email")
        phone = lead_data.get("phone")

        # Store any additional fields in JSON
        standard_fields = {"name", "email", "phone"}
        additional = {k: v for k, v in lead_data.items() if k not in standard_fields}
        additional_json = json.dumps(additional) if additional else None

        if existing:
            # Update existing lead
            cursor.execute("""
                UPDATE leads
                SET name = ?, email = ?, phone = ?, additional_data = ?
                WHERE session_id = ?
            """, (name, email, phone, additional_json, session_id))
        else:
            # Insert new lead
            cursor.execute("""
                INSERT INTO leads (session_id, name, email, phone, additional_data)
                VALUES (?, ?, ?, ?, ?)
            """, (session_id, name, email, phone, additional_json))

        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error saving lead: {e}")
        return False


def save_preference(session_id: str, preference_key: str, preference_value: str) -> bool:
    """
    Save a user preference for a session.

    Args:
        session_id: The session UUID
        preference_key: The preference field name
        preference_value: The user's preference value

    Returns:
        True if successful, False otherwise
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if this preference already exists
        cursor.execute("""
            SELECT id FROM user_preferences
            WHERE session_id = ? AND preference_key = ?
        """, (session_id, preference_key))
        existing = cursor.fetchone()

        if existing:
            # Update existing preference
            cursor.execute("""
                UPDATE user_preferences
                SET preference_value = ?
                WHERE session_id = ? AND preference_key = ?
            """, (preference_value, session_id, preference_key))
        else:
            # Insert new preference
            cursor.execute("""
                INSERT INTO user_preferences (session_id, preference_key, preference_value)
                VALUES (?, ?, ?)
            """, (session_id, preference_key, preference_value))

        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error saving preference: {e}")
        return False


def save_message(
    session_id: str,
    role: str,
    content: Optional[str] = None,
    components: Optional[List[Dict]] = None,
    action: Optional[str] = None,
    action_data: Optional[Dict] = None
) -> bool:
    """
    Save a message to the chat history.

    Args:
        session_id: The session UUID
        role: 'user', 'assistant', or 'component'
        content: Text content (for user/assistant messages)
        components: List of UI components (for component messages)
        action: Action name (for user action messages)
        action_data: Action data (for user action messages)

    Returns:
        True if successful, False otherwise
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Convert lists/dicts to JSON strings
        components_json = json.dumps(components) if components else None
        action_data_json = json.dumps(action_data) if action_data else None

        cursor.execute("""
            INSERT INTO chat_history
            (session_id, role, content, components, action, action_data)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (session_id, role, content, components_json, action, action_data_json))

        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error saving message: {e}")
        return False


def get_conversation_history(session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Retrieve recent conversation history for a session.

    Args:
        session_id: The session UUID
        limit: Maximum number of messages to retrieve (default 10)

    Returns:
        List of message dictionaries, ordered by timestamp (oldest first)
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT role, content, components, action, action_data, timestamp
            FROM chat_history
            WHERE session_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (session_id, limit))

        rows = cursor.fetchall()
        conn.close()

        # Convert to list of dicts and reverse to get chronological order
        messages = []
        for row in reversed(rows):
            msg = {
                "role": row["role"],
                "content": row["content"],
                "components": json.loads(row["components"]) if row["components"] else None,
                "action": row["action"],
                "action_data": json.loads(row["action_data"]) if row["action_data"] else None,
                "timestamp": row["timestamp"]
            }
            messages.append(msg)

        return messages
    except Exception as e:
        print(f"Error retrieving conversation history: {e}")
        return []


def get_lead(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Check if a lead has been collected for this session.

    Args:
        session_id: The session UUID

    Returns:
        Lead data dictionary if found, None otherwise
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT name, email, phone, additional_data, created_at
            FROM leads
            WHERE session_id = ?
        """, (session_id,))

        row = cursor.fetchone()
        conn.close()

        if row:
            lead = {
                "name": row["name"],
                "email": row["email"],
                "phone": row["phone"],
                "created_at": row["created_at"]
            }
            # Add additional fields if present
            if row["additional_data"]:
                additional = json.loads(row["additional_data"])
                lead.update(additional)
            return lead

        return None
    except Exception as e:
        print(f"Error retrieving lead: {e}")
        return None


def get_preferences(session_id: str) -> Dict[str, str]:
    """
    Get all collected preferences for a session.

    Args:
        session_id: The session UUID

    Returns:
        Dictionary mapping preference keys to values
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT preference_key, preference_value
            FROM user_preferences
            WHERE session_id = ?
        """, (session_id,))

        rows = cursor.fetchall()
        conn.close()

        # Convert to dictionary
        preferences = {row["preference_key"]: row["preference_value"] for row in rows}
        return preferences
    except Exception as e:
        print(f"Error retrieving preferences: {e}")
        return {}

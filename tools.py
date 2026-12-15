import json
import re
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "support.db"
KB_DIR = BASE_DIR / "kb"


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                customer_email TEXT,
                item TEXT,
                status TEXT,
                amount REAL,
                updated_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ticket_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.executemany(
            "INSERT OR IGNORE INTO orders (order_id, customer_email, item, status, amount, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("ORD-1001", "alice@example.com", "Pro Team Annual (5 seats)", "delivered", 49.00, "2026-12-10"),
                ("ORD-1002", "bob@example.com", "Hardware Starter Kit", "payment_failed_hold", 149.00, "2026-12-12"),
                ("ORD-1003", "carol@example.com", "Enterprise Add-on", "refund_pending", 99.00, "2026-12-11"),
            ],
        )


def lookup_order(order_id: str) -> str:
    if not re.fullmatch(r"ORD-\d{4,}", order_id):
        raise ValueError(
            f"Invalid order_id '{order_id}'. Format must be 'ORD-<digits>' (for example, 'ORD-1002')."
        )
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM orders WHERE order_id = ?",
            (order_id,),
        ).fetchone()
    if row is None:
        raise LookupError(f"Order '{order_id}' was not found in the database.")
    return json.dumps(dict(row))


def search_kb(query: str) -> str:
    keywords = [w for w in re.findall(r"[a-z0-9_]+", query.lower()) if len(w) > 2]
    if not keywords:
        raise ValueError("Search query must contain at least one keyword (>2 characters).")
    if not KB_DIR.exists():
        raise FileNotFoundError(f"Knowledge base directory '{KB_DIR}' does not exist.")

    matches = []
    for doc in sorted(KB_DIR.glob("*.md")):
        text = doc.read_text(encoding="utf-8")
        lowered = text.lower()
        hits = sum(1 for kw in keywords if kw in lowered)
        if hits:
            matches.append((hits, f"### {doc.name}\n{text.strip()}"))

    if not matches:
        return (
            f"No KB articles matched '{query}'. "
            "Try broader keywords like 'hold', 'order', 'refund', or 'login'."
        )

    matches.sort(key=lambda pair: pair[0], reverse=True)
    return "\n\n".join(snippet for _, snippet in matches[:2])


def add_ticket_note(note: str) -> str:
    cleaned = note.strip()
    if not cleaned:
        raise ValueError("Ticket note cannot be empty.")
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("INSERT INTO ticket_notes (note) VALUES (?)", (cleaned,))
        note_id = cur.lastrowid
    return json.dumps({"status": "saved", "note_id": note_id, "note": cleaned})


TOOLS = [
    {
        "name": "lookup_order",
        "description": "Look up an order's item, status, amount, and last update in the SQLite orders database.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The order identifier mentioned by the customer.",
                }
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "search_kb",
        "description": "Keyword search across internal markdown help docs for support policies and troubleshooting steps.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Space-separated search keywords.",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "add_ticket_note",
        "description": "Save an internal note on the ticket summarizing findings or follow-up actions for human agents.",
        "input_schema": {
            "type": "object",
            "properties": {
                "note": {
                    "type": "string",
                    "description": "Concise internal note for the support team.",
                }
            },
            "required": ["note"],
        },
    },
]

TOOL_HANDLERS = {
    "lookup_order": lookup_order,
    "search_kb": search_kb,
    "add_ticket_note": add_ticket_note,
}


def run_tool(name: str, tool_input: dict) -> tuple[str, bool]:
    """Execute a tool safely, returning (result_text, is_error) instead of raising."""
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        return f"KeyError: Unknown tool '{name}'. Available tools: {list(TOOL_HANDLERS)}", True
    if not isinstance(tool_input, dict):
        return f"TypeError: Tool input must be an object, got {type(tool_input).__name__}.", True
    try:
        return handler(**tool_input), False
    except Exception as e:
        return f"{type(e).__name__}: {e}", True

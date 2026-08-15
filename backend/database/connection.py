import sqlite3
import os
from pathlib import Path
from typing import Generator

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

MASTER_DB_PATH = DATA_DIR / "master.db"
USER_DB_PATH = DATA_DIR / "user_storage.db"

def get_master_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(MASTER_DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def get_user_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(USER_DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_databases():
    """Initializes tables for master cards, set printings, user inventory, and storage containers."""
    # 1. Master DB initialization
    with get_master_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS master_cards (
                passcode INTEGER PRIMARY KEY,
                name_ja TEXT NOT NULL,
                name_zh TEXT,
                name_en TEXT,
                card_type TEXT,
                type_desc TEXT,
                attribute TEXT,
                race TEXT,
                level INTEGER,
                atk INTEGER,
                def INTEGER,
                effect_desc TEXT,
                image_url TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS set_printings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                passcode INTEGER NOT NULL,
                set_code TEXT NOT NULL,
                set_name TEXT,
                rarities_json TEXT NOT NULL,
                art_image_hash TEXT,
                FOREIGN KEY(passcode) REFERENCES master_cards(passcode)
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_set_code ON set_printings(set_code)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_print_passcode ON set_printings(passcode)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_card_name_ja ON master_cards(name_ja)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_card_name_zh ON master_cards(name_zh)")
        conn.commit()

    # 2. User Inventory DB initialization
    with get_user_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS storage_containers (
                storage_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                storage_type TEXT DEFAULT 'binder_9pocket',
                total_pages INTEGER DEFAULT 20,
                description TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_inventory (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                passcode INTEGER NOT NULL,
                set_code TEXT NOT NULL,
                rarity TEXT NOT NULL,
                condition TEXT DEFAULT 'NM',
                language TEXT DEFAULT 'JA',
                storage_id TEXT NOT NULL,
                page_num INTEGER DEFAULT 1,
                slot_num INTEGER DEFAULT 1,
                quantity INTEGER DEFAULT 1,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(storage_id) REFERENCES storage_containers(storage_id)
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_passcode ON user_inventory(passcode)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_storage ON user_inventory(storage_id, page_num)")
        conn.commit()

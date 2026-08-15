import json
import sqlite3
from typing import List, Optional, Dict, Any, Tuple
from .connection import get_master_db, get_user_db
from .models import (
    MasterCard, SetPrinting, StorageContainer, UserInventoryItem,
    QuickAddCardRequest, StorageType, CardCondition, CardLanguage
)

class MasterCardRepository:
    """Repository for querying master OCG card data, set printings, and candidate rarities."""
    
    @staticmethod
    def get_by_passcode(passcode: int) -> Optional[MasterCard]:
        with get_master_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM master_cards WHERE passcode = ?", (passcode,))
            row = cursor.fetchone()
            if not row:
                return None
            return MasterCard(
                passcode=row["passcode"],
                name_ja=row["name_ja"],
                name_zh=row["name_zh"],
                name_en=row["name_en"],
                card_type=row["card_type"],
                type_desc=row["type_desc"],
                attribute=row["attribute"],
                race=row["race"],
                level=row["level"],
                atk=row["atk"],
                defense=row["def"],
                effect_desc=row["effect_desc"],
                image_url=row["image_url"]
            )

    @staticmethod
    def get_printings_by_passcode(passcode: int) -> List[SetPrinting]:
        with get_master_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM set_printings WHERE passcode = ?", (passcode,))
            rows = cursor.fetchall()
            results = []
            for r in rows:
                results.append(SetPrinting(
                    id=r["id"],
                    passcode=r["passcode"],
                    set_code=r["set_code"],
                    set_name=r["set_name"],
                    rarities=json.loads(r["rarities_json"]),
                    art_image_hash=r["art_image_hash"]
                ))
            return results

    @staticmethod
    def get_printing_by_set_code(set_code: str) -> Optional[Tuple[MasterCard, SetPrinting]]:
        """Look up by exact or clean set code (e.g. RC04-JP009)."""
        clean_code = set_code.strip().upper()
        with get_master_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT p.id as print_id, p.passcode, p.set_code, p.set_name, p.rarities_json, p.art_image_hash,
                       c.name_ja, c.name_zh, c.name_en, c.card_type, c.type_desc, c.attribute, c.race, c.level, c.atk, c.def, c.effect_desc, c.image_url
                FROM set_printings p
                JOIN master_cards c ON p.passcode = c.passcode
                WHERE UPPER(p.set_code) = ? OR UPPER(p.set_code) LIKE ?
                LIMIT 1
            """, (clean_code, f"%{clean_code}%"))
            row = cursor.fetchone()
            if not row:
                return None
            
            card = MasterCard(
                passcode=row["passcode"],
                name_ja=row["name_ja"],
                name_zh=row["name_zh"],
                name_en=row["name_en"],
                card_type=row["card_type"],
                type_desc=row["type_desc"],
                attribute=row["attribute"],
                race=row["race"],
                level=row["level"],
                atk=row["atk"],
                defense=row["def"],
                effect_desc=row["effect_desc"],
                image_url=row["image_url"]
            )
            printing = SetPrinting(
                id=row["print_id"],
                passcode=row["passcode"],
                set_code=row["set_code"],
                set_name=row["set_name"],
                rarities=json.loads(row["rarities_json"]),
                art_image_hash=row["art_image_hash"]
            )
            return card, printing

    @staticmethod
    def search_cards(query: str, limit: int = 20) -> List[Dict[str, Any]]:
        clean = f"%{query.strip()}%"
        with get_master_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT c.*, p.set_code, p.rarities_json 
                FROM master_cards c
                LEFT JOIN set_printings p ON c.passcode = p.passcode
                WHERE c.name_ja LIKE ? OR c.name_zh LIKE ? OR c.name_en LIKE ? OR CAST(c.passcode AS TEXT) LIKE ? OR p.set_code LIKE ?
                LIMIT ?
            """, (clean, clean, clean, clean, clean, limit))
            rows = cursor.fetchall()
            results = []
            for r in rows:
                results.append({
                    "passcode": r["passcode"],
                    "name_ja": r["name_ja"],
                    "name_zh": r["name_zh"],
                    "name_en": r["name_en"],
                    "card_type": r["card_type"],
                    "set_code": r["set_code"],
                    "rarities": json.loads(r["rarities_json"]) if r["rarities_json"] else ["N"]
                })
            return results


class StorageRepository:
    """Repository for physical storage containers (Binders, Deck Boxes, Bulk Boxes)."""

    @staticmethod
    def list_containers() -> List[StorageContainer]:
        with get_user_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM storage_containers ORDER BY storage_id ASC")
            rows = cursor.fetchall()
            return [
                StorageContainer(
                    storage_id=r["storage_id"],
                    name=r["name"],
                    storage_type=r["storage_type"],
                    total_pages=r["total_pages"],
                    description=r["description"]
                ) for r in rows
            ]

    @staticmethod
    def create_container(container: StorageContainer) -> StorageContainer:
        with get_user_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO storage_containers (storage_id, name, storage_type, total_pages, description)
                VALUES (?, ?, ?, ?, ?)
            """, (container.storage_id, container.name, container.storage_type.value, container.total_pages, container.description))
            conn.commit()
            return container

    @staticmethod
    def delete_container(storage_id: str) -> bool:
        with get_user_db() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM storage_containers WHERE storage_id = ?", (storage_id,))
            cursor.execute("DELETE FROM user_inventory WHERE storage_id = ?", (storage_id,))
            conn.commit()
            return True


class InventoryRepository:
    """Repository for managing owned physical cards, storage locations, and quantities."""

    @staticmethod
    def add_card(item: QuickAddCardRequest) -> UserInventoryItem:
        with get_user_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO user_inventory 
                (passcode, set_code, rarity, condition, language, storage_id, page_num, slot_num, quantity, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item.passcode, item.set_code, item.rarity, item.condition.value,
                item.language.value, item.storage_id, item.page_num, item.slot_num,
                item.quantity, item.notes
            ))
            item_id = cursor.lastrowid
            conn.commit()
            
            # Fetch names from Master DB
            card = MasterCardRepository.get_by_passcode(item.passcode)
            
            return UserInventoryItem(
                item_id=item_id,
                passcode=item.passcode,
                card_name_ja=card.name_ja if card else "未知卡片",
                card_name_zh=card.name_zh if card else None,
                set_code=item.set_code,
                rarity=item.rarity,
                condition=item.condition,
                language=item.language,
                storage_id=item.storage_id,
                page_num=item.page_num,
                slot_num=item.slot_num,
                quantity=item.quantity,
                notes=item.notes
            )

    @staticmethod
    def get_all_inventory() -> List[UserInventoryItem]:
        with get_user_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT i.*, s.name as storage_name 
                FROM user_inventory i
                LEFT JOIN storage_containers s ON i.storage_id = s.storage_id
                ORDER BY i.item_id DESC
            """)
            rows = cursor.fetchall()
            
            items = []
            for r in rows:
                card = MasterCardRepository.get_by_passcode(r["passcode"])
                items.append(UserInventoryItem(
                    item_id=r["item_id"],
                    passcode=r["passcode"],
                    card_name_ja=card.name_ja if card else "未知卡片",
                    card_name_zh=card.name_zh if card else None,
                    set_code=r["set_code"],
                    rarity=r["rarity"],
                    condition=CardCondition(r["condition"]),
                    language=CardLanguage(r["language"]),
                    storage_id=r["storage_id"],
                    storage_name=r["storage_name"],
                    page_num=r["page_num"],
                    slot_num=r["slot_num"],
                    quantity=r["quantity"],
                    notes=r["notes"],
                    created_at=str(r["created_at"])
                ))
            return items

    @staticmethod
    def get_inventory_by_container(storage_id: str, page_num: Optional[int] = None) -> List[UserInventoryItem]:
        with get_user_db() as conn:
            cursor = conn.cursor()
            if page_num is not None:
                cursor.execute("""
                    SELECT i.*, s.name as storage_name 
                    FROM user_inventory i
                    LEFT JOIN storage_containers s ON i.storage_id = s.storage_id
                    WHERE i.storage_id = ? AND i.page_num = ?
                    ORDER BY i.slot_num ASC
                """, (storage_id, page_num))
            else:
                cursor.execute("""
                    SELECT i.*, s.name as storage_name 
                    FROM user_inventory i
                    LEFT JOIN storage_containers s ON i.storage_id = s.storage_id
                    WHERE i.storage_id = ?
                    ORDER BY i.page_num ASC, i.slot_num ASC
                """, (storage_id,))
            
            rows = cursor.fetchall()
            items = []
            for r in rows:
                card = MasterCardRepository.get_by_passcode(r["passcode"])
                items.append(UserInventoryItem(
                    item_id=r["item_id"],
                    passcode=r["passcode"],
                    card_name_ja=card.name_ja if card else "未知卡片",
                    card_name_zh=card.name_zh if card else None,
                    set_code=r["set_code"],
                    rarity=r["rarity"],
                    condition=CardCondition(r["condition"]),
                    language=CardLanguage(r["language"]),
                    storage_id=r["storage_id"],
                    storage_name=r["storage_name"],
                    page_num=r["page_num"],
                    slot_num=r["slot_num"],
                    quantity=r["quantity"],
                    notes=r["notes"],
                    created_at=str(r["created_at"])
                ))
            return items

    @staticmethod
    def delete_item(item_id: int) -> bool:
        with get_user_db() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM user_inventory WHERE item_id = ?", (item_id,))
            conn.commit()
            return True

    @staticmethod
    def get_inventory_by_passcodes(passcodes: List[int]) -> List[Dict[str, Any]]:
        """Fetch all physical copies matching a list of passcodes for deck analysis."""
        if not passcodes:
            return []
        
        placeholders = ",".join("?" for _ in passcodes)
        with get_user_db() as conn:
            cursor = conn.cursor()
            cursor.execute(f"""
                SELECT i.*, s.name as storage_name 
                FROM user_inventory i
                LEFT JOIN storage_containers s ON i.storage_id = s.storage_id
                WHERE i.passcode IN ({placeholders})
                ORDER BY i.storage_id, i.page_num, i.slot_num
            """, passcodes)
            rows = cursor.fetchall()
            
            results = []
            for r in rows:
                card = MasterCardRepository.get_by_passcode(r["passcode"])
                results.append({
                    "item_id": r["item_id"],
                    "passcode": r["passcode"],
                    "card_name_ja": card.name_ja if card else "未知卡片",
                    "card_name_zh": card.name_zh if card else None,
                    "set_code": r["set_code"],
                    "rarity": r["rarity"],
                    "storage_id": r["storage_id"],
                    "storage_name": r["storage_name"] or r["storage_id"],
                    "page_num": r["page_num"],
                    "slot_num": r["slot_num"],
                    "quantity": r["quantity"]
                })
            return results

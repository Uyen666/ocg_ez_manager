from __future__ import annotations
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime

class RarityTier(str, Enum):
    N = "N"          # Normal (普卡)
    R = "R"          # Rare (銀字)
    SR = "SR"        # Super Rare (亮面)
    UR = "UR"        # Ultra Rare (金字)
    SER = "SER"      # Secret Rare (斜碎/半鑽)
    QCSER = "QCSER"  # 25th Quarter Century Secret Rare (25週年紅碎)
    UTR = "UTR"      # Ultimate Rare (浮雕)
    CR = "CR"        # Collector's Rare (收藏家白金)
    HR = "HR"        # Holographic / Ghost Rare (雷射)
    OTHER = "OTHER"

class CardLanguage(str, Enum):
    JA = "JA"  # 日文 (OCG)
    TC = "TC"  # 繁體中文 (亞洲中文)
    SC = "SC"  # 簡體中文
    EN = "EN"  # 英文 (TCG)

class CardCondition(str, Enum):
    NM = "NM"  # Near Mint (近未動)
    EX = "EX"  # Excellent (微瑕)
    LP = "LP"  # Light Played (輕微使用)
    MP = "MP"  # Moderate Played (明顯使用)
    HP = "HP"  # Heavy Played (重損)

class StorageType(str, Enum):
    BINDER_9POCKET = "binder_9pocket"  # 9格卡冊
    BINDER_4POCKET = "binder_4pocket"  # 4格卡冊
    DECK_BOX = "deck_box"              # 牌盒
    BULK_BOX = "bulk_box"              # 散卡大盒

class MasterCard(BaseModel):
    passcode: int
    name_ja: str
    name_zh: Optional[str] = None
    name_en: Optional[str] = None
    card_type: Optional[str] = None      # Monster / Spell / Trap
    type_desc: Optional[str] = None      # e.g., Effect Monster, Quick-Play Spell
    attribute: Optional[str] = None      # DARK, LIGHT, FIRE, WATER, EARTH, WIND, DIVINE
    race: Optional[str] = None           # Dragon, Spellcaster, etc.
    level: Optional[int] = None
    atk: Optional[int] = None
    defense: Optional[int] = Field(default=None, alias="def")
    effect_desc: Optional[str] = None
    image_url: Optional[str] = None

class SetPrinting(BaseModel):
    id: Optional[int] = None
    passcode: int
    set_code: str                        # e.g., "RC04-JP009"
    set_name: Optional[str] = None       # e.g., "Rarity Collection 2023"
    rarities: List[str]                  # e.g., ["N", "SR", "UR", "SER", "QCSER"]
    art_image_hash: Optional[str] = None

class StorageContainer(BaseModel):
    storage_id: str                      # unique ID e.g. "binder_a"
    name: str                            # Display name e.g. "9格卡冊 A (主力手坑)"
    storage_type: StorageType = StorageType.BINDER_9POCKET
    total_pages: int = 20
    description: Optional[str] = None

class UserInventoryItem(BaseModel):
    item_id: Optional[int] = None
    passcode: int
    card_name_ja: Optional[str] = None
    card_name_zh: Optional[str] = None
    set_code: str                        # e.g., "RC04-JP009"
    rarity: str                          # e.g., "QCSER"
    condition: CardCondition = CardCondition.NM
    language: CardLanguage = CardLanguage.JA
    storage_id: str
    storage_name: Optional[str] = None
    page_num: Optional[int] = 1
    slot_num: Optional[int] = 1          # 1~9 in a 9-pocket page
    quantity: int = 1
    notes: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class QuickAddCardRequest(BaseModel):
    passcode: int
    set_code: str
    rarity: str
    storage_id: str
    page_num: Optional[int] = 1
    slot_num: Optional[int] = 1
    quantity: int = 1
    language: CardLanguage = CardLanguage.JA
    condition: CardCondition = CardCondition.NM
    notes: Optional[str] = None

class CardDetectionCandidate(BaseModel):
    passcode: int
    name_ja: str
    name_zh: Optional[str] = None
    set_code: str
    candidate_rarities: List[str]
    confidence: float
    art_matched: bool = False
    suggested_storage_id: Optional[str] = None
    suggested_page: Optional[int] = None
    suggested_slot: Optional[int] = None

class AllocationStrategy(str, Enum):
    LOWEST_RARITY = "LOWEST_RARITY"      # 優先使用平卡/低罕，保護高罕收藏
    LOCATION_PROXIMITY = "LOCATION_PROXIMITY" # 同卡冊/卡盒優先，減少翻找距離
    HIGHEST_RARITY = "HIGHEST_RARITY"    # 優先使用最高罕貴度 (豪華構築)

class AllocatedCard(BaseModel):
    passcode: int
    name_ja: str
    name_zh: Optional[str] = None
    set_code: str
    rarity: str
    storage_id: str
    storage_name: str
    page_num: Optional[int] = None
    slot_num: Optional[int] = None
    item_id: int

class MissingCard(BaseModel):
    passcode: int
    name_ja: str
    name_zh: Optional[str] = None
    required_count: int
    owned_count: int
    missing_count: int

class PickupStep(BaseModel):
    storage_id: str
    storage_name: str
    page_num: Optional[int] = None
    slot_num: Optional[int] = None
    card_name: str
    set_code: str
    rarity: str
    quantity: int = 1

class DeckAnalysisResult(BaseModel):
    deck_name: str
    total_required: int
    total_found: int
    total_missing: int
    fulfillment_rate: float
    allocated_cards: List[AllocatedCard]
    missing_cards: List[MissingCard]
    pickup_route: List[PickupStep]
    export_borrow_text: str

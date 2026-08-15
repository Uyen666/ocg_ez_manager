import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Any
from .connection import get_master_db, get_user_db, init_databases
from .models import MasterCard, SetPrinting, StorageContainer, StorageType

# Pre-populated high-frequency staples & popular sets (RC04, PAC1, QCDB, 25PP, etc.)
STAPLE_CARDS = [
    {
        "card": {
            "passcode": 14558127,
            "name_ja": "灰流うらら",
            "name_zh": "灰流麗",
            "name_en": "Ash Blossom & Joyous Spring",
            "card_type": "Monster",
            "type_desc": "Tuner / Effect Monster",
            "attribute": "FIRE",
            "race": "Zombie",
            "level": 3,
            "atk": 0,
            "def": 1800,
            "effect_desc": "此卡名的效果1回合只能使用1次。①：包含以下任一效果的魔法·陷阱·怪獸的效果發動時，把此卡從手牌捨棄才能發動。那個效果無效。●從牌組把卡加入手牌的效果●從牌組把怪獸特殊召喚的效果●從牌組把卡送去墓地的效果"
        },
        "printings": [
            {"set_code": "RC04-JP009", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "PAC1-JP016", "set_name": "Prismatic Art Collection", "rarities": ["N", "SR", "SER", "PSE"]},
            {"set_code": "MACR-JP036", "set_name": "Maximum Crisis", "rarities": ["SR", "SER"]},
            {"set_code": "20TH-JPC85", "set_name": "20th Anniversary Legend Collection", "rarities": ["SER", "20SER"]}
        ]
    },
    {
        "card": {
            "passcode": 23434538,
            "name_ja": "増殖するＧ",
            "name_zh": "增殖的G",
            "name_en": "Maxx \"C\"",
            "card_type": "Monster",
            "type_desc": "Effect Monster",
            "attribute": "EARTH",
            "race": "Insect",
            "level": 2,
            "atk": 500,
            "def": 200,
            "effect_desc": "此卡名的效果1回合只能使用1次，在對方回合也能發動。①：把此卡從手牌送去墓地才能發動。這個回合，適用以下效果。●每次對方把怪獸特殊召喚，自己抽1張。"
        },
        "printings": [
            {"set_code": "RC04-JP005", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "TRC1-JP026", "set_name": "The Rarity Collection", "rarities": ["SR", "SER"]},
            {"set_code": "EXP4-JP032", "set_name": "Extra Pack Volume 4", "rarities": ["N", "R"]}
        ]
    },
    {
        "card": {
            "passcode": 24224830,
            "name_ja": "墓穴の指名者",
            "name_zh": "墓穴的指名者",
            "name_en": "Called by the Grave",
            "card_type": "Spell",
            "type_desc": "Quick-Play Spell",
            "attribute": "SPELL",
            "race": "Quick-Play",
            "level": 0,
            "atk": 0,
            "def": 0,
            "effect_desc": "①：以對方墓地1隻怪獸為對象才能發動。那隻怪獸除外。直到下個回合結束時，這個效果除外的怪獸以及原本卡名和那隻怪獸相同的怪獸的效果無效化。"
        },
        "printings": [
            {"set_code": "RC04-JP058", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "FLOD-JP065", "set_name": "Flames of Destruction", "rarities": ["N", "R"]},
            {"set_code": "20TH-JPC94", "set_name": "20th Anniversary Legend Collection", "rarities": ["SER", "20SER"]}
        ]
    },
    {
        "card": {
            "passcode": 65681983,
            "name_ja": "抹殺の指名者",
            "name_zh": "抹殺的指名者",
            "name_en": "Crossout Designator",
            "card_type": "Spell",
            "type_desc": "Quick-Play Spell",
            "attribute": "SPELL",
            "race": "Quick-Play",
            "level": 0,
            "atk": 0,
            "def": 0,
            "effect_desc": "此卡名的卡在1回合只能發動1張。①：宣言1個卡名才能發動。把宣言的1張卡從自己牌組除外。直到回合結束時，這個效果除外的卡以及原本卡名和那張卡相同的卡的效果無效化。"
        },
        "printings": [
            {"set_code": "RC04-JP060", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "VB21-JP001", "set_name": "The Valuable Book 21", "rarities": ["UR"]}
        ]
    },
    {
        "card": {
            "passcode": 10045474,
            "name_ja": "無限泡影",
            "name_zh": "無限泡影",
            "name_en": "Infinite Impermanence",
            "card_type": "Trap",
            "type_desc": "Normal Trap",
            "attribute": "TRAP",
            "race": "Normal",
            "level": 0,
            "atk": 0,
            "def": 0,
            "effect_desc": "自己場上沒有卡存在的場合，此卡也能從手牌發動。①：以對方場上1隻表側表示怪獸為對象才能發動。那隻怪獸的效果直到回合結束時無效。覆蓋的此卡發動的場合，再在這個回合讓和此卡相同縱列的其他魔法·陷阱卡的效果無效化。"
        },
        "printings": [
            {"set_code": "RC04-JP076", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "FLOD-JP077", "set_name": "Flames of Destruction", "rarities": ["SR", "SER"]},
            {"set_code": "20TH-JPC99", "set_name": "20th Anniversary Legend Collection", "rarities": ["SER", "20SER"]}
        ]
    },
    {
        "card": {
            "passcode": 27204311,
            "name_ja": "原始生命態ニビル",
            "name_zh": "原始生命態 尼比魯",
            "name_en": "Nibiru, the Primal Being",
            "card_type": "Monster",
            "type_desc": "Effect Monster",
            "attribute": "LIGHT",
            "race": "Rock",
            "level": 11,
            "atk": 3000,
            "def": 600,
            "effect_desc": "此卡名的效果1回合只能使用1次。①：對方在主要階段把5隻以上怪獸召喚·特殊召喚的場合才能發動。把場上的表側表示怪獸全部解放，此卡從手牌特殊召喚。那之後，在對方場上把1隻「原始生命態衍生物」特殊召喚。"
        },
        "printings": [
            {"set_code": "RC04-JP016", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "EP19-JP067", "set_name": "Extra Pack 2019", "rarities": ["UR", "SER"]}
        ]
    },
    {
        "card": {
            "passcode": 29301450,
            "name_ja": "Ｓ：Ｐリトルナイト",
            "name_zh": "S:P 小夜",
            "name_en": "S:P Little Knight",
            "card_type": "Monster",
            "type_desc": "Link / Effect Monster",
            "attribute": "DARK",
            "race": "Warrior",
            "level": 2,
            "atk": 1600,
            "def": 0,
            "effect_desc": "效果怪獸2隻。此卡名的①②效果1回合各能使用1次。①：此卡融合·同步·超量·連結怪獸任一為素材作連結召喚成功的場合，以自己或對方的場上·墓地1張卡為對象才能發動。那張卡除外。這個回合，自己的怪獸不能直接攻擊。②：對方把效果發動時，以包含自己場上的怪獸的場上2隻表側表示怪獸為對象才能發動。那2隻怪獸直到結束階段除外。"
        },
        "printings": [
            {"set_code": "AGOV-JP046", "set_name": "Age of Overlord", "rarities": ["SR", "SER", "QCSER"]}
        ]
    },
    {
        "card": {
            "passcode": 97268402,
            "name_ja": "エフェクト・ヴェーラー",
            "name_zh": "效果遮蒙者 (絲襪)",
            "name_en": "Effect Veiler",
            "card_type": "Monster",
            "type_desc": "Tuner / Effect Monster",
            "attribute": "LIGHT",
            "race": "Spellcaster",
            "level": 1,
            "atk": 0,
            "def": 0,
            "effect_desc": "①：對方主要階段把此卡從手牌送去墓地，以對方場上1隻效果怪獸為對象才能發動。那隻對方怪獸的效果直到回合結束時無效。"
        },
        "printings": [
            {"set_code": "RC04-JP003", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "PAC1-JP014", "set_name": "Prismatic Art Collection", "rarities": ["N", "SR", "SER", "PSE"]}
        ]
    },
    {
        "card": {
            "passcode": 59438930,
            "name_ja": "屋敷わらし",
            "name_zh": "屋敷童",
            "name_en": "Ghost Belle & Haunted Mansion",
            "card_type": "Monster",
            "type_desc": "Tuner / Effect Monster",
            "attribute": "EARTH",
            "race": "Zombie",
            "level": 3,
            "atk": 0,
            "def": 1800,
            "effect_desc": "此卡名的效果1回合只能使用1次。①：包含以下任一效果的魔法·陷阱·怪獸的效果發動時，把此卡從手牌捨棄才能發動。那個發動無效。●從墓地把卡加入手牌·牌組·額外牌組的效果●從墓地把怪獸特殊召喚的效果●從墓地把卡除外的效果"
        },
        "printings": [
            {"set_code": "RC04-JP010", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "PAC1-JP017", "set_name": "Prismatic Art Collection", "rarities": ["N", "SR", "SER", "PSE"]}
        ]
    },
    {
        "card": {
            "passcode": 94145021,
            "name_ja": "ドロール＆ロックバード",
            "name_zh": "小丑與鎖鳥",
            "name_en": "Droll & Lock Bird",
            "card_type": "Monster",
            "type_desc": "Effect Monster",
            "attribute": "WIND",
            "race": "Spellcaster",
            "level": 1,
            "atk": 0,
            "def": 0,
            "effect_desc": "①：對方在抽牌階段以外從牌組把卡加入手牌的場合，把此卡從手牌送去墓地才能發動。這個回合，雙方不能從牌組把卡加入手牌。這個效果在對方回合也能發動。"
        },
        "printings": [
            {"set_code": "RC04-JP007", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "PAC1-JP015", "set_name": "Prismatic Art Collection", "rarities": ["N", "SR", "SER", "PSE"]}
        ]
    },
    {
        "card": {
            "passcode": 34507039,
            "name_ja": "三戦の才",
            "name_zh": "三戰之才",
            "name_en": "Triple Tactics Talent",
            "card_type": "Spell",
            "type_desc": "Normal Spell",
            "attribute": "SPELL",
            "race": "Normal",
            "level": 0,
            "atk": 0,
            "def": 0,
            "effect_desc": "此卡名的卡在1回合只能發動1張。①：這個回合的自己主要階段對方有怪獸效果發動的場合，從以下效果選擇1個才能發動。●自己抽2張。●選對方場上1隻怪獸直到回合結束時得到控制權。●看對方手牌，從那之中選1張卡回到牌組。"
        },
        "printings": [
            {"set_code": "RC04-JP063", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR"]},
            {"set_code": "ROTD-JP062", "set_name": "Rise of the Duelist", "rarities": ["UR", "SER", "PSE"]}
        ]
    },
    {
        "card": {
            "passcode": 89631139,
            "name_ja": "青眼の白龍",
            "name_zh": "青眼白龍",
            "name_en": "Blue-Eyes White Dragon",
            "card_type": "Monster",
            "type_desc": "Normal Monster",
            "attribute": "LIGHT",
            "race": "Dragon",
            "level": 8,
            "atk": 3000,
            "def": 2500,
            "effect_desc": "以高攻擊力著稱的傳說之龍。任何對手都能粉碎，其破壞力不可估量。"
        },
        "printings": [
            {"set_code": "RC04-JP001", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR", "HR"]},
            {"set_code": "HC01-JP001", "set_name": "History Archive Collection", "rarities": ["UR", "SER", "UTR"]},
            {"set_code": "LB-01", "set_name": "Legend of Blue Eyes", "rarities": ["UR"]}
        ]
    },
    {
        "card": {
            "passcode": 46986414,
            "name_ja": "ブラック・マジシャン",
            "name_zh": "黑魔導 (黑魔術師)",
            "name_en": "Dark Magician",
            "card_type": "Monster",
            "type_desc": "Normal Monster",
            "attribute": "DARK",
            "race": "Spellcaster",
            "level": 7,
            "atk": 2500,
            "def": 2100,
            "effect_desc": "作為魔法師，攻擊力·守備力都是最高級別。"
        },
        "printings": [
            {"set_code": "RC04-JP002", "set_name": "Rarity Collection 2023", "rarities": ["N", "SR", "UR", "SER", "QCSER", "CR", "UTR", "HR"]},
            {"set_code": "PAC1-JP004", "set_name": "Prismatic Art Collection", "rarities": ["N", "SR", "SER", "PSE"]}
        ]
    }
]

DEFAULT_STORAGE_CONTAINERS = [
    {
        "storage_id": "binder_staples",
        "name": "📘 9格卡冊 A (主力手坑與泛用)",
        "storage_type": "binder_9pocket",
        "total_pages": 20,
        "description": "存放灰流麗、增殖G、指名者、泡影等手坑與主力卡"
    },
    {
        "storage_id": "binder_extra",
        "name": "📗 9格卡冊 B (額外怪獸)",
        "storage_type": "binder_9pocket",
        "total_pages": 15,
        "description": "存放連結、超量、同步、融合怪獸"
    },
    {
        "storage_id": "deckbox_main",
        "name": "📦 常用主力牌盒",
        "storage_type": "deck_box",
        "total_pages": 1,
        "description": "現役打比賽主要牌組盒"
    },
    {
        "storage_id": "bulk_box_1",
        "name": "🗃️ 泛用雜卡盒 #1",
        "storage_type": "bulk_box",
        "total_pages": 1,
        "description": "普卡/散卡備用庫存"
    }
]

def seed_database():
    """Seeds initial master database and default user storage containers."""
    init_databases()
    
    # 1. Seed Master DB
    with get_master_db() as conn:
        cursor = conn.cursor()
        for item in STAPLE_CARDS:
            c = item["card"]
            cursor.execute("""
                INSERT OR REPLACE INTO master_cards 
                (passcode, name_ja, name_zh, name_en, card_type, type_desc, attribute, race, level, atk, def, effect_desc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                c["passcode"], c["name_ja"], c.get("name_zh"), c.get("name_en"),
                c.get("card_type"), c.get("type_desc"), c.get("attribute"), c.get("race"),
                c.get("level"), c.get("atk"), c.get("def"), c.get("effect_desc")
            ))
            
            for p in item["printings"]:
                cursor.execute("""
                    INSERT OR REPLACE INTO set_printings 
                    (passcode, set_code, set_name, rarities_json)
                    VALUES (?, ?, ?, ?)
                """, (
                    c["passcode"], p["set_code"], p["set_name"], json.dumps(p["rarities"])
                ))
        conn.commit()

    # 2. Seed Default Storage Containers in User DB
    with get_user_db() as conn:
        cursor = conn.cursor()
        for sc in DEFAULT_STORAGE_CONTAINERS:
            cursor.execute("""
                INSERT OR IGNORE INTO storage_containers 
                (storage_id, name, storage_type, total_pages, description)
                VALUES (?, ?, ?, ?, ?)
            """, (sc["storage_id"], sc["name"], sc["storage_type"], sc["total_pages"], sc["description"]))
        conn.commit()
    
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    seed_database()

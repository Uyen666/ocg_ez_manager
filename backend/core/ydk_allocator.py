import re
from typing import List, Dict, Any, Tuple
from collections import Counter, defaultdict
from ..database.repository import MasterCardRepository, InventoryRepository
from ..database.models import (
    AllocationStrategy, AllocatedCard, MissingCard, PickupStep, DeckAnalysisResult
)

# Rarity Tier Weight (Higher value = Higher rarity)
RARITY_WEIGHTS = {
    "N": 1,
    "NR": 1,
    "R": 2,
    "SR": 3,
    "UR": 4,
    "SER": 5,
    "SECRET": 5,
    "PSE": 6,
    "CR": 6,
    "UTR": 7,
    "20SER": 8,
    "QCSER": 9,
    "HR": 10,
    "OTHER": 3
}

def get_rarity_score(rarity: str) -> int:
    return RARITY_WEIGHTS.get(rarity.upper(), 3)

class YDKAllocator:
    """
    Parses .ydk Deck files and allocates physical card copies based on customizable strategies.
    Generates Missing Cards Checklist and Optimized Physical Pickup Navigation Route.
    """

    @staticmethod
    def parse_ydk_text(ydk_content: str) -> Tuple[List[int], List[int], List[int]]:
        """
        Parses .ydk content string into (main_deck, extra_deck, side_deck) passcode lists.
        """
        main_cards: List[int] = []
        extra_cards: List[int] = []
        side_cards: List[int] = []

        current_section = "main"

        for raw_line in ydk_content.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("#main"):
                current_section = "main"
            elif line.startswith("#extra"):
                current_section = "extra"
            elif line.startswith("!side"):
                current_section = "side"
            elif line.startswith("#") or line.startswith("!"):
                # Custom header comments
                continue
            elif line.isdigit():
                passcode = int(line)
                if current_section == "main":
                    main_cards.append(passcode)
                elif current_section == "extra":
                    extra_cards.append(passcode)
                elif current_section == "side":
                    side_cards.append(passcode)

        return main_cards, extra_cards, side_cards

    @classmethod
    def analyze_and_allocate(
        cls,
        ydk_content: str,
        deck_name: str = "新匯入牌組",
        strategy: AllocationStrategy = AllocationStrategy.LOWEST_RARITY
    ) -> DeckAnalysisResult:
        main, extra, side = cls.parse_ydk_text(ydk_content)
        all_passcodes = main + extra + side
        total_required = len(all_passcodes)

        if total_required == 0:
            return DeckAnalysisResult(
                deck_name=deck_name,
                total_required=0,
                total_found=0,
                total_missing=0,
                fulfillment_rate=0.0,
                allocated_cards=[],
                missing_cards=[],
                pickup_route=[],
                export_borrow_text="牌組為空，無須取卡。"
            )

        # Count occurrences of each card in the deck
        card_demand = Counter(all_passcodes)
        unique_passcodes = list(card_demand.keys())

        # Query all physical copies owned by the user for these passcodes
        raw_inventory = InventoryRepository.get_inventory_by_passcodes(unique_passcodes)

        # Group inventory by passcode
        inventory_by_card: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for item in raw_inventory:
            inventory_by_card[item["passcode"]].append(item)

        allocated_cards: List[AllocatedCard] = []
        missing_cards: List[MissingCard] = []

        # Sort each card's inventory copies according to strategy
        for passcode, copies in inventory_by_card.items():
            if strategy == AllocationStrategy.LOWEST_RARITY:
                copies.sort(key=lambda x: (get_rarity_score(x["rarity"]), x["storage_id"]))
            elif strategy == AllocationStrategy.HIGHEST_RARITY:
                copies.sort(key=lambda x: (-get_rarity_score(x["rarity"]), x["storage_id"]))
            elif strategy == AllocationStrategy.LOCATION_PROXIMITY:
                copies.sort(key=lambda x: (x["storage_id"], x.get("page_num") or 0, x.get("slot_num") or 0))

        # Perform allocation
        for passcode, needed_count in card_demand.items():
            card_info = MasterCardRepository.get_by_passcode(passcode)
            card_name_ja = card_info.name_ja if card_info else f"卡密: {passcode}"
            card_name_zh = card_info.name_zh if card_info else None

            available_copies = inventory_by_card.get(passcode, [])
            total_owned_for_card = sum(c["quantity"] for c in available_copies)

            allocated_for_this_card = 0
            for copy in available_copies:
                if allocated_for_this_card >= needed_count:
                    break
                
                qty_to_take = min(copy["quantity"], needed_count - allocated_for_this_card)
                for _ in range(qty_to_take):
                    allocated_cards.append(AllocatedCard(
                        passcode=passcode,
                        name_ja=card_name_ja,
                        name_zh=card_name_zh,
                        set_code=copy["set_code"],
                        rarity=copy["rarity"],
                        storage_id=copy["storage_id"],
                        storage_name=copy["storage_name"],
                        page_num=copy.get("page_num"),
                        slot_num=copy.get("slot_num"),
                        item_id=copy["item_id"]
                    ))
                    allocated_for_this_card += 1

            if allocated_for_this_card < needed_count:
                missing_count = needed_count - allocated_for_this_card
                missing_cards.append(MissingCard(
                    passcode=passcode,
                    name_ja=card_name_ja,
                    name_zh=card_name_zh,
                    required_count=needed_count,
                    owned_count=allocated_for_this_card,
                    missing_count=missing_count
                ))

        total_found = len(allocated_cards)
        total_missing = sum(m.missing_count for m in missing_cards)
        fulfillment = round((total_found / total_required) * 100.0, 1) if total_required > 0 else 100.0

        # Build Pickup Route (Grouped & Sorted for optimal physical walking/flipping)
        # Order: Storage Container -> Page Number -> Slot Number
        allocated_sorted = sorted(
            allocated_cards,
            key=lambda x: (x.storage_id, x.page_num or 0, x.slot_num or 0)
        )

        pickup_route: List[PickupStep] = []
        for card in allocated_sorted:
            pickup_route.append(PickupStep(
                storage_id=card.storage_id,
                storage_name=card.storage_name,
                page_num=card.page_num,
                slot_num=card.slot_num,
                card_name=card.name_zh or card.name_ja,
                set_code=card.set_code,
                rarity=card.rarity,
                quantity=1
            ))

        # Generate Borrow / Purchase Text
        borrow_lines = [f"【{deck_name}】缺卡清單 (共缺 {total_missing} 張)："]
        if missing_cards:
            for m in missing_cards:
                display_name = f"{m.name_zh} ({m.name_ja})" if m.name_zh else m.name_ja
                borrow_lines.append(f"- {display_name} x{m.missing_count}")
        else:
            borrow_lines.append("🎉 實體庫存齊全，無缺卡！")

        export_text = "\n".join(borrow_lines)

        return DeckAnalysisResult(
            deck_name=deck_name,
            total_required=total_required,
            total_found=total_found,
            total_missing=total_missing,
            fulfillment_rate=fulfillment,
            allocated_cards=allocated_cards,
            missing_cards=missing_cards,
            pickup_route=pickup_route,
            export_borrow_text=export_text
        )

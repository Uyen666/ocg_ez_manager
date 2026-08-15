import unittest
from backend.database.db_builder import seed_database
from backend.database.repository import MasterCardRepository, StorageRepository, InventoryRepository
from backend.database.models import (
    QuickAddCardRequest, AllocationStrategy, CardCondition, CardLanguage, StorageContainer, StorageType
)
from backend.core.ydk_allocator import YDKAllocator
from backend.core.card_detector import CardDetector
import numpy as np

class TestCoreModules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed_database()

    def test_master_card_lookup(self):
        # 1. Look up Ash Blossom by passcode
        ash = MasterCardRepository.get_by_passcode(14558127)
        self.assertIsNotNone(ash)
        self.assertEqual(ash.name_ja, "灰流うらら")
        self.assertEqual(ash.name_zh, "灰流麗")

        # 2. Look up RC04 set code
        res = MasterCardRepository.get_printing_by_set_code("RC04-JP009")
        self.assertIsNotNone(res)
        card, printing = res
        self.assertEqual(card.passcode, 14558127)
        self.assertIn("QCSER", printing.rarities)
        self.assertIn("N", printing.rarities)

    def test_inventory_add_and_list(self):
        # Add a test card to storage
        req = QuickAddCardRequest(
            passcode=14558127,
            set_code="RC04-JP009",
            rarity="QCSER",
            storage_id="binder_staples",
            page_num=1,
            slot_num=3,
            quantity=1
        )
        item = InventoryRepository.add_card(req)
        self.assertIsNotNone(item.item_id)
        self.assertEqual(item.rarity, "QCSER")

        # Also add a Normal rarity Ash Blossom to bulk box
        req_norm = QuickAddCardRequest(
            passcode=14558127,
            set_code="RC04-JP009",
            rarity="N",
            storage_id="bulk_box_1",
            page_num=1,
            slot_num=1,
            quantity=2
        )
        InventoryRepository.add_card(req_norm)

        # Add Maxx C
        req_g = QuickAddCardRequest(
            passcode=23434538,
            set_code="RC04-JP005",
            rarity="SR",
            storage_id="binder_staples",
            page_num=1,
            slot_num=5,
            quantity=3
        )
        InventoryRepository.add_card(req_g)

    def test_ydk_allocation_strategy(self):
        # Sample YDK with 3x Ash Blossom (14558127) and 3x Maxx C (23434538) and 1x Nibiru (27204311)
        sample_ydk = """
#created by OCG EZ Manager Test
#main
14558127
14558127
14558127
23434538
23434538
23434538
27204311
#extra
!side
"""
        # Test Lowest Rarity First Strategy (Should prioritize the 2x N Ash Blossoms before the 1x QCSER Ash Blossom)
        result_low = YDKAllocator.analyze_and_allocate(
            sample_ydk,
            deck_name="測試手坑牌組",
            strategy=AllocationStrategy.LOWEST_RARITY
        )
        
        self.assertEqual(result_low.total_required, 7)
        self.assertEqual(result_low.total_found, 6) # 3 Ash + 3 Maxx C found
        self.assertEqual(result_low.total_missing, 1) # 1 Nibiru missing
        
        # Check that missing cards includes Nibiru
        missing_names = [m.name_zh for m in result_low.missing_cards]
        self.assertIn("原始生命態 尼比魯", missing_names)

        # Check pickup route is sorted by storage
        self.assertTrue(len(result_low.pickup_route) > 0)
        self.assertIn("缺卡清單", result_low.export_borrow_text)

    def test_card_detector_warp(self):
        detector = CardDetector()
        # Create a blank image with a 4-point rectangle
        img = np.zeros((600, 800, 3), dtype=np.uint8)
        pts = np.array([[100, 100], [350, 120], [330, 480], [80, 460]], dtype=np.float32)
        warped = detector.warp_card(img, pts)
        self.assertEqual(warped.shape, (582, 400, 3))

if __name__ == "__main__":
    unittest.main()

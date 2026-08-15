from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from ..database.repository import MasterCardRepository
from ..database.models import MasterCard, SetPrinting

router = APIRouter(prefix="/api/cards", tags=["Master Cards"])

@router.get("/search", response_model=List[Dict[str, Any]])
def search_cards(q: str = Query(..., min_length=1), limit: int = 20):
    """Search cards across Japanese, Chinese, English names, passcodes, or set codes."""
    return MasterCardRepository.search_cards(q, limit=limit)

@router.get("/{passcode}", response_model=MasterCard)
def get_card(passcode: int):
    """Get card details by 8-digit passcode."""
    card = MasterCardRepository.get_by_passcode(passcode)
    if not card:
        raise HTTPException(status_code=404, detail="Card not found in master database")
    return card

@router.get("/{passcode}/printings", response_model=List[SetPrinting])
def get_printings(passcode: int):
    """Get all physical release versions and rarity options for a card."""
    return MasterCardRepository.get_printings_by_passcode(passcode)

@router.get("/set/{set_code}")
def get_by_set_code(set_code: str):
    """Get card and rarities by set code (e.g., RC04-JP009)."""
    res = MasterCardRepository.get_printing_by_set_code(set_code)
    if not res:
        raise HTTPException(status_code=404, detail=f"Set code {set_code} not found")
    card, printing = res
    return {
        "card": card,
        "printing": printing
    }

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from ..database.repository import InventoryRepository, StorageRepository
from ..database.models import (
    UserInventoryItem, QuickAddCardRequest, StorageContainer
)

router = APIRouter(prefix="/api/inventory", tags=["User Inventory"])

@router.get("", response_model=List[UserInventoryItem])
def get_inventory():
    """Retrieve all physical cards currently recorded in collection."""
    return InventoryRepository.get_all_inventory()

@router.get("/containers", response_model=List[StorageContainer])
def get_containers():
    """List all physical storage binders, boxes, and containers."""
    return StorageRepository.list_containers()

@router.post("/containers", response_model=StorageContainer)
def create_container(container: StorageContainer):
    """Add a new physical binder or box."""
    return StorageRepository.create_container(container)

@router.delete("/containers/{storage_id}")
def delete_container(storage_id: str):
    """Delete a storage container and all cards in it."""
    success = StorageRepository.delete_container(storage_id)
    return {"success": success}

@router.get("/by-container/{storage_id}", response_model=List[UserInventoryItem])
def get_container_cards(storage_id: str, page: Optional[int] = None):
    """Get cards inside a specific binder or box, optionally filtered by page number."""
    return InventoryRepository.get_inventory_by_container(storage_id, page_num=page)

@router.post("/quick-add", response_model=UserInventoryItem)
def quick_add_card(payload: QuickAddCardRequest):
    """Add a scanned card to inventory (triggered by 1-5 hotkey confirmation)."""
    return InventoryRepository.add_card(payload)

@router.delete("/{item_id}")
def delete_inventory_item(item_id: int):
    """Remove a card instance from physical inventory."""
    success = InventoryRepository.delete_item(item_id)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"success": True}

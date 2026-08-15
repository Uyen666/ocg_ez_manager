from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Body
from typing import Optional
from pydantic import BaseModel
from ..core.ydk_allocator import YDKAllocator
from ..database.models import AllocationStrategy, DeckAnalysisResult

router = APIRouter(prefix="/api/deck", tags=["Deck & YDK Allocation"])

class AnalyzeDeckRequest(BaseModel):
    deck_name: Optional[str] = "我的牌組"
    ydk_content: str
    strategy: AllocationStrategy = AllocationStrategy.LOWEST_RARITY

@router.post("/analyze", response_model=DeckAnalysisResult)
def analyze_ydk_text(payload: AnalyzeDeckRequest):
    """
    Analyzes YDK content, checks physical stock, applies rarity/proximity strategy,
    and returns missing card checklist & pickup route.
    """
    if not payload.ydk_content.strip():
        raise HTTPException(status_code=400, detail="YDK content cannot be empty")
    
    return YDKAllocator.analyze_and_allocate(
        ydk_content=payload.ydk_content,
        deck_name=payload.deck_name or "匯入牌組",
        strategy=payload.strategy
    )

@router.post("/upload-ydk", response_model=DeckAnalysisResult)
async def upload_ydk_file(
    file: UploadFile = File(...),
    strategy: AllocationStrategy = Form(AllocationStrategy.LOWEST_RARITY)
):
    """Directly uploads a .ydk file and parses it."""
    try:
        content_bytes = await file.read()
        ydk_content = content_bytes.decode("utf-8", errors="ignore")
        deck_name = file.filename.replace(".ydk", "") if file.filename else "上傳牌組"
        
        return YDKAllocator.analyze_and_allocate(
            ydk_content=ydk_content,
            deck_name=deck_name,
            strategy=strategy
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse YDK file: {str(e)}")

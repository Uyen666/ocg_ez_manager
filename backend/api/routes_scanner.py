import asyncio
import json
import time
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import StreamingResponse
from typing import Set, Optional
from ..core.camera_stream import CameraStreamManager
from ..database.models import CardDetectionCandidate

router = APIRouter(prefix="/api/scanner", tags=["Scanner & Video Feed"])

# Global Camera Stream instance
camera_manager = CameraStreamManager()

# Active WebSocket connections & Main Asyncio Loop reference
active_connections: Set[WebSocket] = set()
main_loop: Optional[asyncio.AbstractEventLoop] = None

def set_main_event_loop(loop: asyncio.AbstractEventLoop):
    global main_loop
    main_loop = loop

async def broadcast_ws_json(data: dict):
    for ws in list(active_connections):
        try:
            await ws.send_json(data)
        except Exception:
            active_connections.discard(ws)

def on_card_recognized(candidate: CardDetectionCandidate):
    """Thread-safe callback triggered from OpenCV background capture thread."""
    msg = {
        "type": "CARD_DETECTED",
        "data": candidate.model_dump()
    }
    if main_loop and main_loop.is_running():
        asyncio.run_coroutine_threadsafe(broadcast_ws_json(msg), main_loop)

camera_manager.on_card_recognized_callback = on_card_recognized

def frame_generator():
    """Generates MJPEG stream frames."""
    while True:
        frame_bytes = camera_manager.get_latest_frame_jpeg()
        if frame_bytes:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        time.sleep(0.033)  # ~30 FPS

@router.get("/video_feed")
def get_video_feed():
    """Live MJPEG video feed with real-time HUD polygon markers."""
    return StreamingResponse(
        frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )

@router.post("/trigger_scan", response_model=CardDetectionCandidate)
def trigger_manual_scan():
    """Triggers manual recognition on current frame (Space key)."""
    candidate = camera_manager.trigger_manual_scan()
    if not candidate:
        raise HTTPException(status_code=404, detail="No card recognized in view")
    return candidate

@router.post("/set_mode")
def set_scanner_mode(multi_mode: bool = False, auto_scan: bool = True):
    """Switches between Single-Card / Multi-Card mode and toggles auto-scan."""
    camera_manager.set_multi_mode(multi_mode)
    camera_manager.set_auto_scan(auto_scan)
    return {
        "multi_mode": multi_mode,
        "auto_scan": auto_scan
    }

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time HUD coordinates,
    auto-scan trigger events, and candidate rarity modal popups.
    """
    await websocket.accept()
    active_connections.add(websocket)
    try:
        # Initial greeting & status
        await websocket.send_json({
            "type": "STATUS",
            "data": {
                "running": camera_manager.is_running,
                "multi_mode": camera_manager.multi_mode,
                "auto_scan": camera_manager.auto_scan_enabled
            }
        })
        while True:
            # Handle client incoming messages
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("action") == "TRIGGER_SCAN":
                    candidate = camera_manager.trigger_manual_scan()
                    if candidate:
                        await websocket.send_json({
                            "type": "CARD_DETECTED",
                            "data": candidate.model_dump()
                        })
            except Exception:
                pass
    except WebSocketDisconnect:
        active_connections.discard(websocket)

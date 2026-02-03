from typing import Optional
from fastapi import APIRouter, File, UploadFile, HTTPException, Form

from app.core.tyre_service import (
    detect_damage as detect_damage_service,
    get_task_status
)

router = APIRouter()

# Detect Damage
@router.post("/detect")
async def detect_damage(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
):
    try:
        return await detect_damage_service(
            file=file,
            image_url=image_url
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re:
        raise HTTPException(status_code=500, detail=str(re))


# Status
@router.get("/status/{process_id}")
async def get_status(process_id: str):
    try:
        task = await get_task_status(process_id)
        if not task:
            raise HTTPException(status_code=404, detail="Process ID not found")
        return task
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

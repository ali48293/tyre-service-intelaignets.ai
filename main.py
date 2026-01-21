from typing import Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
import httpx
from fastapi.responses import JSONResponse
import cv2
import numpy as np
import io
import torch
from helpers import (
    load_midas_model,
    compute_depth_map,
    segment_grooves,
    calculate_tread_depth
)
import warnings
warnings.filterwarnings("ignore")

import uuid
from datetime import datetime
import json
from db import init_db, get_db, ImageTask
from s3service import s3_client
from sqlalchemy import select

app = FastAPI()

# Global variables to hold model components
model_components = {}


@app.on_event("startup")
async def startup_event():
    midas, transform, device = load_midas_model("DPT_Large")
    model_components["midas"] = midas
    model_components["transform"] = transform
    model_components["device"] = device
    await init_db()
    print("Model loaded successfully")

@app.post("/detect")
async def detect_damage(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None)
):
    # Validate input: exactly one of image or image_url must be provided
    if (file is None and image_url is None) or (file is not None and image_url is not None):
        raise HTTPException(status_code=400, detail="Provide exactly one of 'file' or 'image_url'")

    try:
        # Generate Process ID
        process_id = str(uuid.uuid4())
        start_time = datetime.utcnow()

        # Read image data
        contents = None
        if file:
            # Validate file type
            if not file.content_type.startswith("image/"):
                raise HTTPException(status_code=400, detail="File provided is not an image.")
            contents = await file.read()
        else:
            # Download image from URL
            try:
                async with httpx.AsyncClient(follow_redirects=True) as client:
                    response = await client.get(image_url, timeout=30.0)
                    response.raise_for_status()
                    contents = response.content
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Failed to download image: {str(e)}")

        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            raise HTTPException(status_code=400, detail="Could not decode image.")

        # Upload Input Image to S3
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        input_image_key = f"tyre_tread/{process_id}/input_image_{timestamp}.jpg"
        await s3_client.upload_file(contents, input_image_key)
        input_image_url = await s3_client.generate_link(input_image_key)

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Get model components
        midas = model_components["midas"]
        transform = model_components["transform"]
        device = model_components["device"]

        # Compute depth map
        depth_map = compute_depth_map(img, midas, transform, device)

        # Segment grooves
        # Using default threshold from script
        groove_mask = segment_grooves(gray, threshold=100)

        # Calculate relative depth in pixels
        tread_depth_pixels = calculate_tread_depth(depth_map, groove_mask)

        if tread_depth_pixels is None:
            # Handle case where detection fails
             return JSONResponse(content={
                "Band": "Unknown",
                "Depth": 0.0,
                "Action": "Detection Failed",
                "process_id": process_id
            })

        # Calculations
        # Calibration from dynamic_torch.py: pixels_per_mm = 220 / 8.2
        pixels_per_mm = 220 / 8.2
        depth_mm = tread_depth_pixels / pixels_per_mm
        
        # Determine Band and Action based on depth_mm
        # Logic adapted from dynamic_torch.py
        if depth_mm >= 6.0:
            band = "Green"
            action = "New"
        elif depth_mm >= 4.5:
            band = "Light Green" # Inferred from "Good" context usually being green/light green
            action = "Good"
        else:
            band = "Red"
            action = "Replace"

        # Format response
        # Round depth to 1 decimal place as in example
        response_data = {
            "Band": band,
            # "Depth": round(depth_mm, 1),
            "Depth": float(round(depth_mm, 1)),
            "Action": action,
            "process_id": process_id
        }

        # Upload Output JSON to S3
        output_json_key = f"tyre_tread/{process_id}/output_{timestamp}.json"
        json_content = json.dumps(response_data).encode('utf-8')
        await s3_client.upload_file(json_content, output_json_key)
        output_json_url = await s3_client.generate_link(output_json_key)

        end_time = datetime.utcnow()

        # Save to DB
        async for session in get_db():
            async with session.begin():
                new_task = ImageTask(
                    process_id=process_id,
                    start_time=start_time,
                    end_time=end_time,
                    input_image_url=input_image_url,
                    output_json_url=output_json_url
                )
                session.add(new_task)

        print(response_data)
        return JSONResponse(content=response_data)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status/{process_id}")
async def get_status(process_id: str):
    try:
        async for session in get_db():
            async with session.begin(): # Optional context manager if just reading, but good practice per db.py usage mostly
                # Using scalar() or execute()
                result = await session.execute(select(ImageTask).where(ImageTask.process_id == process_id))
                task = result.scalars().first()
                
                if not task:
                    raise HTTPException(status_code=404, detail="Process ID not found")
                
                return {
                    "process_id": task.process_id,
                    "start_time": task.start_time,
                    "end_time": task.end_time,
                    "input_image_url": task.input_image_url,
                    "output_json_url": task.output_json_url
                }
    except Exception as e:
        # If it's the 404 raised above, re-raise it
        if isinstance(e, HTTPException):
            raise e
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
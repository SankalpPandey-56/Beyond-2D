import base64
import json
import os
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from ..config import MAX_FILE_SIZE_BYTES
from ..services.mesh_generation import export_glb_bytes, export_obj_bytes, generate_building_scene
from ..services.pipeline import execute_floor_plan_pipeline

router = APIRouter()

ALLOWED_IMAGE_SIGNATURES = (
    b"\x89PNG\r\n\x1a\n",  # PNG
    b"\xff\xd8\xff",       # JPEG
    b"RIFF",               # WEBP (RIFF....WEBP)
    b"BM",                 # BMP
)


def _is_valid_image_bytes(data: bytes) -> bool:
    if not data or len(data) < 12:
        return False
    if data.startswith(b"RIFF") and data[8:12] != b"WEBP":
        return False
    return any(data.startswith(sig) for sig in ALLOWED_IMAGE_SIGNATURES)


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "Beyond-2D Python Backend",
        "version": "2.1.0",
        "stack": ["FastAPI", "OpenCV", "NumPy", "Shapely", "Trimesh"],
    }


@router.get("/api/presets")
async def list_presets():
    """Returns the built-in certified floorplan catalog."""
    cat_path = os.path.join(
        os.path.dirname(__file__), "..", "..", "..", "floorplans", "floorplans_catalog.json"
    )
    if not os.path.exists(cat_path):
        return {"presets": []}
    with open(cat_path, "r", encoding="utf-8") as f:
        return {"presets": json.load(f)}


@router.post("/api/analyze-floorplan")
async def analyze_floorplan(
    request: Request,
    file: Optional[UploadFile] = File(None),
):
    """
    Main architectural analysis endpoint.
    Accepts either multipart/form-data with 'file', or JSON with 'imageBase64'.
    """
    image_bytes = b""
    file_name = "uploaded_floorplan.png"

    if file is not None:
        file_name = file.filename or file_name
        chunks = []
        total_read = 0
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total_read += len(chunk)
            if total_read > MAX_FILE_SIZE_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail=f"Image exceeds maximum allowed size of {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB.",
                )
            chunks.append(chunk)
        image_bytes = b"".join(chunks)
    else:
        try:
            body = await request.json()
            raw_b64 = body.get("imageBase64") or body.get("image") or ""
            file_name = body.get("fileName") or file_name
            if raw_b64:
                clean_b64 = raw_b64.split(",")[-1]
                image_bytes = base64.b64decode(clean_b64, validate=True)
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON or base64 image payload.")

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Missing floor plan image. Provide multipart 'file' or JSON 'imageBase64'.",
        )

    if len(image_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Image exceeds maximum allowed size of {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB.",
        )

    if not _is_valid_image_bytes(image_bytes):
        raise HTTPException(
            status_code=400,
            detail="Unsupported or corrupted image file. Upload a valid PNG, JPG, WEBP, or BMP blueprint.",
        )

    try:
        result = await run_in_threadpool(execute_floor_plan_pipeline, image_bytes, file_name)
        return JSONResponse(content=result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Floor plan pipeline processing error: {str(e)}",
        )


@router.post("/api/export-glb")
async def export_glb(request: Request):
    """Exports a 3D binary model (.glb) from floor plan geometry using Trimesh."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.")

    layout = body.get("layout", body)
    walls = layout.get("walls", [])
    rooms = layout.get("rooms", [])
    dims = layout.get("dimensions", {"width": 10.0, "length": 8.0, "wallHeight": 2.8})

    try:
        scene, _ = await run_in_threadpool(generate_building_scene, walls, rooms, dims)
        glb_data = await run_in_threadpool(export_glb_bytes, scene)
        return Response(
            content=glb_data,
            media_type="model/gltf-binary",
            headers={"Content-Disposition": "attachment; filename=Beyond-2D_House_Model.glb"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"GLB export failed: {str(e)}")


@router.post("/api/export-obj")
async def export_obj(request: Request):
    """Exports a 3D Wavefront model (.obj) from floor plan geometry using Trimesh."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.")

    layout = body.get("layout", body)
    walls = layout.get("walls", [])
    rooms = layout.get("rooms", [])
    dims = layout.get("dimensions", {"width": 10.0, "length": 8.0, "wallHeight": 2.8})

    try:
        scene, _ = await run_in_threadpool(generate_building_scene, walls, rooms, dims)
        obj_data = await run_in_threadpool(export_obj_bytes, scene)
        return Response(
            content=obj_data,
            media_type="text/plain",
            headers={"Content-Disposition": "attachment; filename=Beyond-2D_House_Model.obj"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OBJ export failed: {str(e)}")

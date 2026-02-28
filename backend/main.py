"""FitCheck API — AI-Powered Wardrobe Agent."""

import os
import base64
from io import BytesIO
from typing import Optional

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from PIL import Image
import pillow_heif

# Register HEIF opener with PIL
pillow_heif.register_heif_opener()

from database import (
    init_db, get_db, add_item, get_all_items, delete_item, 
    get_wardrobe_summary, get_old_items, get_profile, update_profile,
    add_user_image, get_user_images, delete_user_image
)
from agents.vision import analyze_clothing_image, analyze_body_type
from agents.search import search_fashion_trends, search_deals, search_resale_price, research_trends_yutori
from agents.weather import get_weather
from agents.orchestrator import recommend_outfit, find_deals_for_wardrobe, analyze_declutter, chat

app = FastAPI(
    title="FitCheck API",
    description="AI-Powered Wardrobe Agent — Your personal fashion stylist",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    """Health check for Render deployment."""
    return {"status": "healthy", "environment": os.getenv("RENDER_SERVICE_NAME", "local")}


# ─── Startup ─────────────────────────────────────────────
@app.on_event("startup")
def on_startup():
    init_db()


# ─── Request Models ──────────────────────────────────────
class RecommendRequest(BaseModel):
    city: str = "San Francisco"
    occasion: str = "casual day out"
    preferences: Optional[str] = ""


class DealsRequest(BaseModel):
    occasion: Optional[str] = ""
    budget: Optional[float] = None


class ChatRequest(BaseModel):
    message: str
    city: Optional[str] = ""


class TrendsRequest(BaseModel):
    query: Optional[str] = None


class ProfileRequest(BaseModel):
    name: Optional[str] = None
    pronouns: Optional[str] = None
    body_type: Optional[str] = None
    personal_style: Optional[str] = None
    sizes: Optional[str] = None
    budget: Optional[str] = None
    gender: Optional[str] = None


# ─── Routes ──────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "name": "FitCheck API",
        "version": "1.0.0",
        "description": "AI-Powered Wardrobe Agent",
        "endpoints": [
            "POST /api/wardrobe/upload",
            "GET /api/wardrobe",
            "DELETE /api/wardrobe/{item_id}",
            "POST /api/recommend",
            "POST /api/trends",
            "POST /api/deals",
            "POST /api/declutter",
            "POST /api/chat",
            "GET /api/weather/{city}",
            "GET /api/profile",
            "POST /api/profile",
            "POST /api/profile/upload_image",
            "POST /api/profile/detect",
            "GET /api/profile/images",
            "DELETE /api/profile/images/{image_id}",
        ],
    }

def process_image_to_jpeg(contents: bytes) -> str:
    """Safely open, resize, and convert any image to JPEG base64."""
    try:
        img = Image.open(BytesIO(contents))
        # Convert to RGB if necessary (e.g. RGBA has transparency, HEIC might have other modes)
        if img.mode != "RGB":
            img = img.convert("RGB")
            
        # Downsize to prevent hitting payload limits and speed up vision model
        img.thumbnail((800, 800))
        
        buffer = BytesIO()
        img.save(buffer, format="JPEG", quality=85)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")
    except Exception as e:
        print(f"Error processing image: {e}")
        # Fallback to just base64 encoding the raw contents
        return base64.b64encode(contents).decode("utf-8")


# ─── User Profile ────────────────────────────────────────

@app.get("/api/profile")
def get_user_profile(db: Session = Depends(get_db)):
    """Get the user's profile."""
    return get_profile(db).to_dict()


@app.post("/api/profile")
def save_user_profile(req: ProfileRequest, db: Session = Depends(get_db)):
    """Update the user's profile."""
    return update_profile(db, req.dict(exclude_unset=True)).to_dict()


@app.post("/api/profile/upload_image")
async def upload_profile_image(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Upload user photos."""
    # We assume single user profile (id=1)
    profile = get_profile(db)
    
    for file in files:
        contents = await file.read()
        image_base64 = process_image_to_jpeg(contents)
        mime_type = "image/jpeg"
        # Save image to database
        add_user_image(db, profile.id, image_base64, mime_type)
    
    return {
        "success": True, 
        "message": f"{len(files)} images uploaded successfully"
    }

@app.post("/api/profile/detect")
async def detect_profile_attributes(db: Session = Depends(get_db)):
    """Run Reka Vision on all uploaded images to detect body type and sizes."""
    profile = get_profile(db)
    
    # Fetch all images for this user
    images = get_user_images(db, profile.id)
    if not images:
        raise HTTPException(status_code=400, detail="No images uploaded to analyze")
        
    image_list = [(img.image_base64, img.mime_type) for img in images]
    
    # Analyze body type and sizes across all pictures
    analysis_result = await analyze_body_type(image_list)
    
    new_body_type = analysis_result.get("body_type")
    new_sizes = analysis_result.get("sizes")
    
    updates = {}
    if new_body_type:
        updates["body_type"] = new_body_type
    if new_sizes:
        updates["sizes"] = new_sizes
        
    if updates:
        profile = update_profile(db, updates)
        
    return {
        "success": True, 
        "body_type": new_body_type, 
        "sizes": new_sizes,
        "profile": profile.to_dict()
    }

@app.get("/api/profile/images")
def list_profile_images(db: Session = Depends(get_db)):
    """List all uploaded profile images for the user."""
    profile = get_profile(db)
    images = get_user_images(db, profile.id)
    return {
        "images": [
            {
                "id": img.id,
                "url": f"data:{img.mime_type};base64,{img.image_base64}"
            }
            for img in images
        ]
    }

@app.delete("/api/profile/images/{image_id}")
def remove_profile_image(image_id: int, db: Session = Depends(get_db)):
    """Delete a user profile image."""
    img = delete_user_image(db, image_id)
    if not img:
        raise HTTPException(status_code=404, detail="Image not found")
    return {"success": True, "message": f"Image {image_id} deleted"}


# ─── Wardrobe Management ────────────────────────────────

@app.post("/api/wardrobe/upload")
async def upload_clothing(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Upload clothing images. Reka Vision extracts metadata automatically."""
    results = []
    
    for file in files:
        contents = await file.read()
        image_base64 = process_image_to_jpeg(contents)
        mime_type = "image/jpeg"

        # Analyze with Reka Vision
        analysis = await analyze_clothing_image(image_base64, mime_type)
        metadata = analysis.get("metadata", {})

        def safe_float(val):
            if val is None: return None
            try:
                if isinstance(val, str):
                    val = val.replace("$", "").replace(",", "").split()[0]
                return float(val)
            except: return None

        # Store in database
        item = add_item(
            db,
            image_url=f"data:image/jpeg;base64,{image_base64}",
            image_base64=image_base64,
            category=metadata.get("category", "unknown"),
            subcategory=metadata.get("subcategory"),
            color=metadata.get("color", "unknown"),
            pattern=metadata.get("pattern"),
            style=metadata.get("style", "casual"),
            season=metadata.get("season", "all-season"),
            formality=metadata.get("formality", "casual"),
            brand=metadata.get("brand"),
            condition=metadata.get("condition", "good"),
            material=metadata.get("material"),
            estimated_value=safe_float(metadata.get("estimated_value")),
            metadata_json=metadata,
        )

        results.append({
            "item": item.to_dict(),
            "analysis": metadata,
            "vision_success": analysis.get("success", False),
        })

    return {
        "success": True,
        "results": results
    }


@app.get("/api/wardrobe")
def list_wardrobe(db: Session = Depends(get_db)):
    """List all wardrobe items."""
    items = get_all_items(db)
    return {
        "count": len(items),
        "items": [item.to_dict() for item in items],
    }


@app.delete("/api/wardrobe/{item_id}")
def remove_item(item_id: int, db: Session = Depends(get_db)):
    """Remove an item from wardrobe."""
    item = delete_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"success": True, "message": f"Item {item_id} removed"}


# ─── Outfit Recommendations ─────────────────────────────

@app.post("/api/recommend")
async def get_recommendation(req: RecommendRequest, db: Session = Depends(get_db)):
    """Get AI outfit recommendations based on wardrobe, weather, and occasion."""
    wardrobe = get_wardrobe_summary(db)
    profile = get_profile(db).to_dict()
    result = await recommend_outfit(
        wardrobe_summary=wardrobe,
        city=req.city,
        occasion=req.occasion,
        preferences=req.preferences,
        user_profile=profile,
    )
    return result


# ─── Fashion Trends ──────────────────────────────────────

@app.post("/api/trends")
async def get_trends(req: TrendsRequest, db: Session = Depends(get_db)):
    """Search for latest fashion trends."""
    profile = get_profile(db).to_dict()
    tavily_results = await search_fashion_trends(req.query, user_profile=profile)
    yutori_results = await research_trends_yutori(req.query or "fashion trends")
    return {
        "tavily": tavily_results,
        "yutori": yutori_results,
    }


# ─── Deals ───────────────────────────────────────────────

@app.post("/api/deals")
async def get_deals(req: DealsRequest, db: Session = Depends(get_db)):
    """Find deals on clothing items the user should buy."""
    wardrobe = get_wardrobe_summary(db)
    profile = get_profile(db).to_dict()
    result = await find_deals_for_wardrobe(
        wardrobe_summary=wardrobe,
        occasion=req.occasion,
        budget=req.budget,
        user_profile=profile,
    )
    return result


# ─── Declutter ───────────────────────────────────────────

@app.post("/api/declutter")
async def declutter(db: Session = Depends(get_db)):
    """Identify items to sell/donate with price suggestions."""
    items = get_all_items(db)
    items_dict = [item.to_dict() for item in items]
    profile = get_profile(db).to_dict()
    result = await analyze_declutter(items_dict, user_profile=profile)
    return result


# ─── Chat ────────────────────────────────────────────────

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest, db: Session = Depends(get_db)):
    """Chat with the FitCheck AI stylist."""
    wardrobe = get_wardrobe_summary(db)
    profile = get_profile(db).to_dict()
    response = await chat(
        user_message=req.message,
        wardrobe_summary=wardrobe,
        city=req.city,
        user_profile=profile,
    )
    return {"response": response}


# ─── Weather ─────────────────────────────────────────────

@app.get("/api/weather/{city}")
async def weather_endpoint(city: str):
    """Get weather data for a city."""
    return await get_weather(city)

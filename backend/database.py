"""PostgreSQL database module for FitCheck wardrobe."""

import os
import json
from datetime import datetime
from sqlalchemy import (
    create_engine, Column, Integer, String, Text, DateTime, Float, Boolean,
    JSON, func, ForeignKey
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./fitcheck.db")

# Handle Render's postgres:// vs postgresql:// prefix
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# SQLite needs check_same_thread: False
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class WardrobeItem(Base):
    __tablename__ = "wardrobe_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    image_url = Column(Text, nullable=True)
    image_base64 = Column(Text, nullable=True)
    category = Column(String(100))  # shirt, pants, jacket, shoes, accessory, etc.
    subcategory = Column(String(100), nullable=True)  # t-shirt, blazer, sneaker, etc.
    color = Column(String(100))
    pattern = Column(String(100), nullable=True)  # solid, striped, plaid, etc.
    style = Column(String(100))  # casual, formal, streetwear, business, etc.
    season = Column(String(100))  # spring, summer, fall, winter, all-season
    formality = Column(String(50))  # casual, smart-casual, business, formal, black-tie
    brand = Column(String(200), nullable=True)
    condition = Column(String(50), default="good")  # new, good, worn, old
    material = Column(String(200), nullable=True)
    estimated_value = Column(Float, nullable=True)
    purchase_date = Column(DateTime, nullable=True)
    date_added = Column(DateTime, default=func.now())
    last_worn = Column(DateTime, nullable=True)
    times_recommended = Column(Integer, default=0)
    is_favorite = Column(Boolean, default=False)
    metadata_json = Column(JSON, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "image_url": self.image_url,
            "category": self.category,
            "subcategory": self.subcategory,
            "color": self.color,
            "pattern": self.pattern,
            "style": self.style,
            "season": self.season,
            "formality": self.formality,
            "brand": self.brand,
            "condition": self.condition,
            "material": self.material,
            "estimated_value": self.estimated_value,
            "date_added": self.date_added.isoformat() if self.date_added else None,
            "last_worn": self.last_worn.isoformat() if self.last_worn else None,
            "times_recommended": self.times_recommended,
            "is_favorite": self.is_favorite,
            "metadata_json": self.metadata_json,
        }

class UserProfile(Base):
    __tablename__ = "user_profile"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), default="User")
    pronouns = Column(String(50), nullable=True)
    body_type = Column(String(100), nullable=True)
    personal_style = Column(String(200), nullable=True)
    sizes = Column(String(200), nullable=True)
    budget = Column(String(100), nullable=True)
    gender = Column(String(50), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "pronouns": self.pronouns,
            "body_type": self.body_type,
            "personal_style": self.personal_style,
            "sizes": self.sizes,
            "budget": self.budget,
            "gender": self.gender,
        }

class UserImage(Base):
    __tablename__ = "user_images"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    profile_id = Column(Integer, ForeignKey("user_profile.id"))
    image_base64 = Column(Text, nullable=False)
    mime_type = Column(String(50), default="image/jpeg")
    date_added = Column(DateTime, default=func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "image_base64": self.image_base64,
            "mime_type": self.mime_type,
            "date_added": self.date_added.isoformat() if self.date_added else None,
        }

def init_db():
    """Create all tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency for FastAPI routes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def add_item(db, **kwargs):
    """Add a wardrobe item."""
    item = WardrobeItem(**kwargs)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_all_items(db):
    """Get all wardrobe items."""
    return db.query(WardrobeItem).order_by(WardrobeItem.date_added.desc()).all()


def get_items_by_category(db, category: str):
    """Get items filtered by category."""
    return db.query(WardrobeItem).filter(WardrobeItem.category == category).all()


def get_items_by_season(db, season: str):
    """Get items for a specific season."""
    return db.query(WardrobeItem).filter(
        (WardrobeItem.season == season) | (WardrobeItem.season == "all-season")
    ).all()


def get_items_by_formality(db, formality: str):
    """Get items filtered by formality level."""
    return db.query(WardrobeItem).filter(WardrobeItem.formality == formality).all()


def get_old_items(db, condition: str = "old"):
    """Get items that are old or worn out — declutter candidates."""
    return db.query(WardrobeItem).filter(
        WardrobeItem.condition.in_(["old", "worn"])
    ).all()


def delete_item(db, item_id: int):
    """Remove an item from wardrobe."""
    item = db.query(WardrobeItem).filter(WardrobeItem.id == item_id).first()
    if item:
        db.delete(item)
        db.commit()
    return item


def get_wardrobe_summary(db):
    """Get a text summary of the wardrobe for LLM context."""
    items = get_all_items(db)
    if not items:
        return "The wardrobe is empty. No clothing items have been added yet."

    summary_lines = [f"Wardrobe contains {len(items)} items:\n"]
    for item in items:
        line = f"- {item.color} {item.category}"
        if item.subcategory:
            line += f" ({item.subcategory})"
        line += f" | Style: {item.style} | Season: {item.season} | Formality: {item.formality}"
        if item.brand:
            line += f" | Brand: {item.brand}"
        line += f" | Condition: {item.condition}"
        summary_lines.append(line)

    return "\n".join(summary_lines)

def get_profile(db):
    """Get the single user profile (creates default if it doesn't exist)."""
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile(name="User")
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile

def update_profile(db, data: dict):
    """Update user profile fields."""
    profile = get_profile(db)
    for key, value in data.items():
        if hasattr(profile, key) and key != "id":
            setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile

def add_user_image(db, profile_id: int, image_base64: str, mime_type: str):
    """Add a photo of the user."""
    img = UserImage(profile_id=profile_id, image_base64=image_base64, mime_type=mime_type)
    db.add(img)
    db.commit()
    db.refresh(img)
    return img

def get_user_images(db, profile_id: int):
    """Get all photos uploaded by the user."""
    return db.query(UserImage).filter(UserImage.profile_id == profile_id).all()

def delete_user_image(db, image_id: int):
    """Delete a specific user photo."""
    img = db.query(UserImage).filter(UserImage.id == image_id).first()
    if img:
        db.delete(img)
        db.commit()
    return img

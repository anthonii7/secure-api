import re
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.item import Item

router = APIRouter(prefix="/items", tags=["items"])

HTML_TAG = re.compile(r"<[^>]*>")  # anything that looks like <tag> or </tag>


# ---------- schemas ----------

class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=1000)
    price: float = Field(gt=0)

    @field_validator("name", "description")
    @classmethod
    def clean_text(cls, v):
        """strip whitespace and remove HTML tags so nobody can save a <script> (stored XSS)"""
        if v is None:
            return v
        cleaned = HTML_TAG.sub("", v).strip()
        if cleaned == "":
            raise ValueError("can't be empty after removing HTML tags")
        return cleaned


class ItemResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    price: float

    model_config = ConfigDict(from_attributes=True)


# ---------- endpoints ----------

@router.get("/", response_model=list[ItemResponse])
def list_items(search: Optional[str] = None, db: Session = Depends(get_db)):
    """
    SQL injection - why this is safe:

    VULNERABLE (never do this) - the user's text gets pasted INTO the SQL command:
        db.execute(text(f"SELECT * FROM items WHERE name LIKE '%{search}%'"))
        search = "'; DROP TABLE items; --"  ->  the DROP TABLE actually runs

    SAFE - the ORM sends the SQL and the value separately (a parameterized query):
        db.query(Item).filter(Item.name.ilike(f"%{search}%"))
        -> SELECT ... WHERE name LIKE ?   with the value sent on its own
    The database treats the value as plain data, so "'; DROP TABLE items; --"
    is just a weird name to search for, never a command.
    """
    query = db.query(Item)
    if search:
        query = query.filter(Item.name.ilike(f"%{search}%"))
    return query.all()


@router.post("/", response_model=ItemResponse, status_code=201)
def create_item(item: ItemCreate, db: Session = Depends(get_db)):
    # item.name and item.description were already cleaned by the validator
    db_item = Item(**item.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

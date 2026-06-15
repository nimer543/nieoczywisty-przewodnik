from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None


class UserBase(BaseModel):
    username: str
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[str] = None

class UserResponse(UserBase):
    id: int
    role: str

    class Config:
        from_attributes = True


class BidCreate(BaseModel):
    amount: float = Field(..., gt=0)

class BidResponse(BaseModel):
    id: int
    auction_id: int
    bidder_id: int
    amount: float
    timestamp: datetime
    bidder_username: Optional[str] = None

    class Config:
        from_attributes = True


class AuctionBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field(..., min_length=1)
    category: str
    starting_price: float = Field(..., ge=0)
    start_date: datetime
    end_date: datetime
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    address: Optional[str] = None

class AuctionCreate(AuctionBase):
    pass

class AuctionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    starting_price: Optional[float] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    crowd_status: Optional[str] = None
    verification_status: Optional[str] = None

class AuctionResponse(AuctionBase):
    id: int
    owner_id: int
    image_filename: Optional[str] = None
    crowd_status: str
    verification_status: str
    last_updated: datetime
    highest_bid: Optional[float] = None
    bids: List[BidResponse] = []
    owner_username: Optional[str] = None

    class Config:
        from_attributes = True


class AuctionModerate(BaseModel):
    verification_status: str = Field(..., pattern="^(approved|rejected|requires_verification)$")

from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class MessageCreate(BaseModel):
    conversation_id: str
    sender: str
    text: str
    is_from_operator: bool = False

class MessageResponse(BaseModel):
    id: int
    conversation_id: str
    sender: str
    text: str
    timestamp: datetime
    is_from_operator: bool
    
    class Config:
        from_attributes = True

class ConversationCreate(BaseModel):
    conversation_id: str
    title: Optional[str] = None

class ConversationResponse(BaseModel):
    id: int
    conversation_id: str
    title: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    last_message: Optional[MessageResponse] = None
    
    class Config:
        from_attributes = True

class WebSocketMessage(BaseModel):
    type: str  # 'message', 'join', 'leave'
    conversation_id: str
    sender: str
    text: Optional[str] = None
    timestamp: Optional[datetime] = None


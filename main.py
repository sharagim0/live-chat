from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from typing import Dict, List
import json
import uuid
from datetime import datetime

from database import get_db, engine, Base
from models import Conversation, Message
from schemas import MessageCreate, MessageResponse, ConversationResponse, WebSocketMessage
from crud import create_conversation, get_conversation, get_conversations, create_message, get_messages

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Live Chat API", version="1.0.0")

# Store active WebSocket connections by conversation_id
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, conversation_id: str):
        await websocket.accept()
        if conversation_id not in self.active_connections:
            self.active_connections[conversation_id] = []
        self.active_connections[conversation_id].append(websocket)

    def disconnect(self, websocket: WebSocket, conversation_id: str):
        if conversation_id in self.active_connections:
            self.active_connections[conversation_id].remove(websocket)
            if not self.active_connections[conversation_id]:
                del self.active_connections[conversation_id]

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast_to_conversation(self, message: str, conversation_id: str):
        if conversation_id in self.active_connections:
            for connection in self.active_connections[conversation_id]:
                try:
                    await connection.send_text(message)
                except:
                    # Remove broken connections
                    self.active_connections[conversation_id].remove(connection)

manager = ConnectionManager()

# WebSocket endpoint
@app.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: str):
    await manager.connect(websocket, conversation_id)
    
    # Ensure conversation exists
    db = next(get_db())
    conversation = get_conversation(db, conversation_id)
    if not conversation:
        # Create conversation if it doesn't exist
        from schemas import ConversationCreate
        conversation = create_conversation(db, ConversationCreate(conversation_id=conversation_id))
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Create message in database
            message_create = MessageCreate(
                conversation_id=conversation_id,
                sender=message_data.get("sender", "user"),
                text=message_data.get("text", ""),
                is_from_operator=message_data.get("is_from_operator", False)
            )
            
            db_message = create_message(db, message_create)
            
            # Prepare message for broadcasting
            broadcast_message = {
                "type": "message",
                "conversation_id": conversation_id,
                "sender": db_message.sender,
                "text": db_message.text,
                "timestamp": db_message.timestamp.isoformat(),
                "is_from_operator": db_message.is_from_operator
            }
            
            # Broadcast to all clients in this conversation
            await manager.broadcast_to_conversation(
                json.dumps(broadcast_message), 
                conversation_id
            )
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, conversation_id)

# REST API endpoints
@app.get("/")
async def root():
    return {"message": "Live Chat API", "version": "1.0.0"}

@app.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations_endpoint(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all conversations with their last message"""
    conversations = get_conversations(db, skip=skip, limit=limit)
    
    # Convert to response models
    result = []
    for conv in conversations:
        last_message = None
        if conv.last_message:
            last_message = MessageResponse(
                id=conv.last_message.id,
                conversation_id=conv.last_message.conversation_id,
                sender=conv.last_message.sender,
                text=conv.last_message.text,
                timestamp=conv.last_message.timestamp,
                is_from_operator=conv.last_message.is_from_operator
            )
        
        result.append(ConversationResponse(
            id=conv.id,
            conversation_id=conv.conversation_id,
            title=conv.title,
            is_active=conv.is_active,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            last_message=last_message
        ))
    
    return result

@app.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages(
    conversation_id: str, 
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    """Get messages for a specific conversation"""
    conversation = get_conversation(db, conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    messages = get_messages(db, conversation_id, skip=skip, limit=limit)
    
    # Convert to response models
    result = []
    for msg in messages:
        result.append(MessageResponse(
            id=msg.id,
            conversation_id=msg.conversation_id,
            sender=msg.sender,
            text=msg.text,
            timestamp=msg.timestamp,
            is_from_operator=msg.is_from_operator
        ))
    
    return result

@app.post("/conversations", response_model=ConversationResponse)
async def create_conversation_endpoint(
    conversation_id: str = None,
    title: str = None,
    db: Session = Depends(get_db)
):
    """Create a new conversation"""
    if not conversation_id:
        conversation_id = str(uuid.uuid4())
    
    from schemas import ConversationCreate
    conversation = create_conversation(db, ConversationCreate(
        conversation_id=conversation_id,
        title=title
    ))
    
    # Convert to response model
    return ConversationResponse(
        id=conversation.id,
        conversation_id=conversation.conversation_id,
        title=conversation.title,
        is_active=conversation.is_active,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        last_message=None
    )

@app.post("/messages", response_model=MessageResponse)
async def create_message_endpoint(message: MessageCreate, db: Session = Depends(get_db)):
    """Create a new message"""
    # Ensure conversation exists
    conversation = get_conversation(db, message.conversation_id)
    if not conversation:
        from schemas import ConversationCreate
        create_conversation(db, ConversationCreate(conversation_id=message.conversation_id))
    
    db_message = create_message(db, message)
    
    # Convert to response model
    return MessageResponse(
        id=db_message.id,
        conversation_id=db_message.conversation_id,
        sender=db_message.sender,
        text=db_message.text,
        timestamp=db_message.timestamp,
        is_from_operator=db_message.is_from_operator
    )

# Serve static files for the widget and dashboard
app.mount("/static", StaticFiles(directory="static"), name="static")

# Widget endpoint
@app.get("/widget", response_class=HTMLResponse)
async def get_widget():
    """Serve the chat widget"""
    with open("static/widget.html", "r") as f:
        return HTMLResponse(content=f.read())

# Operator dashboard
@app.get("/dashboard", response_class=HTMLResponse)
async def get_dashboard():
    """Serve the operator dashboard"""
    with open("static/dashboard.html", "r") as f:
        return HTMLResponse(content=f.read())

# Example page
@app.get("/example", response_class=HTMLResponse)
async def get_example():
    """Serve the example page demonstrating the widget"""
    with open("static/example.html", "r") as f:
        return HTMLResponse(content=f.read())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

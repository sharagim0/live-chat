from sqlalchemy.orm import Session
from sqlalchemy import desc
from models import Conversation, Message
from schemas import MessageCreate, ConversationCreate
from typing import List, Optional
from datetime import datetime

def create_conversation(db: Session, conversation: ConversationCreate):
    """Create a new conversation"""
    db_conversation = Conversation(
        conversation_id=conversation.conversation_id,
        title=conversation.title
    )
    db.add(db_conversation)
    db.commit()
    db.refresh(db_conversation)
    return db_conversation

def get_conversation(db: Session, conversation_id: str):
    """Get conversation by conversation_id"""
    return db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()

def get_conversations(db: Session, skip: int = 0, limit: int = 100):
    """Get all conversations with their last message"""
    conversations = db.query(Conversation).filter(Conversation.is_active == True).offset(skip).limit(limit).all()
    
    # Add last message to each conversation
    for conv in conversations:
        last_msg = db.query(Message).filter(
            Message.conversation_id == conv.conversation_id
        ).order_by(desc(Message.timestamp)).first()
        conv.last_message = last_msg
    
    return conversations

def create_message(db: Session, message: MessageCreate):
    """Create a new message"""
    db_message = Message(
        conversation_id=message.conversation_id,
        sender=message.sender,
        text=message.text,
        is_from_operator=message.is_from_operator
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    return db_message

def get_messages(db: Session, conversation_id: str, skip: int = 0, limit: int = 100):
    """Get messages for a conversation"""
    return db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.timestamp).offset(skip).limit(limit).all()

def get_conversation_messages_count(db: Session, conversation_id: str):
    """Get total message count for a conversation"""
    return db.query(Message).filter(Message.conversation_id == conversation_id).count()


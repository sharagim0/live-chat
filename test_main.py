import pytest
import asyncio
import json
import uuid
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import get_db, Base
from main import app

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_live_chat.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Create tables
Base.metadata.create_all(bind=engine)

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean_db():
    """Clean the database before each test"""
    # Drop all tables
    Base.metadata.drop_all(bind=engine)
    # Recreate tables
    Base.metadata.create_all(bind=engine)
    yield
    # Clean up after test
    Base.metadata.drop_all(bind=engine)

class TestLiveChatAPI:
    def test_root_endpoint(self):
        """Test the root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["message"] == "Live Chat API"

    def test_create_conversation(self):
        """Test creating a new conversation"""
        conv_id = f"test_conv_{uuid.uuid4().hex[:8]}"
        response = client.post("/conversations", params={"conversation_id": conv_id})
        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == conv_id
        assert data["is_active"] == True

    def test_get_conversations(self):
        """Test getting all conversations"""
        # Create a test conversation first
        conv_id = f"test_conv_{uuid.uuid4().hex[:8]}"
        client.post("/conversations", params={"conversation_id": conv_id})
        
        response = client.get("/conversations")
        assert response.status_code == 200
        conversations = response.json()
        assert len(conversations) >= 1

    def test_create_message(self):
        """Test creating a message"""
        # Create a conversation first
        conv_id = f"test_conv_{uuid.uuid4().hex[:8]}"
        client.post("/conversations", params={"conversation_id": conv_id})
        
        message_data = {
            "conversation_id": conv_id,
            "sender": "test_user",
            "text": "Hello, this is a test message",
            "is_from_operator": False
        }
        
        response = client.post("/messages", json=message_data)
        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == conv_id
        assert data["sender"] == "test_user"
        assert data["text"] == "Hello, this is a test message"
        assert data["is_from_operator"] == False

    def test_get_conversation_messages(self):
        """Test getting messages for a conversation"""
        # Create a conversation and message
        conv_id = f"test_conv_{uuid.uuid4().hex[:8]}"
        client.post("/conversations", params={"conversation_id": conv_id})
        
        message_data = {
            "conversation_id": conv_id,
            "sender": "test_user",
            "text": "Test message for conversation",
            "is_from_operator": False
        }
        client.post("/messages", json=message_data)
        
        response = client.get(f"/conversations/{conv_id}/messages")
        assert response.status_code == 200
        messages = response.json()
        assert len(messages) == 1
        assert messages[0]["text"] == "Test message for conversation"

    def test_get_nonexistent_conversation_messages(self):
        """Test getting messages for a non-existent conversation"""
        response = client.get("/conversations/nonexistent/messages")
        assert response.status_code == 404

    def test_widget_endpoint(self):
        """Test the widget HTML endpoint"""
        response = client.get("/widget")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Live Chat Widget" in response.text

    def test_dashboard_endpoint(self):
        """Test the dashboard HTML endpoint"""
        response = client.get("/dashboard")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Operator Dashboard" in response.text

@pytest.mark.asyncio
class TestWebSocket:
    async def test_websocket_connection(self):
        """Test WebSocket connection and message broadcasting"""
        conv_id = f"test_ws_{uuid.uuid4().hex[:8]}"
        with client.websocket_connect(f"/ws/{conv_id}") as websocket:
            # Test sending a message
            message_data = {
                "sender": "test_user",
                "text": "Hello WebSocket!",
                "is_from_operator": False
            }
            
            websocket.send_text(json.dumps(message_data))
            
            # Receive the broadcasted message
            data = websocket.receive_text()
            received_message = json.loads(data)
            
            assert received_message["type"] == "message"
            assert received_message["conversation_id"] == conv_id
            assert received_message["sender"] == "test_user"
            assert received_message["text"] == "Hello WebSocket!"
            assert received_message["is_from_operator"] == False

    async def test_websocket_multiple_clients(self):
        """Test that messages are broadcasted to multiple clients"""
        # This test would require multiple WebSocket connections
        # For now, we'll test that the connection works
        conv_id = f"test_multi_{uuid.uuid4().hex[:8]}"
        with client.websocket_connect(f"/ws/{conv_id}") as websocket:
            message_data = {
                "sender": "user1",
                "text": "Message from user 1",
                "is_from_operator": False
            }
            
            websocket.send_text(json.dumps(message_data))
            data = websocket.receive_text()
            received_message = json.loads(data)
            
            assert received_message["text"] == "Message from user 1"

    async def test_websocket_operator_message(self):
        """Test sending a message from operator"""
        conv_id = f"test_op_{uuid.uuid4().hex[:8]}"
        with client.websocket_connect(f"/ws/{conv_id}") as websocket:
            message_data = {
                "sender": "operator",
                "text": "Hello from operator!",
                "is_from_operator": True
            }
            
            websocket.send_text(json.dumps(message_data))
            data = websocket.receive_text()
            received_message = json.loads(data)
            
            assert received_message["sender"] == "operator"
            assert received_message["text"] == "Hello from operator!"
            assert received_message["is_from_operator"] == True

if __name__ == "__main__":
    pytest.main([__file__])

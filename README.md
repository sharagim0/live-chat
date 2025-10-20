# Live Chat System

A real-time chat system built with FastAPI and WebSockets, featuring a customer widget and operator dashboard.

## Features

- **Real-time messaging** via WebSockets
- **Persistent message storage** in SQLite/PostgreSQL
- **Customer chat widget** for embedding on websites
- **Operator dashboard** for managing conversations
- **REST API** for conversation and message management
- **Responsive design** for mobile and desktop
- **Easy deployment** with ASGI server support

## Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd live-chat

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Setup

```bash
# Create initial migration
alembic revision --autogenerate -m "Initial migration"

# Apply migrations
alembic upgrade head
```

### 3. Run the Application

```bash
# Development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production server
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 4. Access the Application

- **API Documentation**: http://localhost:8000/docs
- **Customer Widget**: http://localhost:8000/widget
- **Operator Dashboard**: http://localhost:8000/dashboard

## API Endpoints

### WebSocket
- `ws://localhost:8000/ws/{conversation_id}` - Real-time chat connection

### REST API
- `GET /` - API status
- `GET /conversations` - List all conversations
- `POST /conversations` - Create new conversation
- `GET /conversations/{conversation_id}/messages` - Get conversation messages
- `POST /messages` - Create new message
- `GET /widget` - Customer chat widget
- `GET /dashboard` - Operator dashboard

## Embedding the Chat Widget

### Basic Integration

Add this script tag to your website:

```html
<script 
    src="http://localhost:8000/widget" 
    data-api-url="ws://localhost:8000"
    data-conversation-id="unique-conversation-id">
</script>
```

### Advanced Integration

For more control, you can load the widget dynamically:

```html
<!DOCTYPE html>
<html>
<head>
    <title>Your Website</title>
</head>
<body>
    <!-- Your website content -->
    
    <script>
        // Load the chat widget
        const script = document.createElement('script');
        script.src = 'http://localhost:8000/widget';
        script.setAttribute('data-api-url', 'ws://localhost:8000');
        script.setAttribute('data-conversation-id', 'user-' + Date.now());
        document.head.appendChild(script);
    </script>
</body>
</html>
```

### Custom Styling

The widget uses CSS custom properties that can be overridden:

```css
:root {
    --chat-primary-color: #2563eb;
    --chat-background: #ffffff;
    --chat-text-color: #1e293b;
    --chat-border-radius: 12px;
}
```

## Configuration

### Environment Variables

Create a `.env` file:

```env
# Database
DATABASE_URL=sqlite:///./live_chat.db
# For PostgreSQL: postgresql://user:password@localhost/live_chat

# Server
HOST=0.0.0.0
PORT=8000
WORKERS=4

# Security (optional)
SECRET_KEY=your-secret-key-here
```

### Database Configuration

#### SQLite (Default)
```python
DATABASE_URL = "sqlite:///./live_chat.db"
```

#### PostgreSQL
```python
DATABASE_URL = "postgresql://user:password@localhost/live_chat"
```

## Deployment

### Using Uvicorn (Recommended)

```bash
# Install production dependencies
pip install uvicorn[standard] gunicorn

# Run with Gunicorn + Uvicorn workers
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Using Hypercorn

```bash
# Install Hypercorn
pip install hypercorn

# Run with Hypercorn
hypercorn main:app --bind 0.0.0.0:8000 --workers 4
```

### Docker Deployment

Create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:

```bash
docker build -t live-chat .
docker run -p 8000:8000 live-chat
```

### Render Deployment

1. Connect your GitHub repository to Render
2. Create a new Web Service
3. Use these settings:
   - **Build Command**: `pip install -r requirements.txt && alembic upgrade head`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Environment**: Python 3.11

4. Add environment variables:
   - `DATABASE_URL`: Your PostgreSQL connection string
   - `HOST`: 0.0.0.0
   - `PORT`: $PORT

### Heroku Deployment

1. Create a `Procfile`:
```
web: uvicorn main:app --host 0.0.0.0 --port $PORT
```

2. Deploy:
```bash
heroku create your-app-name
heroku addons:create heroku-postgresql:hobby-dev
git push heroku main
```

**Note**: Heroku supports WebSockets, but you may need to configure your dyno to handle WebSocket connections properly.

## Testing

Run the test suite:

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest test_main.py -v
```

## Development

### Project Structure

```
live-chat/
├── main.py                 # FastAPI application
├── database.py            # Database configuration
├── models.py              # SQLAlchemy models
├── schemas.py             # Pydantic schemas
├── crud.py                # Database operations
├── test_main.py           # Test suite
├── requirements.txt       # Dependencies
├── alembic.ini           # Alembic configuration
├── alembic/              # Database migrations
├── static/               # Static files
│   ├── widget.html       # Customer chat widget
│   └── dashboard.html    # Operator dashboard
└── README.md
```

### Adding New Features

1. **Database Changes**: Create a new migration
   ```bash
   alembic revision --autogenerate -m "Description of changes"
   alembic upgrade head
   ```

2. **API Endpoints**: Add to `main.py`
3. **Frontend Changes**: Update files in `static/`
4. **Tests**: Add to `test_main.py`

## WebSocket Protocol

### Message Format

```json
{
    "type": "message",
    "conversation_id": "conv_123",
    "sender": "user",
    "text": "Hello, world!",
    "timestamp": "2024-01-01T12:00:00Z",
    "is_from_operator": false
}
```

### Connection Flow

1. Client connects to `ws://host:port/ws/{conversation_id}`
2. Server creates conversation if it doesn't exist
3. Client sends messages in the format above
4. Server broadcasts messages to all connected clients in the conversation
5. Messages are persisted to the database

## Troubleshooting

### Common Issues

1. **WebSocket Connection Failed**
   - Check if the server is running
   - Verify the WebSocket URL format
   - Check firewall settings

2. **Database Connection Error**
   - Verify DATABASE_URL is correct
   - Ensure database server is running
   - Check database permissions

3. **Messages Not Persisting**
   - Check database connection
   - Verify database schema is up to date
   - Check application logs for errors

### Logs

Enable debug logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the API documentation at `/docs`


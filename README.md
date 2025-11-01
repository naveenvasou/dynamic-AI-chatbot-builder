# AI Chatbot Builder with RAG

A dynamic AI-powered chatbot with hybrid RAG (Retrieval-Augmented Generation) that learns from your business website and intelligently collects leads and user preferences.

## Features

- **Gemini 2.5 Flash Lite Integration**: Fast, efficient AI responses
- **Hybrid RAG System**: Combines vector similarity (Chroma) and keyword search (BM25) for accurate context retrieval
- **Intelligent Lead Collection**: Automatically posts lead forms at the right time
- **User Preference Tracking**: Collects and remembers user preferences throughout conversations
- **Dynamic UI Components**: 7 different UI components (buttons, forms, cards, products, galleries, carousels, quick replies)
- **Conversation Memory**: Maintains full conversation history with context awareness
- **Web Scraping**: Automatically scrapes and indexes your business website
- **Structured Output Validation**: Ensures LLM responses match frontend requirements

## Architecture

```
Frontend (React) ← → Backend (FastAPI) ← → Gemini 2.5 Flash Lite
                           ↓
                    Vector DB (Chroma + BM25)
                           ↓
                    SQL Database (SQLite)
```

## Prerequisites

- **Python 3.9+**
- **Node.js 16+** (for frontend)
- **Google Gemini API Key** - Get one at [Google AI Studio](https://makersuite.google.com/app/apikey)

## Quick Start

### 1. Install Backend Dependencies

```bash
cd dynamic-AI-chatbot-builder
pip install -r backend/requirements.txt
```

### 2. Configure Environment Variables

Create a `backend/.env` file:

```bash
cd backend
nano .env  # Or use your preferred editor
```

Add your Gemini API key:

```
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

### 3. Customize Configuration

Edit `backend/config.py` to customize for your business:

```python
# Update these values:
BUSINESS_WEBSITE_URL = "https://yourbusiness.com"
BUSINESS_NAME = "Your Business Name"
LEAD_FORM_FIELDS = ["name", "email", "phone"]  # Customize fields
USER_PREFERENCE_FIELDS = ["product_interest", "budget_range", "timeline"]  # Customize preferences
```

### 4. Scrape Your Website and Build Vector Database

```bash
python backend/scraper.py
```

This will:
- Crawl all pages on your website
- Extract and chunk content
- Build vector database (Chroma)
- Build keyword search index (BM25)
- Save to `data/` directory

**Note**: This may take several minutes depending on your website size.

### 5. Start Backend Server

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 3000
```

Or run directly:

```bash
python backend/main.py
```

Server will be available at `http://localhost:3000`

### 6. Start Frontend

In a separate terminal:

```bash
npm install  # If not already done
npm run dev
```

Frontend will be available at `http://localhost:5173` (or configured Vite port)

## Configuration Guide

### Business Configuration

Edit `backend/config.py`:

```python
# Your website to scrape
BUSINESS_WEBSITE_URL = "https://example.com"

# Your business name (used in system prompt)
BUSINESS_NAME = "Example Business"

# Lead form fields - what information to collect
LEAD_FORM_FIELDS = ["name", "email", "phone"]

# User preferences to collect during conversation
USER_PREFERENCE_FIELDS = ["product_interest", "budget_range", "timeline"]
```

### System Prompt Customization

The `SYSTEM_PROMPT_TEMPLATE` in `config.py` controls how the AI behaves. You can customize:
- Tone and personality
- When to collect leads
- How to handle specific questions
- Business-specific instructions

### Database Configuration

By default, data is stored in:
- `data/chatbot.db` - SQLite database (leads, preferences, chat history)
- `data/chroma_db/` - Vector database
- `data/bm25_index.pkl` - Keyword search index

You can change paths in `config.py`:

```python
DB_PATH = "data/chatbot.db"
CHROMA_PERSIST_DIR = "data/chroma_db"
BM25_INDEX_PATH = "data/bm25_index.pkl"
```

## How It Works

### 1. User Sends Message

Frontend sends POST to `/api/chat`:

```json
{
  "message": "Tell me about your products",
  "sessionId": "uuid-here"
}
```

### 2. Backend Processing

1. **Conversation History**: Retrieves last 10 messages from database
2. **Lead Status Check**: Checks if lead already collected
3. **Preference Check**: Checks which preferences already collected
4. **Hybrid RAG Search**:
   - Vector similarity search (semantic understanding)
   - BM25 keyword search (exact matches)
   - Fuses results using Reciprocal Rank Fusion (RRF)
5. **System Prompt Construction**: Combines all context
6. **Gemini API Call**: Generates structured response
7. **Output Validation**: Ensures response matches frontend schema
8. **Database Storage**: Saves conversation and any collected data

### 3. AI Response

Backend returns:

```json
{
  "message": "Here's information about our products...",
  "components": [
    {
      "type": "card",
      "props": {
        "title": "Product Name",
        "description": "Description",
        "button": {"text": "Learn More", "action": "view_product"}
      }
    }
  ]
}
```

### 4. UI Component Interaction

When user clicks button or submits form:

```json
{
  "action": "submit_lead",
  "data": {"name": "John", "email": "john@example.com", "phone": "555-0123"},
  "sessionId": "uuid-here"
}
```

Backend saves to database and generates contextual response.

## Available UI Components

The AI can use these 7 components:

### 1. Button
```json
{
  "type": "button",
  "props": {
    "text": "Click Me",
    "action": "button_action",
    "variant": "primary"
  }
}
```

### 2. Form
```json
{
  "type": "form",
  "props": {
    "fields": [
      {"name": "name", "label": "Name", "type": "text", "required": true},
      {"name": "email", "label": "Email", "type": "email", "required": true}
    ],
    "submitButton": {"text": "Submit", "action": "submit_lead"}
  }
}
```

### 3. Quick Replies
```json
{
  "type": "quickReplies",
  "props": {
    "options": [
      {"text": "Option 1", "action": "action_1"},
      {"text": "Option 2", "action": "action_2"}
    ]
  }
}
```

### 4. Card
```json
{
  "type": "card",
  "props": {
    "title": "Card Title",
    "description": "Description",
    "imageUrl": "https://example.com/image.jpg",
    "button": {"text": "Learn More", "action": "view_details"}
  }
}
```

### 5. Product
```json
{
  "type": "product",
  "props": {
    "name": "Product Name",
    "price": 99.99,
    "imageUrl": "https://example.com/product.jpg",
    "description": "Product description",
    "buttons": [
      {"text": "Buy Now", "action": "buy_product"},
      {"text": "Details", "action": "view_details"}
    ]
  }
}
```

### 6. Image Gallery
```json
{
  "type": "imageGallery",
  "props": {
    "images": [
      {"url": "https://example.com/img1.jpg", "caption": "Caption 1"},
      {"url": "https://example.com/img2.jpg", "caption": "Caption 2"}
    ]
  }
}
```

### 7. Carousel
```json
{
  "type": "carousel",
  "props": {
    "items": [
      {
        "title": "Item 1",
        "description": "Description",
        "imageUrl": "https://example.com/img1.jpg",
        "button": {"text": "View", "action": "view_item_1"}
      }
    ]
  }
}
```

## Database Schema

### Leads Table
Stores collected lead information:
- `session_id`: Links to chat session
- `name`, `email`, `phone`: Standard fields
- `additional_data`: JSON for custom fields
- `created_at`: Timestamp

### User Preferences Table
Stores user preferences:
- `session_id`: Links to chat session
- `preference_key`: Preference field name
- `preference_value`: User's value
- `created_at`: Timestamp

### Chat History Table
Complete conversation history:
- `session_id`: Links to chat session
- `role`: 'user', 'assistant', or 'component'
- `content`: Text messages
- `components`: JSON array of UI components
- `action`: User action name
- `action_data`: JSON data from actions
- `timestamp`: Message timestamp

## API Reference

### POST /api/chat

Main chat endpoint.

**Request Body:**
```json
{
  "message": "string (optional)",
  "sessionId": "string (required)",
  "action": "string (optional)",
  "data": "object (optional)"
}
```

**Response:**
```json
{
  "message": "string (optional)",
  "components": "array (optional)"
}
```

**Status Codes:**
- `200`: Success
- `400`: Invalid request (missing sessionId, etc.)
- `500`: Internal server error

## Troubleshooting

### Vector Database Empty Warning

**Problem**: "Vector database is empty" warning on startup

**Solution**: Run the scraper to populate the database:
```bash
python backend/scraper.py
```

### Gemini API Key Error

**Problem**: "GEMINI_API_KEY not configured" error

**Solution**:
1. Create `backend/.env` file
2. Add `GEMINI_API_KEY=your_key_here`
3. Restart the server

### Scraper Gets No Content

**Problem**: Scraper completes but no chunks created

**Possible causes**:
1. Website requires JavaScript rendering (use Playwright instead)
2. Website blocks scrapers (check robots.txt)
3. Wrong URL in config.py

**Solution**: Check website is accessible and update `BUSINESS_WEBSITE_URL`

### Database Locked Error

**Problem**: "Database is locked" error

**Solution**:
1. Close other connections to database
2. Restart the server
3. If persists, delete `data/chatbot.db` and restart

### Frontend Can't Connect to Backend

**Problem**: CORS errors or connection refused

**Solution**:
1. Ensure backend is running on port 3000
2. Check `VITE_API_BASE_URL` in frontend `.env`
3. Verify CORS is enabled in `backend/main.py`

## Development Tips

### Testing the API

Use curl to test the endpoint:

```bash
curl -X POST http://localhost:3000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello",
    "sessionId": "test-123"
  }'
```

### Viewing Database Contents

Use sqlite3 to inspect data:

```bash
sqlite3 data/chatbot.db

# View leads
SELECT * FROM leads;

# View chat history
SELECT * FROM chat_history ORDER BY timestamp DESC LIMIT 10;

# View preferences
SELECT * FROM user_preferences;
```

### Re-scraping Website

To update website content:

```bash
# Delete old indexes
rm -rf data/chroma_db data/bm25_index.pkl

# Re-run scraper
python backend/scraper.py
```

### Customizing Token Limit

Edit `backend/config.py`:

```python
MAX_TOKENS = 250  # Increase or decrease as needed
```

Note: Higher token limits = more detailed responses but slower generation.

## Production Deployment

For production, consider:

1. **Security**:
   - Use environment variables for all secrets
   - Enable HTTPS
   - Restrict CORS to specific origins
   - Add rate limiting
   - Validate and sanitize all inputs

2. **Performance**:
   - Use PostgreSQL instead of SQLite
   - Add Redis for caching
   - Scale with multiple workers
   - Use CDN for frontend

3. **Monitoring**:
   - Add logging (structlog, etc.)
   - Track API usage
   - Monitor LLM costs
   - Set up error alerts

4. **Database**:
   - Regular backups
   - Separate read replicas
   - Index optimization

## Project Structure

```
dynamic-AI-chatbot-builder/
├── backend/
│   ├── __init__.py              # Python package marker
│   ├── config.py                # Configuration settings
│   ├── main.py                  # FastAPI server
│   ├── database.py              # SQLite operations
│   ├── llm.py                   # Gemini integration
│   ├── vector_store.py          # Chroma + BM25 hybrid RAG
│   ├── scraper.py               # Web scraping script
│   ├── requirements.txt         # Python dependencies
│   └── .env                     # Environment variables
├── data/
│   ├── chroma_db/               # Chroma vector database
│   ├── bm25_index.pkl           # BM25 keyword index
│   └── chatbot.db               # SQLite database
├── src/                         # React frontend
│   └── ...
└── README.md                    # This file
```

## Credits

Built with:
- FastAPI
- Google Gemini 2.5 Flash Lite
- Chroma Vector Database
- Sentence Transformers
- BM25 (rank-bm25)
- React
- Beautiful Soup

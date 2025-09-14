import sqlite3
import uvicorn
from fastapi import FastAPI, Request, HTTPException, status
from pydantic import BaseModel, constr

# --- Configuration ---
DATABASE_FILE = "chat.db"
# This API key is for demo purposes. In a real application, use a secure method.
API_KEY = "your-secret-api-key"

# --- Pydantic Models for Request Validation ---
class Message(BaseModel):
    sender: constr(strip_whitespace=True, min_length=1)
    recipient: constr(strip_whitespace=True, min_length=1)
    content: constr(max_length=200) # Keep messages short for DNS TXT records

# --- FastAPI App Initialization ---
app = FastAPI()

# --- Database Initialization ---
def init_db():
    """Initializes the database and creates the messages table if it doesn't exist."""
    try:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                recipient TEXT NOT NULL,
                content TEXT NOT NULL,
                is_delivered INTEGER DEFAULT 0,
                created_at TIMESTAMP NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
        print("Database initialized successfully.")
    except sqlite3.Error as e:
        print(f"Database error on initialization: {e}")

# Run DB initialization on startup
@app.on_event("startup")
async def startup_event():
    init_db()

@app.get("/ping")
async def ping():
    return {"status": "pong"}

# --- API Key Authentication Middleware ---
@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    """A simple middleware to check for a valid API key in the headers."""
    if request.url.path == "/send": # Only protect the /send endpoint
        api_key = request.headers.get("X-API-Key")
        if not api_key or api_key != API_KEY:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing API Key"
            )
    response = await call_next(request)
    return response

# --- API Endpoint ---
@app.post("/send")
async def send_message(message: Message):
    """Receives a message and stores it in the database."""
    try:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        created_at = sqlite3.datetime.datetime.now()
        cursor.execute(
            "INSERT INTO messages (sender, recipient, content, created_at, is_delivered) VALUES (?, ?, ?, ?, ?)",
            (message.sender, message.recipient, message.content, created_at, 0)
        )
        conn.commit()
        conn.close()
        return {"status": "Message sent successfully"}
    except sqlite3.Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )

# --- Main entry point to run the server ---
if __name__ == "__main__":
    print(f"Starting API server...")
    # Bind to 0.0.0.0 to make it accessible on the local network
    uvicorn.run(app, host="0.0.0.0", port=8000)


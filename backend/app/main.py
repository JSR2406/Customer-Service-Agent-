import os
import logging
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import json
from typing import List
from pydantic import BaseModel, Field
from app.core.config import settings
from app.services.agent_service import process_user_message

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description="SunStore AI Customer Service Agent API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session storage (use Redis in production)
session_histories: dict[str, list] = {}

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(..., min_length=1)

class ChatResponse(BaseModel):
    reply: str
    intent: str

class InventoryItem(BaseModel):
    item_id: str
    name: str
    description: str
    price: float
    quantity_in_stock: int

class HealthResponse(BaseModel):
    status: str
    agent: str
    store: str
    version: str

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.exception(f"Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )

@app.get("/", response_model=HealthResponse)
async def root():
    return HealthResponse(
        status="online", 
        agent="Sunny", 
        store="SunStore", 
        version="1.0.0"
    )

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

@app.get("/inventory", response_model=List[InventoryItem])
async def get_inventory_endpoint():
    from app.services.inventory_service import get_inventory
    items = get_inventory()
    mapped_items = []
    for item in items:
        mapped_items.append({
            "item_id": item.get("item_id", item.get("name", "")),
            "name": item.get("name", ""),
            "price": item.get("price", 0),
            "quantity_in_stock": item.get("stock", item.get("quantity_in_stock", 0)),
            "description": f"{item.get('brand', '')} - {item.get('category', '')}".strip(" -")
        })
    return mapped_items

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    session_id = request.session_id
    if session_id not in session_histories:
        session_histories[session_id] = []
    
    chat_history = session_histories[session_id]
    
    try:
        response, intent = await process_user_message(request.message, chat_history)
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        raise HTTPException(status_code=500, detail="Failed to process message")
    
    chat_history.append({"role": "user", "content": request.message})
    chat_history.append({"role": "assistant", "content": response})
    
    # Keep only last 10 exchanges (20 messages)
    if len(chat_history) > 20:
        session_histories[session_id] = chat_history[-20:]
    
    return ChatResponse(reply=response, intent=intent)

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    chat_history = []
    
    try:
        while True:
            data = await websocket.receive_text()
            try:
                user_msg = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue
            
            await websocket.send_json({"type": "status", "message": "Thinking..."})
            
            try:
                response, intent = await process_user_message(user_msg['content'], chat_history)
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                await websocket.send_json({"type": "error", "message": str(e)})
                continue
            
            chat_history.append({"role": "user", "content": user_msg['content']})
            chat_history.append({"role": "assistant", "content": response})
            
            if len(chat_history) > 20:
                chat_history = chat_history[-20:]
            
            await websocket.send_json({
                "type": "message",
                "content": response,
                "intent": intent
            })
            
    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except:
            pass
        if websocket.client_state.name != "DISCONNECTED":
            await websocket.close()

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
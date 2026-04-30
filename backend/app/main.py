# VERIFIED_TINYDB_VERSION
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
from pydantic import BaseModel
from app.core.config import settings
from app.services.agent_service import process_user_message

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

session_histories = {}

class ChatRequest(BaseModel):
    message: str
    session_id: str

@app.get("/")
async def root():
    return {"status": "online", "agent": "Sunny", "store": "SunStore", "version": "tiny_db"}

@app.get("/inventory")
async def get_inventory_endpoint():
    from app.services.inventory_service import get_inventory
    items = get_inventory()
    mapped_items = []
    for item in items:
        mapped_items.append({
            "item_id": item.get("id", item.get("name", "")),
            "name": item.get("name", ""),
            "price": item.get("price", 0),
            "quantity_in_stock": item.get("stock", 0),
            "description": f"{item.get('brand', '')} - {item.get('category', '')}"
        })
    return mapped_items

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    session_id = request.session_id
    if session_id not in session_histories:
        session_histories[session_id] = []
        
    chat_history = session_histories[session_id]
    
    response, intent = await process_user_message(request.message, chat_history)
    
    chat_history.append({"role": "user", "content": request.message})
    chat_history.append({"role": "assistant", "content": response})
    
    if len(chat_history) > 10:
        session_histories[session_id] = chat_history[-10:]
        
    return {"reply": response, "intent": intent}

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    chat_history = []
    
    try:
        while True:
            data = await websocket.receive_text()
            user_msg = json.loads(data)
            
            await websocket.send_json({"type": "status", "message": "Thinking..."})
            
            response, intent = await process_user_message(user_msg['content'], chat_history)
            
            chat_history.append({"role": "user", "content": user_msg['content']})
            chat_history.append({"role": "assistant", "content": response})
            
            if len(chat_history) > 10:
                chat_history = chat_history[-10:]
                
            await websocket.send_json({
                "type": "message",
                "content": response,
                "intent": intent
            })
            
    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        await websocket.send_json({"type": "error", "message": str(e)})
        if not websocket.client_state.name == "DISCONNECTED":
            await websocket.close()

if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

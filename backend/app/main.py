import json
import logging
import os
from datetime import UTC, datetime

from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    HTTPException,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field

from app.core.config import settings
from app.services.agent_service import process_user_message
from app.services.auth_service import AuthService, User, get_auth_service
from app.services.monitoring_service import MonitoringService, get_monitoring_service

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
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session storage (use Redis in production)
session_histories: dict[tuple[str, str], list] = {}

security = HTTPBearer(auto_error=False)
security_dep = Depends(security)
auth_dep = Depends(get_auth_service)
monitoring_dep = Depends(get_monitoring_service)

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(..., min_length=1, max_length=128)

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

# Auth models
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class DemoLoginRequest(BaseModel):
    pass

class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)

class AuthResponse(BaseModel):
    user: dict
    session_id: str

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    is_demo: bool

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.exception(f"Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = security_dep,
    session_id: str | None = Cookie(None, alias="session_id"),
    auth_service: AuthService = auth_dep
) -> User:
    """Get current user from bearer token or cookie."""
    token = credentials.credentials if credentials else session_id
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    user = auth_service.get_user_from_session(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return user

async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = security_dep,
    session_id: str | None = Cookie(None, alias="session_id"),
    auth_service: AuthService = auth_dep
) -> User | None:
    """Get current user if authenticated, otherwise None."""
    token = credentials.credentials if credentials else session_id
    if not token:
        return None
    user = auth_service.get_user_from_session(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return user

current_user_dep = Depends(get_current_user)
optional_user_dep = Depends(get_optional_user)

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
    return {"status": "healthy", "timestamp": datetime.now(UTC).isoformat()}

@app.get("/metrics")
async def get_metrics(monitoring: MonitoringService = monitoring_dep):
    return monitoring.get_metrics()

@app.post("/metrics/reset")
async def reset_metrics(monitoring: MonitoringService = monitoring_dep):
    monitoring.reset_metrics()
    return {"message": "Metrics reset successfully"}

# Auth endpoints
@app.post("/auth/register", response_model=AuthResponse)
async def register(request: RegisterRequest, response: Response, auth_service: AuthService = auth_dep):
    # Check if user exists
    if auth_service.get_user_by_email(request.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user = auth_service.create_user(request.name, request.email, request.password)
    session_id = auth_service.create_session(user)
    
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=7 * 24 * 60 * 60
    )
    
    return AuthResponse(
        user={"id": user.id, "name": user.name, "email": user.email, "is_demo": user.is_demo},
        session_id=session_id
    )

@app.post("/auth/login", response_model=AuthResponse)
async def login(request: LoginRequest, response: Response, auth_service: AuthService = auth_dep):
    user = auth_service.authenticate(request.email, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    session_id = auth_service.create_session(user)
    
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=7 * 24 * 60 * 60
    )
    
    return AuthResponse(
        user={"id": user.id, "name": user.name, "email": user.email, "is_demo": user.is_demo},
        session_id=session_id
    )

@app.post("/auth/demo", response_model=AuthResponse)
async def demo_login(response: Response, auth_service: AuthService = auth_dep):
    user = auth_service.create_demo_user()
    session_id = auth_service.create_session(user)
    
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=7 * 24 * 60 * 60
    )
    
    return AuthResponse(
        user={"id": user.id, "name": user.name, "email": user.email, "is_demo": user.is_demo},
        session_id=session_id
    )

@app.post("/auth/logout")
async def logout(response: Response, session_id: str | None = Cookie(None, alias="session_id"), auth_service: AuthService = auth_dep):
    if session_id:
        auth_service.delete_session(session_id)
    response.delete_cookie(key="session_id")
    return {"message": "Logged out successfully"}

@app.get("/auth/me", response_model=UserResponse)
async def get_me(user: User = current_user_dep):
    return UserResponse(id=user.id, name=user.name, email=user.email, is_demo=user.is_demo)

@app.get("/inventory", response_model=list[InventoryItem])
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
async def chat_endpoint(
    request: ChatRequest, 
    user: User | None = optional_user_dep
):
    # Caller-chosen conversation IDs are namespaced by the authenticated user.
    # Guest HTTP chat is stateless; a guessed ID never retrieves another history.
    key = (user.id, request.session_id) if user else None
    chat_history = session_histories.setdefault(key, []) if key else []
    
    try:
        # Add user context to the message if authenticated
        message = request.message
        if user:
            message = f"[User: {user.name}] {request.message}"
        
        response, intent = await process_user_message(message, chat_history)
    except Exception:
        logger.exception("Error processing message")
        raise HTTPException(status_code=500, detail="Failed to process message")
    
    chat_history.append({"role": "user", "content": request.message})
    chat_history.append({"role": "assistant", "content": response})
    
    # Keep only last 10 exchanges (20 messages)
    if key and len(chat_history) > 20:
        session_histories[key] = chat_history[-20:]
    
    return ChatResponse(reply=response, intent=intent)

@app.websocket("/ws/chat")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str | None = Cookie(None, alias="session_id"),
    auth_service: AuthService = auth_dep
):
    # Get user from session if available
    user = None
    if session_id:
        user = auth_service.get_user_from_session(session_id)
        if not user:
            await websocket.close(code=1008)
            return

    await websocket.accept()
    chat_history: list[dict[str, str]] = []
    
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
                if not isinstance(user_msg, dict) or not isinstance(user_msg.get('content'), str) or not 1 <= len(user_msg['content']) <= 2000:
                    await websocket.send_json({"type": "error", "message": "Invalid message"})
                    continue
                message = user_msg['content']
                if user:
                    message = f"[User: {user.name}] {message}"
                
                response, intent = await process_user_message(message, chat_history)
            except Exception:
                logger.exception("WebSocket error")
                await websocket.send_json({"type": "error", "message": "Unable to process message"})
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
    except Exception:
        logger.exception("WebSocket error")
        try:
            await websocket.send_json({"type": "error", "message": "Unable to process message"})
        except RuntimeError:
            logger.warning('WebSocket closed before error response')
        if websocket.client_state.name != "DISCONNECTED":
            await websocket.close()

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
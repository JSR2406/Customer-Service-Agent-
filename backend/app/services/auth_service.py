import os
import hashlib
import secrets
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass, asdict
import json

@dataclass
class User:
    id: str
    name: str
    email: str
    is_demo: bool
    created_at: float
    password_hash: Optional[str] = None

class AuthService:
    def __init__(self):
        self.users: Dict[str, User] = {}
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.demo_users: Dict[str, User] = {}
        
    def hash_password(self, password: str) -> str:
        salt = secrets.token_hex(16)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return f"{salt}:{pwd_hash.hex()}"
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        try:
            salt, pwd_hash = password_hash.split(":")
            new_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
            return new_hash.hex() == pwd_hash
        except:
            return False
    
    def create_user(self, name: str, email: str, password: str, is_demo: bool = False) -> User:
        user_id = f"demo-{int(time.time() * 1000)}" if is_demo else secrets.token_urlsafe(16)
        user = User(
            id=user_id,
            name=name,
            email=email.lower(),
            is_demo=is_demo,
            created_at=time.time(),
            password_hash=self.hash_password(password) if not is_demo else None
        )
        if is_demo:
            self.demo_users[user_id] = user
        else:
            self.users[email.lower()] = user
        return user
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        email = email.lower()
        if email in self.users:
            return self.users[email]
        for user in self.demo_users.values():
            if user.email == email:
                return user
        return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        for user in self.users.values():
            if user.id == user_id:
                return user
        for user in self.demo_users.values():
            if user.id == user_id:
                return user
        return None
    
    def authenticate(self, email: str, password: str) -> Optional[User]:
        user = self.get_user_by_email(email)
        if user and user.password_hash and self.verify_password(password, user.password_hash):
            return user
        return None
    
    def create_session(self, user: User) -> str:
        session_id = secrets.token_urlsafe(32)
        self.sessions[session_id] = {
            "user_id": user.id,
            "created_at": time.time(),
            "expires_at": time.time() + 7 * 24 * 60 * 60  # 7 days
        }
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self.sessions.get(session_id)
        if session and session["expires_at"] > time.time():
            return session
        elif session:
            del self.sessions[session_id]
        return None
    
    def get_user_from_session(self, session_id: str) -> Optional[User]:
        session = self.get_session(session_id)
        if session:
            return self.get_user_by_id(session["user_id"])
        return None
    
    def delete_session(self, session_id: str) -> bool:
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False
    
    def create_demo_user(self) -> User:
        demo_names = ["Alex", "Jordan", "Taylor", "Casey", "Riley", "Morgan", "Quinn", "Avery"]
        import random
        name = random.choice(demo_names)
        email = f"{name.lower()}{random.randint(100,999)}@demo.sunstore.ai"
        return self.create_user(name, email, secrets.token_urlsafe(16), is_demo=True)

auth_service = AuthService()

def get_auth_service() -> AuthService:
    return auth_service
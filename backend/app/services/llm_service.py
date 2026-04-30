import httpx
import json
from app.core.config import settings

async def call_llm(messages: list, stream: bool = False):
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/antigravity/sunstore",
        "X-Title": "SunStore Agent"
    }
    
    payload = {
        "model": settings.MODEL,
        "messages": messages,
        "stream": stream
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        if not stream:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        else:
            # Handle streaming in the WebSocket layer
            return client.stream("POST", url, headers=headers, json=payload)

from collections import deque
from datetime import datetime
import json
import os
import re

class ConversationMemory:
    def __init__(self, max_turns=10, session_id=None):
        self.session_id = session_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.history = deque(maxlen=max_turns * 2)  # user + assistant pairs
        self.context_summary = ""  # compressed summary of older turns
        self.customer_name = None
        self.preferences = {}  # e.g. {"style": "round", "budget": 100}
        self.pending_action = None  # stores incomplete action needing clarification

    def add_turn(self, role: str, content: str):
        self.history.append({"role": role, "content": content, "timestamp": datetime.now().isoformat()})

    def get_messages(self) -> list[dict]:
        return [{"role": msg["role"], "content": msg["content"]} for msg in self.history]

    def get_context_string(self) -> str:
        res = []
        for msg in self.history:
            role_str = "User" if msg["role"] == "user" else "Assistant"
            res.append(f"{role_str}: {msg['content']}")
        return "\n".join(res) + "\n"

    def extract_customer_name(self, text: str):
        pattern = r"(?i)(?:my name is|i am|i'm|call me|customer)\s+([A-Z][a-z]+)"
        match = re.search(pattern, text)
        if match:
            self.customer_name = match.group(1)

    def extract_preferences(self, text: str):
        budget_pattern = r"(?i)(?:under|below|around|budget of)\s*\$?(\d+)"
        budget_match = re.search(budget_pattern, text)
        if budget_match:
            self.preferences["budget"] = int(budget_match.group(1))

        styles = ["aviator", "round", "wayfarer", "classic", "cat-eye", "oversized", "sport", "moon", "clubmaster", "shield"]
        found_styles = []
        for style in styles:
            if re.search(r"(?i)\b" + re.escape(style) + r"\b", text):
                found_styles.append(style)
        if found_styles:
            self.preferences["style"] = found_styles[-1] # take the last mentioned
            
        qty_pattern = r"(?i)(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:pairs|sunglasses|item|items)"
        qty_match = re.search(qty_pattern, text)
        if qty_match:
            val = qty_match.group(1).lower()
            word_to_num = {"one":1, "two":2, "three":3, "four":4, "five":5, "six":6, "seven":7, "eight":8, "nine":9, "ten":10}
            self.preferences["quantity"] = word_to_num.get(val) or (int(val) if val.isdigit() else 1)

    def set_pending_action(self, action: dict):
        self.pending_action = action

    def clear_pending_action(self):
        self.pending_action = None

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "history": list(self.history),
            "context_summary": self.context_summary,
            "customer_name": self.customer_name,
            "preferences": self.preferences,
            "pending_action": self.pending_action
        }

    def save_session(self, filepath="sessions/"):
        os.makedirs(filepath, exist_ok=True)
        with open(os.path.join(filepath, f"{self.session_id}.json"), "w") as f:
            json.dump(self.to_dict(), f, indent=2)

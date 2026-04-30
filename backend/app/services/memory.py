import re
from typing import List, Dict, Optional

class ConversationMemory:
    def __init__(self, max_turns: int = 10):
        self.history: List[Dict[str, str]] = []
        self.max_turns = max_turns
        self.customer_name: Optional[str] = None
        self.preferences: List[str] = []
        self.pending_action: Optional[Dict[str, Any]] = None

    def add_turn(self, role: str, content: str):
        self.history.append({"role": role, "content": content})
        if len(self.history) > self.max_turns * 2:
            self.history = self.history[-self.max_turns * 2:]

    def get_messages(self) -> List[Dict[str, str]]:
        return self.history

    def get_context_string(self) -> str:
        return "\n".join([f"{m['role'].capitalize()}: {m['content']}" for m in self.history])

    def extract_customer_name(self, text: str):
        if self.customer_name: return
        patterns = [
            r"(?i)my name is ([a-z]+)",
            r"(?i)i am ([a-z]+)",
            r"(?i)call me ([a-z]+)",
            r"(?i)this is ([a-z]+)"
        ]
        for p in patterns:
            m = re.search(p, text)
            if m:
                self.customer_name = m.group(1).capitalize()
                break

    def extract_preferences(self, text: str):
        keywords = ["aviator", "round", "classic", "vintage", "sport", "metal", "plastic", "acetate"]
        text_lower = text.lower()
        for kw in keywords:
            if kw in text_lower and kw not in self.preferences:
                self.preferences.append(kw)

    def set_pending_action(self, action: Dict[str, Any]):
        self.pending_action = action

    def clear_pending_action(self):
        self.pending_action = None

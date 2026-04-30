from tinydb import Query
import re
from typing import Optional

INTENT_PATTERNS = {
    "purchase":   [r"\b(buy|purchase|order|get|want)\b"],
    "return":     [r"\b(return|refund|send back|give back)\b"],
    "search":     [r"\b(do you have|show|find|looking for|available|in stock|any)\b"],
    "restock":    [r"\b(restock|replenish|add stock|add inventory)\b"],
    "balance":    [r"\b(balance|account|how much|total spent)\b"],
    "history":    [r"\b(history|transactions|past orders|previous|bought before)\b"],
    "recommend":  [r"\b(recommend|suggest|best|popular|what should|help me choose)\b"],
    "compare":    [r"\b(compare|difference|vs|versus|better)\b"],
    "greeting":   [r"\b(hi|hello|hey|good morning|good evening|howdy)\b"],
    "farewell":   [r"\b(bye|goodbye|thanks|thank you|that.s all|done)\b"],
}

CONFIDENCE_THRESHOLD = 0.6

class DecisionEngine:
    def __init__(self, inventory_tbl, transactions_tbl):
        self.inventory_tbl = inventory_tbl
        self.transactions_tbl = transactions_tbl

    def classify_intent(self, text: str) -> dict:
        text_lower = text.lower()
        all_scores = {}
        for intent, patterns in INTENT_PATTERNS.items():
            score = sum(1 for p in patterns if re.search(p, text_lower))
            all_scores[intent] = score
            
        max_score = max(all_scores.values()) if all_scores else 0
        primary_intent = max(all_scores, key=all_scores.get) if max_score > 0 else "unknown"
        confidence = min(max_score / 2.0, 1.0)
        
        requires_mutation = primary_intent in ["purchase", "return", "restock"]
        
        needs_clarification = False
        missing_fields = []
        
        if requires_mutation and primary_intent in ["purchase", "return"]:
            qty = self.extract_quantity(text)
            items = self.extract_item_names(text, self.inventory_tbl)
            
            if qty is None:
                missing_fields.append("quantity")
            if not items:
                missing_fields.append("item_name")
                
            if missing_fields:
                needs_clarification = True

        return {
          "primary_intent": primary_intent,
          "confidence": confidence,
          "all_scores": all_scores,
          "requires_mutation": requires_mutation,
          "needs_clarification": needs_clarification,
          "missing_fields": missing_fields
        }

    def extract_quantity(self, text: str) -> Optional[int]:
        pattern = r"(?i)(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:pairs|sunglasses|item|items|glasses)"
        match = re.search(pattern, text)
        if match:
            val = match.group(1).lower()
            word_to_num = {"one":1, "two":2, "three":3, "four":4, "five":5, "six":6, "seven":7, "eight":8, "nine":9, "ten":10}
            return word_to_num.get(val) or (int(val) if val.isdigit() else 1)
        match2 = re.search(r"\b(\d+)\b", text)
        if match2:
             return int(match2.group(1))
        return None

    def extract_item_names(self, text: str, inventory_tbl) -> list[str]:
        text_lower = text.lower()
        matched = []
        for doc in inventory_tbl.all():
            name = doc.get("name", "").lower()
            if name and name in text_lower:
                matched.append(doc.get("name"))
        return matched

    def check_stock(self, item_name: str, qty: int) -> dict:
        Item = Query()
        docs = self.inventory_tbl.search(Item.name.matches(f"(?i){re.escape(item_name)}"))
        if not docs:
             return {"found": False, "item": None, "requested_qty": qty, "available_qty": 0, "can_fulfill": False}
        
        item = docs[0]
        avail = item.get("quantity_in_stock", 0)
        return {
          "found": True,
          "item": item,
          "requested_qty": qty,
          "available_qty": avail,
          "can_fulfill": avail >= qty
        }

    def get_recommendations(self, budget=None, style=None, top_n=3) -> list[dict]:
        docs = self.inventory_tbl.all()
        filtered = []
        for doc in docs:
            match_budget = True
            match_style = True
            if budget is not None:
                if doc.get("price", 0) > budget:
                    match_budget = False
            if style is not None:
                desc = doc.get("description", "").lower()
                name = doc.get("name", "").lower()
                style_l = style.lower()
                if style_l not in desc and style_l not in name:
                    match_style = False
            if match_budget and match_style:
                filtered.append(doc)
                
        filtered.sort(key=lambda x: x.get("price", 0))
        return filtered[:top_n]

    def should_escalate(self, text: str) -> bool:
        keywords = ["broken", "damaged", "fraud", "complaint", "manager", "lawsuit", "defective"]
        text_lower = text.lower()
        for kw in keywords:
            if kw in text_lower:
                return True
        return False

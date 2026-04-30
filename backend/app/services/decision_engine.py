import re
from typing import Optional, List, Dict, Any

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

class DecisionEngine:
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
            if qty is None:
                missing_fields.append("quantity")
            # Item extraction usually needs the inventory list, which we'll handle in AIService or clarification
            if "sunglasses" not in text_lower and "pair" not in text_lower and not any(kw in text_lower for kw in ["aviator", "round", "wayfarer"]):
                missing_fields.append("item_name")
                
            if missing_fields:
                needs_clarification = True

        return {
          "primary_intent": primary_intent,
          "confidence": confidence,
          "requires_mutation": requires_mutation,
          "needs_clarification": needs_clarification,
          "missing_fields": missing_fields
        }

    def extract_quantity(self, text: str) -> Optional[int]:
        pattern = r"(?i)(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:pairs|sunglasses|item|items|glasses)?"
        match = re.search(pattern, text)
        if match:
            val = match.group(1).lower()
            word_to_num = {"one":1, "two":2, "three":3, "four":4, "five":5, "six":6, "seven":7, "eight":8, "nine":9, "ten":10}
            return word_to_num.get(val) or (int(val) if val.isdigit() else 1)
        return None

    def should_escalate(self, text: str) -> bool:
        keywords = ["broken", "damaged", "fraud", "complaint", "manager", "lawsuit", "defective"]
        text_lower = text.lower()
        return any(kw in text_lower for kw in keywords)

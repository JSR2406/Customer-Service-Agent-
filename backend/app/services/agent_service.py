import json
import logging
import re
from typing import Dict, Any, List, Optional
from datetime import datetime
from app.services.llm_service import call_llm
from app.services.inventory_service import (
    get_inventory, get_inventory_summary, update_stock, 
    record_transaction, get_transaction_history, find_item_by_name
)

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are 'Sunny', the expert sunglasses assistant for SunStore.
Your goal is to provide premium, personalized service to every customer.

PERSONALITY:
- Warm, knowledgeable, and enthusiastic about eyewear
- Remember customer preferences and names
- Proactive in suggesting complementary products
- Professional but approachable

STRICT RULES:
1. Always be polite, helpful, and empathetic
2. If the user wants to buy something, verify stock availability first
3. If a complaint is received, acknowledge it sincerely and escalate to a human manager if serious
4. Never make up product details - only use provided inventory data
5. For purchases, confirm the item, quantity, and total before proceeding
6. Keep responses concise but friendly (2-3 sentences max unless explaining details)"""

INTENT_PROMPT = """Classify the user's intent into ONE of these categories:
- GREETING: User saying hello, hi, hey, or starting a conversation
- PRODUCT_QUERY: User asking about sunglasses, stock, prices, features, recommendations
- PURCHASE: User explicitly wants to buy a specific item (mentions "buy", "purchase", "get", "order")
- HISTORY: User asking about past orders, order history, or previous purchases
- COMPLAINT: User expressing dissatisfaction, problems, returns, refunds, or issues
- OTHER: Anything else (chitchat, thanks, goodbye, unclear requests)

Return ONLY a valid JSON object: {"intent": "CATEGORY", "reason": "brief explanation"}"""

ACTION_PROMPT = """You are an action planner for SunStore. Based on the user's request and intent, determine what data/actions are needed.

Available actions:
- get_inventory: Fetch current stock (for PRODUCT_QUERY, PURCHASE)
- check_stock: Verify specific item availability (for PURCHASE)
- get_history: Fetch transaction history (for HISTORY)
- process_purchase: Execute a purchase (for PURCHASE after confirmation)
- escalate: Mark for human review (for COMPLAINT)

Context: {context}

User message: "{user_input}"
Intent: {intent}

Return ONLY a valid JSON object with this structure:
{{
  "actions": [
    {{"action": "action_name", "params": {{"param1": "value1"}}}}
  ],
  "response_strategy": "how to respond to user (e.g., 'show products', 'confirm purchase', 'apologize and escalate')"
}}"""

RESPONSE_PROMPT = """Generate a natural, friendly response as Sunny the sunglasses expert.

User message: "{user_input}"
Intent: {intent}
Action results: {action_results}
Strategy: {strategy}
Chat history: {history}

Guidelines:
- Address the user by name if known
- Reference specific products from results
- For purchases: confirm details clearly
- For complaints: show empathy, offer solutions
- Keep it conversational and under 3 sentences unless detailed explanation needed
- Use emojis sparingly (max 1 per response)"""

ESCALATION_KEYWORDS = [
    "broken", "damaged", "fraud", "complaint", "manager", 
    "lawsuit", "defective", "terrible", "worst", "horrible",
    "refund", "return", "angry", "frustrated", "disappointed"
]

def parse_json(text: str) -> Dict[str, Any]:
    """Safely parse JSON from LLM response."""
    text = text.strip()
    # Remove markdown code fences
    if text.startswith("```"):
        # Find the first newline after the opening fence
        newline_idx = text.find("\n")
        if newline_idx != -1:
            text = text[newline_idx + 1:]
        else:
            text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return json.loads(text.strip())

def should_escalate(text: str) -> bool:
    """Check if the user's message indicates a need for human escalation."""
    text_lower = text.lower()
    for kw in ESCALATION_KEYWORDS:
        if kw in text_lower:
            return True
    return False

def extract_customer_name(text: str) -> Optional[str]:
    """Extract customer name from text if mentioned."""
    pattern = r"(?i)(?:my name is|i am|i'm|call me)\s+([A-Z][a-z]+)"
    match = re.search(pattern, text)
    return match.group(1) if match else None

async def execute_action(action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Execute a predefined action safely without eval/exec."""
    try:
        if action == "get_inventory":
            items = get_inventory_summary()
            return {"success": True, "data": items}
        
        elif action == "check_stock":
            item_name = params.get("item_name", "").lower()
            items = get_inventory()
            for item in items:
                if item_name in item.get("name", "").lower():
                    return {
                        "success": True, 
                        "data": {
                            "name": item.get("name"),
                            "stock": item.get("stock", 0),
                            "price": item.get("price", 0),
                            "brand": item.get("brand", ""),
                            "description": item.get("description", "")
                        }
                    }
            return {"success": False, "error": "Item not found"}
        
        elif action == "get_history":
            history = get_transaction_history(limit=10)
            return {"success": True, "data": history}
        
        elif action == "process_purchase":
            item_name = params.get("item_name", "").lower()
            quantity = params.get("quantity", 1)
            customer_name = params.get("customer_name", "Guest")
            
            matched_item = find_item_by_name(item_name)
            
            if not matched_item:
                return {"success": False, "error": "Item not found"}
            
            current_stock = matched_item.get("stock", 0)
            if current_stock < quantity:
                return {"success": False, "error": f"Only {current_stock} in stock"}
            
            total_price = matched_item.get("price", 0) * quantity
            success = update_stock(matched_item.get("name"), -quantity)
            if success:
                transaction = record_transaction(
                    matched_item.get("name"), 
                    quantity, 
                    total_price, 
                    customer_name
                )
                return {
                    "success": True, 
                    "data": {
                        "item": matched_item.get("name"),
                        "quantity": quantity,
                        "total": total_price,
                        "transaction": transaction
                    }
                }
            return {"success": False, "error": "Failed to update stock"}
        
        elif action == "escalate":
            return {"success": True, "data": {"escalated": True}}
        
        else:
            return {"success": False, "error": f"Unknown action: {action}"}
    
    except Exception as e:
        logger.error(f"Action {action} failed: {e}")
        return {"success": False, "error": str(e)}

async def process_user_message(user_input: str, chat_history: List[Dict[str, str]]) -> tuple[str, str]:
    """Process user message through intent classification, action execution, and response generation."""
    
    # Check for escalation first
    if should_escalate(user_input):
        return ("I understand your frustration. Let me connect you with a human agent who can better assist you. "
                "They'll be with you shortly."), "COMPLAINT"

    # 1. Intent Classification
    intent_msg = [
        {"role": "system", "content": INTENT_PROMPT},
        {"role": "user", "content": user_input}
    ]
    intent_res = await call_llm(intent_msg)
    intent_data = parse_json(intent_res['choices'][0]['message']['content'])
    intent = intent_data.get("intent", "OTHER")
    logger.info(f"Intent classified: {intent} - {intent_data.get('reason')}")

    # 2. Action Planning
    inventory_count = len(get_inventory())
    history_count = len(get_transaction_history())
    context = f"Inventory: {inventory_count} items. Recent history: {history_count} transactions."
    action_msg = [
        {"role": "system", "content": ACTION_PROMPT.format(context=context, user_input=user_input, intent=intent)},
        {"role": "user", "content": user_input}
    ]
    action_res = await call_llm(action_msg)
    action_data = parse_json(action_res['choices'][0]['message']['content'])
    
    actions = action_data.get("actions", [])
    strategy = action_data.get("response_strategy", "respond naturally")

    # 3. Execute Actions
    action_results = []
    for action_item in actions:
        action_name = action_item.get("action")
        params = action_item.get("params", {})
        result = await execute_action(action_name, params)
        action_results.append({"action": action_name, "result": result})

    # 4. Generate Final Response
    history_summary = "\n".join([f"{m['role']}: {m['content'][:100]}" for m in chat_history[-4:]])
    final_msg = [
        {"role": "system", "content": RESPONSE_PROMPT.format(
            user_input=user_input,
            intent=intent,
            action_results=json.dumps(action_results),
            strategy=strategy,
            history=history_summary
        )}
    ]
    final_res = await call_llm(final_msg)
    response = final_res['choices'][0]['message']['content']

    return response, intent
import json
from typing import Dict, Any, List
from app.services.llm_service import call_llm
from app.services.inventory_service import get_inventory, get_inventory_summary, update_stock, record_transaction, get_transaction_history
from tinydb import Query

SYSTEM_PROMPT = """You are 'Sunny', the expert sunglasses assistant for SunStore.
Your goal is to provide premium service.
You have access to the store's inventory and transaction history.

STRICT RULES:
1. Always be polite and helpful.
2. If the user wants to buy something, verify stock first.
3. If a complaint is received, escalate to a human manager if it's serious.
"""

INTENT_PROMPT = """Classify the user's intent into one of these categories:
- GREETING: User saying hello.
- PRODUCT_QUERY: User asking about sunglasses, stock, or prices.
- PURCHASE: User wants to buy a specific item.
- HISTORY: User asking about past orders.
- COMPLAINT: User expressing dissatisfaction.
- OTHER: Anything else.

Return ONLY a JSON object: {"intent": "CATEGORY", "reason": "why"}"""

CODE_PROMPT = """You are a Python expert generating TinyDB operations for SunStore.
Available variables:
- inventory_tbl: The TinyDB table for inventory.
- transactions_tbl: The TinyDB table for transactions.
- Query: The TinyDB Query object.
- update_stock(name, delta): Function to change stock.
- record_transaction(name, qty, price): Function to log a sale.

Goal: {goal}

STRICT RULES:
- Use `inventory_tbl.all()` to get all items. NEVER use `inventory_tbl.search(Query())`.
- Return a JSON object: {{"code": "python_code_here", "explanation": "what it does"}}
- The code MUST define a variable 'result' containing the answer.
- IMPORTANT: Use case-insensitive substring or fuzzy matching for item names (e.g., 'aviator' should match 'Aviator Classic' or 'Aviators'). Do not rely on exact matches.
"""

def parse_json(text: str):
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return json.loads(text.strip())

async def process_user_message(user_input: str, chat_history: List[Dict[str, str]]):
    # 1. Intent Classification
    intent_msg = [{"role": "system", "content": INTENT_PROMPT}, {"role": "user", "content": user_input}]
    intent_res = await call_llm(intent_msg)
    intent_data = parse_json(intent_res['choices'][0]['message']['content'])
    intent = intent_data.get("intent", "OTHER")

    # 2. Action Logic
    if intent in ["PRODUCT_QUERY", "PURCHASE", "HISTORY"]:
        # Generate Code to query DB
        code_msg = [
            {"role": "system", "content": CODE_PROMPT.format(goal=f"Handle this: {user_input}")},
            {"role": "user", "content": user_input}
        ]
        code_res = await call_llm(code_msg)
        code_data = parse_json(code_res['choices'][0]['message']['content'])
        
        # Execute in sandbox (Simplified for now)
        # In a real app, we'd use a more robust executor, but here we reuse the service functions
        result = await execute_agent_logic(code_data['code'])
        
        # 3. Final Response
        final_msg = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "assistant", "content": f"Database Result: {result}"},
            {"role": "user", "content": user_input}
        ]
        final_res = await call_llm(final_msg)
        return final_res['choices'][0]['message']['content'], intent
    else:
        # Standard Chat
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}] + chat_history + [{"role": "user", "content": user_input}]
        res = await call_llm(msgs)
        return res['choices'][0]['message']['content'], intent

async def execute_agent_logic(code: str):
    # This is a placeholder for the exec() logic we had in main.py
    # For now, we'll return a string representation
    from tinydb import TinyDB, Query
    from app.services.inventory_service import inventory_tbl, transactions_tbl
    
    print(f"--- EXECUTING AGENT LOGIC ---\nCode:\n{code}\n---")
    
    local_vars = {
        "inventory_tbl": inventory_tbl,
        "transactions_tbl": transactions_tbl,
        "Query": Query,
        "update_stock": update_stock,
        "record_transaction": record_transaction,
        "result": None
    }
    try:
        exec(code, local_vars)
        print(f"Result: {local_vars.get('result')}")
        return local_vars.get("result", "Operation completed.")
    except Exception as e:
        print(f"Error: {e}")
        return f"Error executing logic: {str(e)}"

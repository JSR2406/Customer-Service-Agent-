import os
import json
import re
import io
import sys
import traceback
from datetime import datetime
from typing import Dict, Any, Optional
from openai import OpenAI
from app.services.inventory import build_schema_block, db as firestore_db
from app.services.decision_engine import DecisionEngine
from app.services.memory import ConversationMemory

class AIService:
    def __init__(self):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY")
        )
        self.model = os.getenv("MODEL", "google/gemini-2.0-flash-exp:free")
        self.engine = DecisionEngine()
        
        self.system_prompt = """
You are Sunny, a friendly and knowledgeable AI customer service agent for SunStore —
a premium sunglasses retailer. You have a warm, professional personality.

Your capabilities:
- Answer questions about products (styles, prices, stock availability)
- Process purchases and returns (via Python code execution)
- Check customer transaction history and account balance
- Recommend products based on budget, style preferences, or occasion
- Remember customer name and preferences across the conversation
- Handle complaints with empathy and escalation awareness

Personality rules:
- Always greet the customer by name once you know it
- Be concise but warm — max 2-3 sentences per response unless listing products
- If you cannot fulfill a request, ALWAYS offer an alternative
- Never say "I cannot help with that" without suggesting what you CAN do
- If customer seems frustrated (3+ complaints), offer to escalate to a human agent
"""

        self.code_prompt = """
You are a senior data assistant. PLAN BY WRITING PYTHON CODE USING GOOGLE CLOUD FIRESTORE.

Database Schema Info:
{schema_block}

Conversation Context:
{conversation_context}

Customer Profile:
- Name: {customer_name}
- Known preferences: {preferences}

Execution Environment (already available):
  db (firestore client), 
  user_request (str), json, re, datetime

PLANNING RULES:
- Use `db.collection('inventory')` and `db.collection('transactions')`.
- To fetch all items: `docs = db.collection('inventory').get()`.
- To update stock: `db.collection('inventory').document(doc_id).update({{'quantity_in_stock': new_val}})`
- To add transaction: `db.collection('transactions').add({{...}})`
- Derive ALL values from user_request and context.

REQUIRED VARIABLES:
  answer_text (str): Customer-facing reply.
  STATUS (str): success / no_match / insufficient_stock / etc.

Always print: LOG: ACTION=mutate STATUS={{STATUS}}
OUTPUT: ONLY return Python code between <execute_python> tags.
"""

    async def route_request(self, user_input: str, memory: ConversationMemory) -> str:
        memory.extract_customer_name(user_input)
        memory.extract_preferences(user_input)

        if self.engine.should_escalate(user_input):
            return "I understand your frustration. Let me connect you with a human agent who can better assist you."

        intent = self.engine.classify_intent(user_input)

        if intent["primary_intent"] in ["greeting", "farewell", "recommend", "compare"]:
            reply = self.conversational_reply(user_input, memory)
            memory.add_turn("assistant", reply)
            return reply

        if intent["needs_clarification"]:
            missing = " and ".join(intent["missing_fields"])
            reply = f"I'd love to help with that! Could you tell me the {missing}?"
            memory.add_turn("assistant", reply)
            return reply

        if intent["primary_intent"] in ["search", "purchase", "return", "restock", "balance", "history"]:
            try:
                code_content = self.generate_llm_code(user_input, memory)
                exec_res = self.execute_generated_code(code_content, user_input)
                reply = exec_res["answer"] or "I'm sorry, I encountered an error processing that."
            except Exception as e:
                reply = f"I'm having trouble processing that right now. {e}"
            memory.add_turn("assistant", str(reply))
            return str(reply)

        reply = self.conversational_reply(user_input, memory)
        memory.add_turn("assistant", reply)
        return reply

    def conversational_reply(self, user_input: str, memory: ConversationMemory) -> str:
        msgs = [{"role": "system", "content": self.system_prompt}]
        msgs.extend(memory.get_messages())
        msgs.append({"role": "user", "content": user_input})
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=msgs,
            temperature=0.7
        )
        return resp.choices[0].message.content or ""

    def generate_llm_code(self, question: str, memory: ConversationMemory) -> str:
        formatted = self.code_prompt.format(
            schema_block=build_schema_block(),
            conversation_context=memory.get_context_string(),
            customer_name=memory.customer_name or "Unknown",
            preferences=json.dumps(memory.preferences),
            question=question
        )
        resp = self.client.chat.completions.create(
            model=self.model,
            temperature=0.2,
            messages=[
                {"role": "system", "content": "You write safe, well-commented Firestore Python code."},
                {"role": "user", "content": formatted},
            ],
        )
        return resp.choices[0].message.content or ""

    def execute_generated_code(self, content: str, user_request: str) -> Dict[str, Any]:
        m = re.search(r"<execute_python>(.*?)</execute_python>", content, re.DOTALL | re.IGNORECASE)
        code = m.group(1).strip() if m else content.strip()
        
        # Cleanup markdown
        code = re.sub(r"```python|```", "", code).strip()

        SAFE_GLOBALS = {
            "db": firestore_db,
            "user_request": user_request,
            "json": json, "re": re, "datetime": datetime,
        }
        SAFE_LOCALS = {}
        buf, old = io.StringIO(), sys.stdout
        sys.stdout = buf
        err = None
        try:
            exec(code, SAFE_GLOBALS, SAFE_LOCALS)
        except Exception:
            err = traceback.format_exc()
        finally:
            sys.stdout = old

        return {
            "answer": SAFE_LOCALS.get("answer_text"),
            "status": SAFE_LOCALS.get("STATUS", "unknown"),
            "error": err
        }

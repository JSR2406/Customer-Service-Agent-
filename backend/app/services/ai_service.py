import os
from typing import Any

from openai import OpenAI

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
- Explain that purchases, returns and account history require an approved checkout/support channel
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
            reply = "This legacy assistant cannot access store records. Please use the current product catalog or contact the store."
            memory.add_turn("assistant", reply)
            return reply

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
        raise RuntimeError("Generated code execution is disabled")

    def execute_generated_code(self, content: str, user_request: str) -> dict[str, Any]:
        # Retained only for callers of the old interface. No generated code runs.
        return {"answer": "Generated code execution is disabled", "status": "blocked", "error": None}

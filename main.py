# -*- coding: utf-8 -*-
from __future__ import annotations
import json, re, io, sys, traceback, os, datetime
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from openai import OpenAI
from tinydb import Query
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel
from rich import box
import utils, inv_utils
from memory import ConversationMemory
from decision_engine import DecisionEngine

load_dotenv()
client = OpenAI(
  base_url="https://openrouter.ai/api/v1",
  api_key=os.getenv("OPENROUTER_API_KEY")
)
MODEL = os.getenv("MODEL", "google/gemini-2.0-flash-exp:free")
console = Console()

## SYSTEM PROMPT FOR CONVERSATION
SYSTEM_PROMPT = """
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

Current session context will be injected below each turn.
"""

## CODE-AS-ACTION PROMPT TEMPLATE
CODE_PROMPT = """
You are a senior data assistant. PLAN BY WRITING PYTHON CODE USING TINYDB.

Database Schema:
{schema_block}

Conversation Context (last {n_turns} turns):
{conversation_context}

Customer Profile:
- Name: {customer_name}
- Known preferences: {preferences}
- Pending action: {pending_action}

Execution Environment (already available):
  db, inventory_tbl, transactions_tbl,
  get_current_balance(tbl), next_transaction_id(tbl, prefix="TXN"),
  get_customer_history(tbl, customer_name),
  get_inventory_summary(tbl),
  user_request (str), Query, json, re, datetime

PLANNING RULES:
- Derive ALL values from user_request and conversation context. No hardcoded values.
- Use customer name from context if available and user_request doesn't specify.
- Build TinyDB Query() dynamically. To fetch all items, use `tbl.all()`, NEVER `tbl.search(Query())`.
- For TinyDB update/remove, NEVER pass a string as the second argument. ALWAYS use a Query object (e.g. `tbl.update(fields, Query().item_id == item_id)`).
- IMPORTANT: If using variables inside lambda functions, ensure they are defined in the outer scope first.
- If intent is ambiguous given conversation context, prefer read-only.

TRANSACTION POLICY:
- One transaction row PER ITEM. Never aggregate.
- Validate ALL items' stock before any mutation.
- On return: increase stock, create negative-amount transaction row.
- On purchase: decrease stock, create positive-amount transaction row.
- Sequential balance updates per item.

ACTION POLICY:
- buy/purchase/order → ACTION="mutate", SHOULD_MUTATE=True
- return/refund → ACTION="mutate", SHOULD_MUTATE=True
- restock/add inventory → ACTION="mutate", SHOULD_MUTATE=True
- everything else → ACTION="read", SHOULD_MUTATE=False

REQUIRED VARIABLES:
  answer_text (str): Customer-facing 1-2 sentence reply. REQUIRED always.
  STATUS (str): success / no_match / insufficient_stock / invalid_request / unsupported_intent
  ACTION (str): mutate or read
  SHOULD_MUTATE (bool)

Always print: LOG: ACTION={{ACTION}} STATUS={{STATUS}} SHOULD_MUTATE={{SHOULD_MUTATE}}

EDGE CASES:
- no_match: suggest nearest item by style keyword or price proximity
- insufficient_stock: state available qty and offer partial fulfillment
- invalid_request: state what info is missing (item? quantity?)
- unsupported_intent: suggest nearest store capability

OUTPUT: ONLY return Python code between these tags:
<execute_python>
# your code
</execute_python>

User request: {question}
"""

## FUNCTION: generate_llm_code
def generate_llm_code(
    question: str,
    *,
    inventory_tbl,
    transactions_tbl,
    memory: ConversationMemory,
    model: str = "gpt-4o-mini",
    temperature: float = 0.2,
) -> str:
    schema_block = inv_utils.build_schema_block(inventory_tbl, transactions_tbl)
    formatted = CODE_PROMPT.format(
        schema_block=schema_block,
        conversation_context=memory.get_context_string(),
        n_turns=len(memory.history) // 2,
        customer_name=memory.customer_name or "Unknown",
        preferences=json.dumps(memory.preferences),
        pending_action=json.dumps(memory.pending_action),
        question=question,
    )
    try:
        resp = client.chat.completions.create(
            model=model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": "You write safe, well-commented TinyDB Python code."},
                {"role": "user", "content": formatted},
            ],
        )
        return resp.choices[0].message.content or ""
    except Exception as e:
        raise RuntimeError(f"LLM call failed ({model}): {e}") from e

## FUNCTION: _extract_execute_block
def _extract_execute_block(text: str) -> str:
    if not text:
        raise RuntimeError("Empty content.")
    m = re.search(r"<execute_python>(.*?)</execute_python>", text, re.DOTALL | re.IGNORECASE)
    code = m.group(1).strip() if m else text.strip()
    
    # Remove markdown formatting if the model included it inside or outside the tags
    if code.startswith("```python"):
        code = code[9:]
    elif code.startswith("```"):
        code = code[3:]
    if code.endswith("```"):
        code = code[:-3]
        
    return code.strip()

## FUNCTION: execute_generated_code
def execute_generated_code(
    code_or_content: str,
    *,
    db,
    inventory_tbl,
    transactions_tbl,
    user_request: str = "",
) -> Dict[str, Any]:
    code = _extract_execute_block(code_or_content)
    SAFE_GLOBALS = {
        "Query": Query,
        "get_current_balance": inv_utils.get_current_balance,
        "next_transaction_id": inv_utils.next_transaction_id,
        "get_customer_history": inv_utils.get_customer_history,
        "get_inventory_summary": inv_utils.get_inventory_summary,
        "user_request": user_request,
        "json": json, "re": re, "datetime": datetime,
    }
    SAFE_LOCALS = {"db": db, "inventory_tbl": inventory_tbl, "transactions_tbl": transactions_tbl}
    buf, old = io.StringIO(), sys.stdout
    sys.stdout = buf
    err = None
    try:
        exec(code, SAFE_GLOBALS, SAFE_LOCALS)
    except Exception:
        err = traceback.format_exc()
    finally:
        sys.stdout = old

    if err:
        utils.print_panel(f"[red]Execution Error![/red]\n\n[bold]Code:[/bold]\n{code}\n\n[bold]Error:[/bold]\n{err}", "LLM Debug")
    return {
        "code": code,
        "stdout": buf.getvalue().strip(),
        "error": err,
        "answer": SAFE_LOCALS.get("answer_text") or SAFE_LOCALS.get("answer_rows") or SAFE_LOCALS.get("answer_json"),
        "status": SAFE_LOCALS.get("STATUS", "unknown"),
        "action": SAFE_LOCALS.get("ACTION", "read"),
    }

## FUNCTION: conversational_reply
def conversational_reply(
    user_input: str,
    *,
    memory: ConversationMemory,
    model: str = "gpt-4o-mini",
) -> str:
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    msgs.extend(memory.get_messages())
    msgs.append({"role": "user", "content": user_input})
    resp = client.chat.completions.create(
        model=model,
        messages=msgs,
        temperature=0.7
    )
    return resp.choices[0].message.content or ""

## FUNCTION: route_request
def route_request(
    user_input: str,
    *,
    db,
    inventory_tbl,
    transactions_tbl,
    memory: ConversationMemory,
    engine: DecisionEngine,
    model: str = "gpt-4o-mini",
) -> str:
    memory.extract_customer_name(user_input)
    memory.extract_preferences(user_input)

    if engine.should_escalate(user_input):
        return "I understand your frustration. Let me connect you with a human agent who can better assist you."

    intent = engine.classify_intent(user_input)

    if memory.pending_action:
        memory.pending_action["partial"] += " " + user_input
        full_req = memory.pending_action["partial"]
        full_content = generate_llm_code(full_req, inventory_tbl=inventory_tbl, transactions_tbl=transactions_tbl, memory=memory, model=model)
        exec_res = execute_generated_code(full_content, db=db, inventory_tbl=inventory_tbl, transactions_tbl=transactions_tbl, user_request=full_req)
        reply = exec_res["answer"] or "I'm sorry, something went wrong. Let me try again."
        memory.clear_pending_action()
        memory.add_turn("assistant", str(reply))
        return str(reply)

    if intent["primary_intent"] in ["greeting", "farewell", "recommend", "compare"]:
        reply = conversational_reply(user_input, memory=memory, model=model)
        memory.add_turn("assistant", reply)
        return reply

    if intent["needs_clarification"]:
        missing = " and ".join(intent["missing_fields"])
        memory.set_pending_action({"intent": intent["primary_intent"], "partial": user_input})
        reply = f"I'd love to help with that! Could you tell me the {missing}?"
        memory.add_turn("assistant", reply)
        return reply

    if intent["primary_intent"] in ["search", "purchase", "return", "restock", "balance", "history"]:
        try:
            full_content = generate_llm_code(user_input, inventory_tbl=inventory_tbl, transactions_tbl=transactions_tbl, memory=memory, model=model)
            exec_res = execute_generated_code(full_content, db=db, inventory_tbl=inventory_tbl, transactions_tbl=transactions_tbl, user_request=user_input)
            reply = exec_res["answer"] or "I'm sorry, something went wrong. Let me try again."
            if exec_res["error"]:
                utils.print_status("invalid_request", f"Error: {exec_res['error']}")
        except RuntimeError as e:
            reply = f"I'm having trouble reaching the AI right now. Details: {e}"
        memory.clear_pending_action()
        memory.add_turn("assistant", str(reply))
        return str(reply)

    reply = conversational_reply(user_input, memory=memory, model=model)
    memory.add_turn("assistant", reply)
    return reply

## MAIN CHAT LOOP
def run_chat(model: str = MODEL, reseed: bool = True):
    if reseed:
        db, inventory_tbl, transactions_tbl = inv_utils.seed_db()
    else:
        from tinydb import TinyDB
        db = TinyDB("store.json")
        inventory_tbl = db.table("inventory")
        transactions_tbl = db.table("transactions")

    memory = ConversationMemory(max_turns=10)
    engine = DecisionEngine(inventory_tbl, transactions_tbl)

    console.print(Panel.fit(
        "[bold yellow]** Welcome to SunStore **[/bold yellow]\n"
        "[dim]Your AI-powered sunglasses assistant[/dim]\n\n"
        "[green]Type your message below. Type 'quit' or 'exit' to leave.[/green]",
        border_style="yellow",
        box=box.DOUBLE
    ))

    opening = "Hey there! I'm Sunny, your personal sunglasses assistant at SunStore. How can I help you today?"
    console.print(f"\n[bold cyan]Sunny:[/bold cyan] {opening}\n")
    memory.add_turn("assistant", opening)

    while True:
        try:
            user_input = Prompt.ask("[bold green]You[/bold green]").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if not user_input:
            continue
        if user_input.lower() in ["quit", "exit", "bye", "goodbye"]:
            console.print("\n[bold cyan]Sunny:[/bold cyan] Thanks for visiting SunStore! Have a great day! ☀️\n")
            memory.save_session()
            break

        memory.add_turn("user", user_input)

        with console.status("[dim]Sunny is thinking...[/dim]", spinner="dots"):
            reply = route_request(
                user_input,
                db=db,
                inventory_tbl=inventory_tbl,
                transactions_tbl=transactions_tbl,
                memory=memory,
                engine=engine,
                model=model,
            )

        console.print(f"\n[bold cyan]Sunny:[/bold cyan] ", end="")
        utils.print_typing(reply, delay=0.01)
        utils.print_separator()

if __name__ == "__main__":
    run_chat(model=MODEL, reseed=True)

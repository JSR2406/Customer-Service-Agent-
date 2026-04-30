from tinydb import TinyDB, Query
from datetime import datetime
import os
import json

def create_inventory():
    return [
        {"item_id": "SG001", "name": "Aviator", "description": "classic pilot metal frame", "quantity_in_stock": 23, "price": 80.0},
        {"item_id": "SG002", "name": "Round", "description": "retro circular acetate frame", "quantity_in_stock": 8, "price": 120.0},
        {"item_id": "SG003", "name": "Wayfarer", "description": "bold trapezoidal plastic frame", "quantity_in_stock": 15, "price": 95.0},
        {"item_id": "SG004", "name": "Classic", "description": "minimalist round metal frame", "quantity_in_stock": 10, "price": 60.0},
        {"item_id": "SG005", "name": "Cat-Eye", "description": "vintage upswept angular frame", "quantity_in_stock": 12, "price": 110.0},
        {"item_id": "SG006", "name": "Oversized", "description": "large square glamour frame", "quantity_in_stock": 6, "price": 150.0},
        {"item_id": "SG007", "name": "Sport", "description": "wrap-around athletic frame", "quantity_in_stock": 18, "price": 85.0},
        {"item_id": "SG008", "name": "Moon", "description": "slim oval futuristic frame", "quantity_in_stock": 9, "price": 130.0},
        {"item_id": "SG009", "name": "Clubmaster", "description": "browline half-rim retro frame", "quantity_in_stock": 14, "price": 100.0},
        {"item_id": "SG010", "name": "Shield", "description": "single-lens panoramic sporty frame", "quantity_in_stock": 7, "price": 175.0}
    ]

def create_transactions():
    return [
        {
            "transaction_id": "TXN001",
            "customer_name": "OPENING_BALANCE",
            "transaction_summary": "Opening balance",
            "transaction_amount": 500.0,
            "balance_after_transaction": 500.0,
            "timestamp": datetime.now().isoformat()
        }
    ]

def seed_db():
    if os.path.exists("store.json"):
        os.remove("store.json")
    db = TinyDB("store.json")
    inventory_tbl = db.table("inventory")
    transactions_tbl = db.table("transactions")
    inventory_tbl.truncate()
    transactions_tbl.truncate()
    inventory_tbl.insert_multiple(create_inventory())
    transactions_tbl.insert_multiple(create_transactions())
    return (db, inventory_tbl, transactions_tbl)

def build_schema_block(inventory_tbl, transactions_tbl):
    inv_docs = inventory_tbl.all()[:2]
    txn_docs = transactions_tbl.all()[:2]
    
    schema = "Database Schema:\n"
    schema += "- inventory table fields: item_id (str), name (str), description (str), quantity_in_stock (int), price (float)\n"
    schema += "- transactions table fields: transaction_id (str), customer_name (str), transaction_summary (str), transaction_amount (float), balance_after_transaction (float), timestamp (str)\n\n"
    
    schema += "Sample inventory rows:\n" + json.dumps(inv_docs, indent=2) + "\n\n"
    schema += "Sample transaction rows:\n" + json.dumps(txn_docs, indent=2) + "\n"
    return schema

def get_current_balance(transactions_tbl):
    docs = transactions_tbl.all()
    if not docs:
        return 500.0
    return docs[-1].get("balance_after_transaction", 500.0)

def next_transaction_id(transactions_tbl, prefix="TXN"):
    docs = transactions_tbl.all()
    if not docs:
        return f"{prefix}002"
    
    max_val = 1
    for doc in docs:
        tid = doc.get("transaction_id", "")
        if tid.startswith(prefix):
            try:
                num = int(tid[len(prefix):])
                if num > max_val:
                    max_val = num
            except ValueError:
                pass
    return f"{prefix}{str(max_val + 1).zfill(3)}"

def get_customer_history(transactions_tbl, customer_name: str):
    docs = transactions_tbl.all()
    history = []
    cname_lower = customer_name.lower()
    for doc in docs:
        if doc.get("customer_name", "").lower() == cname_lower and doc.get("customer_name") != "OPENING_BALANCE":
            history.append(doc)
    return history

def get_inventory_summary(inventory_tbl):
    docs = inventory_tbl.all()
    summary = []
    for doc in docs:
        summary.append({"name": doc["name"], "price": doc["price"], "qty": doc["quantity_in_stock"]})
    return summary

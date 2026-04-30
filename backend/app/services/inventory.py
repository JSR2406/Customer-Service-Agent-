from typing import List, Dict, Any, Optional
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore

# Initialize Firebase (assuming default credentials or already initialized)
if not firebase_admin._apps:
    firebase_admin.initialize_app()

db = firestore.client()

def get_inventory_summary() -> List[Dict[str, Any]]:
    docs = db.collection("inventory").stream()
    return [doc.to_dict() for doc in docs]

def get_product(item_id: str) -> Optional[Dict[str, Any]]:
    doc_ref = db.collection("inventory").document(item_id)
    doc = doc_ref.get()
    return doc.to_dict() if doc.exists else None

def update_stock(item_id: str, quantity_change: int) -> bool:
    doc_ref = db.collection("inventory").document(item_id)
    doc = doc_ref.get()
    if not doc.exists:
        return False
    
    data = doc.to_dict()
    new_qty = data.get("quantity_in_stock", 0) + quantity_change
    if new_qty < 0:
        return False
        
    doc_ref.update({"quantity_in_stock": new_qty})
    return True

def add_transaction(customer_name: str, summary: str, amount: float) -> str:
    # Get current balance (simplified: sum of all transactions)
    txns = db.collection("transactions").stream()
    balance = sum(t.to_dict().get("transaction_amount", 0) for t in txns)
    
    txn_id = f"TXN{datetime.now().strftime('%Y%m%d%H%M%S')}"
    new_balance = balance + amount
    
    txn_data = {
        "transaction_id": txn_id,
        "customer_name": customer_name,
        "transaction_summary": summary,
        "transaction_amount": amount,
        "balance_after_transaction": new_balance,
        "timestamp": datetime.now().isoformat()
    }
    
    db.collection("transactions").document(txn_id).set(txn_data)
    return txn_id

def get_customer_history(customer_name: str) -> List[Dict[str, Any]]:
    docs = db.collection("transactions").where("customer_name", "==", customer_name).stream()
    return [doc.to_dict() for doc in docs]

def build_schema_block() -> str:
    inventory = get_inventory_summary()
    schema = "Table: inventory\n"
    if inventory:
        schema += f"Fields: {', '.join(inventory[0].keys())}\n"
    schema += "Table: transactions\n"
    schema += "Fields: transaction_id, customer_name, transaction_summary, transaction_amount, balance_after_transaction, timestamp\n"
    return schema

import logging
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

# Vercel uses a read-only filesystem except for /tmp
if os.environ.get("SUNSTORE_TEST_DB_PATH"):
    DB_PATH = os.environ["SUNSTORE_TEST_DB_PATH"]
elif os.environ.get("VERCEL") == "1":
    DB_PATH = "/tmp/inventory_db.json"
    # Copy from the original file if it doesn't exist in /tmp
    if not os.path.exists(DB_PATH) and os.path.exists("inventory_db.json"):
        import shutil
        shutil.copy("inventory_db.json", DB_PATH)
else:
    DB_PATH = "inventory_db.json"

# Initialize TinyDB for local development
from tinydb.table import Table

inventory_tbl: Table | None = None
transactions_tbl: Table | None = None
try:
    from tinydb import Query, TinyDB
    db_local = TinyDB(DB_PATH)
    inventory_tbl = db_local.table("inventory")
    transactions_tbl = db_local.table("transactions")
except Exception:
    logger.exception("TinyDB initialization failed")
    inventory_tbl = None
    transactions_tbl = None

def get_supabase_client():
    """Get Supabase client if credentials are available."""
    supabase_url = os.environ.get("SUPABASE_URL")
    supabase_key = os.environ.get("SUPABASE_KEY")
    if supabase_url and supabase_key:
        try:
            from supabase import create_client
            return create_client(supabase_url, supabase_key)
        except Exception:
            logger.exception("Supabase init failed")
    return None

def seed_inventory() -> str:
    """Seed initial inventory if empty (only for TinyDB fallback)."""
    if inventory_tbl is None:
        return "TinyDB not available"
    if not inventory_tbl.all():
        items = [
            {"item_id": "SG001", "name": "Aviator", "description": "classic pilot metal frame", "quantity_in_stock": 23, "price": 80.0, "stock": 23},
            {"item_id": "SG002", "name": "Round", "description": "retro circular acetate frame", "quantity_in_stock": 8, "price": 120.0, "stock": 8},
            {"item_id": "SG003", "name": "Wayfarer", "description": "bold trapezoidal plastic frame", "quantity_in_stock": 15, "price": 95.0, "stock": 15},
            {"item_id": "SG004", "name": "Classic", "description": "minimalist round metal frame", "quantity_in_stock": 10, "price": 60.0, "stock": 10},
            {"item_id": "SG005", "name": "Cat-Eye", "description": "vintage upswept angular frame", "quantity_in_stock": 12, "price": 110.0, "stock": 12},
            {"item_id": "SG006", "name": "Oversized", "description": "large square glamour frame", "quantity_in_stock": 6, "price": 150.0, "stock": 6},
            {"item_id": "SG007", "name": "Sport", "description": "wrap-around athletic frame", "quantity_in_stock": 18, "price": 85.0, "stock": 18},
            {"item_id": "SG008", "name": "Moon", "description": "slim oval futuristic frame", "quantity_in_stock": 9, "price": 130.0, "stock": 9},
            {"item_id": "SG009", "name": "Clubmaster", "description": "browline half-rim retro frame", "quantity_in_stock": 14, "price": 100.0, "stock": 14},
            {"item_id": "SG010", "name": "Shield", "description": "single-lens panoramic sporty frame", "quantity_in_stock": 7, "price": 175.0, "stock": 7},
        ]
        inventory_tbl.insert_multiple(items)
        return "Inventory seeded."
    return "Inventory already exists."

def get_inventory() -> list[dict[str, Any]]:
    """Get inventory from Supabase (primary) or TinyDB (fallback)."""
    db = get_supabase_client()
    if db:
        try:
            response = db.table("inventory").select("*").execute()
            items = []
            for item in response.data:
                # Handle potential naming mismatches based on how Supabase is structured
                if "quantity_in_stock" in item and "stock" not in item:
                    item["stock"] = item["quantity_in_stock"]
                items.append(item)
            
            # Sync to TinyDB for local caching
            if inventory_tbl is not None:
                inventory_tbl.truncate()
                inventory_tbl.insert_multiple(items)
            
            return items
        except Exception:
            logger.exception("Supabase get_inventory error")
    
    # Fallback to TinyDB
    if inventory_tbl is not None:
        return [dict(item) for item in inventory_tbl.all()]
    return []

def get_inventory_summary() -> list[dict[str, Any]]:
    """Get simplified inventory summary for display."""
    items = get_inventory()
    return [
        {
            "item_id": item.get("item_id", item.get("name", "")),
            "name": item.get("name", ""),
            "price": item.get("price", 0),
            "quantity_in_stock": item.get("stock", item.get("quantity_in_stock", 0)),
            "description": item.get("description", ""),
            "brand": item.get("brand", ""),
            "category": item.get("category", "")
        } 
        for item in items
    ]

def record_transaction(item_name: str, quantity: int, total_price: float, customer_name: str = "Guest") -> dict[str, Any]:
    """Record a transaction in Supabase (primary) or TinyDB (fallback)."""
    transaction = {
        "item_name": item_name,
        "quantity": quantity,
        "total_price": total_price,
        "customer_name": customer_name,
        "timestamp": datetime.now().isoformat()
    }
    
    db = get_supabase_client()
    if db:
        try:
            db.table("transactions").insert(transaction).execute()
            return transaction
        except Exception:
            logger.exception("Supabase record_transaction error")
    
    # Fallback to TinyDB
    if transactions_tbl is not None:
        transactions_tbl.insert(transaction)
    return transaction

def get_transaction_history(limit: int = 50) -> list[dict[str, Any]]:
    """Get transaction history from Supabase (primary) or TinyDB (fallback)."""
    db = get_supabase_client()
    if db:
        try:
            response = db.table("transactions").select("*").order("timestamp", desc=True).limit(limit).execute()
            return response.data
        except Exception:
            logger.exception("Supabase get_transaction_history error")
    
    # Fallback to TinyDB
    if transactions_tbl is not None:
        return [dict(item) for item in transactions_tbl.all()[-limit:]]
    return []

def update_stock(item_name: str, quantity_change: int) -> bool:
    """Update stock in Supabase (primary) or TinyDB (fallback)."""
    db = get_supabase_client()
    if db:
        try:
            # Query the item first
            response = db.table("inventory").select("*").eq("name", item_name).execute()
            if response.data:
                item_data = response.data[0]
                current_stock = item_data.get('quantity_in_stock') if 'quantity_in_stock' in item_data else item_data.get('stock', 0)
                new_stock = max(0, current_stock + quantity_change)
                
                update_data = {}
                if 'quantity_in_stock' in item_data:
                    update_data['quantity_in_stock'] = new_stock
                else:
                    update_data['stock'] = new_stock
                    
                db.table("inventory").update(update_data).eq("id", item_data.get('id')).execute()
                
                # Sync to TinyDB
                if inventory_tbl is not None:
                    Item = Query()
                    inventory_tbl.update({'stock': new_stock}, Item.name == item_name)
                
                return True
        except Exception:
            logger.exception("Supabase update_stock error")
    
    # Fallback to TinyDB
    if inventory_tbl is not None:
        Item = Query()
        item = inventory_tbl.get(Item.name == item_name)
        if item:
            new_stock = max(0, item.get('stock', 0) + quantity_change)
            inventory_tbl.update({'stock': new_stock}, Item.name == item_name)
            return True
    return False

def find_item_by_name(name_query: str) -> dict[str, Any] | None:
    """Find an item by name with fuzzy matching."""
    items = get_inventory()
    name_lower = name_query.lower().strip()
    
    # Exact match first
    for item in items:
        if item.get("name", "").lower() == name_lower:
            return item
    
    # Partial match
    for item in items:
        if name_lower in item.get("name", "").lower():
            return item
    
    return None

# Initialize on import
seed_inventory()
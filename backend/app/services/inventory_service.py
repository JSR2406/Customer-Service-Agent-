import os
from tinydb import TinyDB, Query
from datetime import datetime
from typing import List, Dict, Any, Optional
from supabase import create_client, Client
import shutil

# Vercel uses a read-only filesystem except for /tmp
if os.environ.get("VERCEL") == "1":
    DB_PATH = "/tmp/inventory_db.json"
    # Copy from the original file if it doesn't exist in /tmp
    if not os.path.exists(DB_PATH) and os.path.exists("inventory_db.json"):
        shutil.copy("inventory_db.json", DB_PATH)
else:
    DB_PATH = "inventory_db.json"
    
db_local = TinyDB(DB_PATH)
inventory_tbl = db_local.table("inventory")
transactions_tbl = db_local.table("transactions")

def get_supabase_client() -> Optional[Client]:
    supabase_url = os.environ.get("SUPABASE_URL")
    supabase_key = os.environ.get("SUPABASE_KEY")
    if supabase_url and supabase_key:
        try:
            return create_client(supabase_url, supabase_key)
        except Exception as e:
            print(f"Supabase init failed: {e}")
    return None

def seed_inventory():
    """Seed initial inventory if empty (only for TinyDB fallback)."""
    if not inventory_tbl.all():
        items = [
            {"name": "Aviator Classic", "brand": "Ray-Ban", "price": 160, "stock": 15, "category": "Classic"},
            {"name": "Wayfarer", "brand": "Ray-Ban", "price": 150, "stock": 10, "category": "Classic"},
            {"name": "Clubmaster", "brand": "Ray-Ban", "price": 170, "stock": 8, "category": "Retro"},
            {"name": "Frogskins", "brand": "Oakley", "price": 140, "stock": 20, "category": "Sport"},
            {"name": "Holbrook", "brand": "Oakley", "price": 180, "stock": 12, "category": "Sport"},
            {"name": "Cat Eye", "brand": "Prada", "price": 350, "stock": 5, "category": "Luxury"},
            {"name": "Round Metal", "brand": "Ray-Ban", "price": 165, "stock": 7, "category": "Modern"},
        ]
        inventory_tbl.insert_multiple(items)
        return "Inventory seeded."
    return "Inventory already exists."

def get_inventory() -> List[Dict[str, Any]]:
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
            
            # Sync to TinyDB
            inventory_tbl.truncate()
            inventory_tbl.insert_multiple(items)
            
            return items
        except Exception as e:
            print(f"Supabase get_inventory error: {e}")
    return inventory_tbl.all()


def get_inventory_summary() -> List[Dict[str, Any]]:
    items = get_inventory()
    return [{"name": item.get('name'), "brand": item.get('brand'), "price": item.get('price'), "stock": item.get('stock')} for item in items]

def record_transaction(item_name: str, quantity: int, total_price: float, customer_name: str = "Guest"):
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
        except Exception as e:
            print(f"Supabase record_transaction error: {e}")
            
    transactions_tbl.insert(transaction)
    return transaction

def get_transaction_history() -> List[Dict[str, Any]]:
    db = get_supabase_client()
    if db:
        try:
            response = db.table("transactions").select("*").order("timestamp", desc=True).execute()
            return response.data
        except Exception as e:
            print(f"Supabase get_transaction_history error: {e}")
    return transactions_tbl.all()

def update_stock(item_name: str, quantity_change: int):
    db = get_supabase_client()
    if db:
        try:
            # Query the item first
            response = db.table("inventory").select("*").eq("name", item_name).execute()
            if response.data:
                item_data = response.data[0]
                current_stock = item_data.get('quantity_in_stock') if 'quantity_in_stock' in item_data else item_data.get('stock', 0)
                new_stock = current_stock + quantity_change
                
                update_data = {}
                if 'quantity_in_stock' in item_data:
                    update_data['quantity_in_stock'] = max(0, new_stock)
                else:
                    update_data['stock'] = max(0, new_stock)
                    
                db.table("inventory").update(update_data).eq("id", item_data.get('id')).execute()
                return True
        except Exception as e:
            print(f"Supabase update_stock error: {e}")
            
    # Fallback to TinyDB
    Item = Query()
    item = inventory_tbl.get(Item.name == item_name)
    if item:
        new_stock = item['stock'] + quantity_change
        inventory_tbl.update({'stock': max(0, new_stock)}, Item.name == item_name)
        return True
    return False

# Initialize TinyDB
seed_inventory()

import json
import firebase_admin
from firebase_admin import credentials, firestore

# Initialize Firebase
# This assumes you have the GOOGLE_APPLICATION_CREDENTIALS set or are running in a GCP environment
if not firebase_admin._apps:
    firebase_admin.initialize_app()

db = firestore.client()

def seed_data():
    try:
        with open('store.json', 'r') as f:
            data = json.load(f)
        
        # Seed Inventory
        inventory = data.get("inventory", {})
        print(f"Seeding {len(inventory)} items to inventory...")
        for key, item in inventory.items():
            # Use item_id as document ID for consistency
            db.collection("inventory").document(item["item_id"]).set(item)
            print(f"  - Seeded {item['name']} ({item['item_id']})")

        # Seed Transactions
        transactions = data.get("transactions", {})
        print(f"Seeding {len(transactions)} transactions...")
        for key, txn in transactions.items():
            db.collection("transactions").document(txn["transaction_id"]).set(txn)
            print(f"  - Seeded Transaction {txn['transaction_id']}")

        print("\nSuccessfully seeded SunStore data to Firestore! ☀️")
    except FileNotFoundError:
        print("Error: store.json not found.")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    seed_data()

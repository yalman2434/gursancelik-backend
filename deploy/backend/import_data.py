import asyncio
import os
import json
from motor.motor_asyncio import AsyncIOMotorClient

async def import_data():
    mongo_url = os.environ.get('MONGO_URL', os.environ.get('MONGODB_URL', ''))
    db_name = os.environ.get('DB_NAME', 'gursancelik')
    
    if not mongo_url:
        print("MONGO_URL not set!")
        return
    
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    # Load data
    with open('database_export.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Import categories
    if data.get('categories'):
        await db.categories.delete_many({})
        await db.categories.insert_many(data['categories'])
        print(f"Imported {len(data['categories'])} categories")
    
    # Import products
    if data.get('products'):
        await db.products.delete_many({})
        await db.products.insert_many(data['products'])
        print(f"Imported {len(data['products'])} products")
    
    # Import admin users
    if data.get('admin_users'):
        await db.admin_users.delete_many({})
        await db.admin_users.insert_many(data['admin_users'])
        print(f"Imported {len(data['admin_users'])} admin users")
    
    print("Import complete!")
    client.close()

if __name__ == "__main__":
    asyncio.run(import_data())

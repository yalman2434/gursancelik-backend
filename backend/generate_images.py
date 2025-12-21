#!/usr/bin/env python3
"""
AI Image Generator for Product Categories
Generates professional images for each category using OpenAI gpt-image-1
"""

import os
import asyncio
import base64
from pathlib import Path
from openai import OpenAI
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Setup
EMERGENT_KEY = "sk-emergent-7F388B4Fb28D308793"
STATIC_DIR = ROOT_DIR / "static" / "images"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

# MongoDB
mongo_url = os.environ['MONGO_URL']
db_name = os.environ['DB_NAME']

# OpenAI Client with Emergent key
client = OpenAI(
    api_key=EMERGENT_KEY,
    base_url="https://api.emergentagi.com/v1"
)

# Category prompts for image generation
CATEGORY_PROMPTS = {
    "celik-dolap": {
        "prompt": "Professional product photo of a modern steel cabinet locker, metallic gray color, industrial design, clean white background, studio lighting, high quality commercial photography, 4 door steel locker cabinet",
        "count": 2
    },
    "soyunma-dolabi": {
        "prompt": "Professional product photo of a modern changing room locker, steel gym locker with multiple compartments, metallic silver finish, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "demir-dolap": {
        "prompt": "Professional product photo of an iron storage cabinet, heavy duty metal cabinet, industrial gray color, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "dosya-dolabi": {
        "prompt": "Professional product photo of a steel filing cabinet, office file cabinet with drawers, metallic finish, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "malzeme-dolabi": {
        "prompt": "Professional product photo of a steel material storage cabinet, industrial tool cabinet with shelves, gray metallic color, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "celik-dolap-aksesuarlari": {
        "prompt": "Professional product photo of steel cabinet accessories, locker shelves and hooks, metal cabinet parts, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    }
}

async def generate_image(prompt: str, filename: str) -> str:
    """Generate image using OpenAI gpt-image-1"""
    try:
        print(f"Generating image: {filename}")
        
        response = client.images.generate(
            model="gpt-image-1",
            prompt=prompt,
            n=1,
            size="1024x1024",
            quality="medium"
        )
        
        # Get image data
        image_data = response.data[0]
        
        # Save image
        filepath = STATIC_DIR / filename
        
        if hasattr(image_data, 'b64_json') and image_data.b64_json:
            # Base64 encoded image
            image_bytes = base64.b64decode(image_data.b64_json)
            with open(filepath, 'wb') as f:
                f.write(image_bytes)
        elif hasattr(image_data, 'url') and image_data.url:
            # URL - download it
            import httpx
            async with httpx.AsyncClient() as http_client:
                response = await http_client.get(image_data.url)
                with open(filepath, 'wb') as f:
                    f.write(response.content)
        
        print(f"✓ Saved: {filepath}")
        return f"/static/images/{filename}"
        
    except Exception as e:
        print(f"✗ Error generating {filename}: {e}")
        return None

async def update_products_with_images():
    """Generate images and update products in database"""
    
    # Connect to MongoDB
    mongo_client = AsyncIOMotorClient(mongo_url)
    db = mongo_client[db_name]
    
    try:
        # Get all categories
        categories = await db.categories.find({}, {"_id": 0}).to_list(100)
        print(f"Found {len(categories)} categories")
        
        for cat in categories:
            cat_slug = cat['slug']
            cat_id = cat['id']
            cat_name = cat['name']
            
            if cat_slug not in CATEGORY_PROMPTS:
                print(f"Skipping unknown category: {cat_slug}")
                continue
            
            config = CATEGORY_PROMPTS[cat_slug]
            prompt = config['prompt']
            count = config['count']
            
            print(f"\n{'='*50}")
            print(f"Category: {cat_name} ({cat_slug})")
            print(f"Generating {count} images...")
            
            # Generate images for this category
            generated_images = []
            for i in range(count):
                filename = f"{cat_slug}_{i+1}.png"
                image_path = await generate_image(prompt, filename)
                if image_path:
                    generated_images.append(image_path)
            
            if not generated_images:
                print(f"No images generated for {cat_name}")
                continue
            
            # Update products with these images (round-robin)
            products = await db.products.find({"category_id": cat_id}, {"_id": 0}).to_list(500)
            print(f"Updating {len(products)} products...")
            
            for idx, product in enumerate(products):
                # Assign image in round-robin fashion
                image_path = generated_images[idx % len(generated_images)]
                
                await db.products.update_one(
                    {"id": product['id']},
                    {"$set": {"local_image": image_path}}
                )
            
            print(f"✓ Updated {len(products)} products in {cat_name}")
        
        print(f"\n{'='*50}")
        print("Image generation complete!")
        
        # Final count
        total_with_images = await db.products.count_documents({"local_image": {"$ne": None}})
        print(f"Total products with images: {total_with_images}")
        
    finally:
        mongo_client.close()

if __name__ == "__main__":
    asyncio.run(update_products_with_images())

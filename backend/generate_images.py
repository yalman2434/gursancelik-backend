#!/usr/bin/env python3
"""
AI Image Generator for Product Categories
Uses emergentintegrations with Emergent LLM key
"""

import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from emergentintegrations.llm.openai.image_generation import OpenAIImageGeneration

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

# Category prompts for image generation
CATEGORY_PROMPTS = {
    "celik-dolap": {
        "prompt": "Professional product photo of a modern 4-door steel cabinet locker for factories, metallic gray color, industrial design, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "soyunma-dolabi": {
        "prompt": "Professional product photo of a modern changing room locker with multiple compartments, steel gym locker, metallic silver finish, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "demir-dolap": {
        "prompt": "Professional product photo of a heavy duty iron storage cabinet, industrial metal cabinet with doors, gray color, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "dosya-dolabi": {
        "prompt": "Professional product photo of a steel filing cabinet with multiple drawers for office use, metallic finish, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "malzeme-dolabi": {
        "prompt": "Professional product photo of a steel material storage cabinet with shelves, industrial tool cabinet, gray metallic color, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    },
    "celik-dolap-aksesuarlari": {
        "prompt": "Professional product photo of steel cabinet accessories including shelves hooks and hangers, metal locker parts, clean white background, studio lighting, high quality commercial photography",
        "count": 2
    }
}

async def generate_category_image(generator: OpenAIImageGeneration, prompt: str, filename: str) -> str:
    """Generate image using emergent integrations"""
    try:
        print(f"  Generating: {filename}")
        
        images = await generator.generate_images(
            prompt=prompt,
            model="gpt-image-1",
            number_of_images=1,
            quality="low"
        )
        
        if images and len(images) > 0:
            filepath = STATIC_DIR / filename
            with open(filepath, 'wb') as f:
                f.write(images[0])
            print(f"  ✓ Saved: {filepath} ({len(images[0])} bytes)")
            return f"/static/images/{filename}"
        
        print(f"  ✗ No image data returned for {filename}")
        return None
            
    except Exception as e:
        print(f"  ✗ Error: {type(e).__name__}: {e}")
        return None

async def update_products_with_images():
    """Generate images and update products in database"""
    
    # Initialize generator
    generator = OpenAIImageGeneration(api_key=EMERGENT_KEY)
    
    # Connect to MongoDB
    mongo_client = AsyncIOMotorClient(mongo_url)
    db = mongo_client[db_name]
    
    try:
        # Get all categories
        categories = await db.categories.find({}, {"_id": 0}).to_list(100)
        print(f"Found {len(categories)} categories\n")
        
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
            
            print(f"{'='*50}")
            print(f"Category: {cat_name}")
            print(f"Generating {count} images...")
            
            # Generate images for this category
            generated_images = []
            for i in range(count):
                filename = f"{cat_slug}_{i+1}.png"
                # Check if image already exists
                if (STATIC_DIR / filename).exists():
                    print(f"  → Already exists: {filename}")
                    generated_images.append(f"/static/images/{filename}")
                else:
                    image_path = await generate_category_image(generator, prompt, filename)
                    if image_path:
                        generated_images.append(image_path)
                    await asyncio.sleep(2)  # Rate limiting
            
            if not generated_images:
                print(f"No images for {cat_name}")
                continue
            
            # Update products with these images (round-robin)
            products = await db.products.find({"category_id": cat_id}, {"_id": 0}).to_list(500)
            print(f"Updating {len(products)} products...")
            
            for idx, product in enumerate(products):
                image_path = generated_images[idx % len(generated_images)]
                await db.products.update_one(
                    {"id": product['id']},
                    {"$set": {"local_image": image_path}}
                )
            
            print(f"✓ Updated {len(products)} products\n")
        
        print(f"{'='*50}")
        print("Image generation complete!")
        
        total_with_images = await db.products.count_documents({"local_image": {"$ne": None}})
        print(f"Total products with images: {total_with_images}")
        
    finally:
        mongo_client.close()

if __name__ == "__main__":
    asyncio.run(update_products_with_images())

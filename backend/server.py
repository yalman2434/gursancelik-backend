from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from jose import jwt, JWTError
import aiohttp
from bs4 import BeautifulSoup
import asyncio
import re

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Static files for images
STATIC_DIR = ROOT_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)
(STATIC_DIR / "images").mkdir(exist_ok=True)
# Mount static files under /api/static for Kubernetes ingress compatibility
app.mount("/api/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = os.environ.get("SECRET_KEY", "gursancelik-secret-key-2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

class AdminUser(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    hashed_password: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AdminLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class Category(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    slug: str
    description: Optional[str] = None
    source: str = "gokerler"  # gokerler or manual
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CategoryCreate(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None

class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    slug: str
    description: Optional[str] = None
    category_id: str
    category_name: Optional[str] = None
    image_url: Optional[str] = None
    local_image: Optional[str] = None
    source_url: Optional[str] = None
    price: Optional[str] = "Fiyat için iletişime geçin"
    features: Optional[List[str]] = []
    source: str = "gokerler"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProductCreate(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    category_id: str
    image_url: Optional[str] = None
    price: Optional[str] = "Fiyat için iletişime geçin"
    features: Optional[List[str]] = []

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None
    image_url: Optional[str] = None
    price: Optional[str] = None
    features: Optional[List[str]] = None

# ==================== AUTH HELPERS ====================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Geçersiz kimlik bilgileri",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    admin = await db.admin_users.find_one({"username": username}, {"_id": 0})
    if admin is None:
        raise credentials_exception
    return admin

# ==================== SCRAPER HELPERS ====================

async def download_image(session: aiohttp.ClientSession, image_url: str, product_slug: str) -> Optional[str]:
    """Download image and save locally"""
    try:
        if not image_url or image_url == "https://gokerler.com/":
            return None
            
        async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=30)) as response:
            if response.status == 200:
                content = await response.read()
                # Get file extension
                ext = image_url.split('.')[-1].split('?')[0]
                if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                    ext = 'jpg'
                
                filename = f"{product_slug}.{ext}"
                filepath = STATIC_DIR / "images" / filename
                
                with open(filepath, 'wb') as f:
                    f.write(content)
                
                return f"/static/images/{filename}"
    except Exception as e:
        logger.error(f"Image download error for {image_url}: {e}")
    return None

async def scrape_product_detail(session: aiohttp.ClientSession, product_url: str) -> dict:
    """Scrape product detail page for more info"""
    try:
        async with session.get(product_url, timeout=aiohttp.ClientTimeout(total=30)) as response:
            if response.status == 200:
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Get full description
                desc_elem = soup.select_one('.product-description, .tab-content, #tab-description')
                description = desc_elem.get_text(strip=True) if desc_elem else None
                
                # Get product image
                img_elem = soup.select_one('.product-image img, .main-image img, .swiper-slide img')
                image_url = None
                if img_elem:
                    image_url = img_elem.get('src') or img_elem.get('data-src')
                    if image_url and not image_url.startswith('http'):
                        image_url = f"https://gokerler.com{image_url}"
                
                return {
                    "description": description,
                    "image_url": image_url
                }
    except Exception as e:
        logger.error(f"Product detail scrape error for {product_url}: {e}")
    return {}

async def scrape_gokerler_category(session: aiohttp.ClientSession, category_url: str, category_id: str, category_name: str) -> List[dict]:
    """Scrape all products from a category"""
    products = []
    page = 1
    
    while True:
        url = category_url if page == 1 else f"{category_url}/page-{page}"
        logger.info(f"Scraping page {page}: {url}")
        
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status != 200:
                    break
                    
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Find product items
                product_cards = soup.select('.product-layout, .product-thumb, .product-item')
                
                if not product_cards:
                    break
                
                for card in product_cards:
                    try:
                        # Get product name and URL
                        name_elem = card.select_one('h4 a, .name a, .product-name a, a.product-title')
                        if not name_elem:
                            continue
                            
                        name = name_elem.get_text(strip=True)
                        product_url = name_elem.get('href', '')
                        
                        if not product_url.startswith('http'):
                            product_url = f"https://gokerler.com{product_url}"
                        
                        # Get description
                        desc_elem = card.select_one('.description, .product-description, p')
                        description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                        
                        # Get image
                        img_elem = card.select_one('img')
                        image_url = None
                        if img_elem:
                            image_url = img_elem.get('src') or img_elem.get('data-src')
                            if image_url and not image_url.startswith('http'):
                                image_url = f"https://gokerler.com{image_url}"
                        
                        # Create slug from URL
                        slug = product_url.split('/')[-1] if product_url else name.lower().replace(' ', '-')
                        slug = re.sub(r'[^a-z0-9-]', '', slug.lower())
                        
                        product = {
                            "name": name,
                            "slug": slug,
                            "description": description,
                            "category_id": category_id,
                            "category_name": category_name,
                            "source_url": product_url,
                            "image_url": image_url,
                            "price": "Fiyat için iletişime geçin",
                            "source": "gokerler"
                        }
                        
                        products.append(product)
                        
                    except Exception as e:
                        logger.error(f"Error parsing product card: {e}")
                        continue
                
                # Check if there's a next page
                pagination = soup.select('.pagination li a, .pagination a')
                has_next = any('>' in (p.get_text() or '') or 'page-' + str(page + 1) in (p.get('href') or '') for p in pagination)
                
                if not has_next or page >= 15:  # Max 15 pages per category
                    break
                    
                page += 1
                await asyncio.sleep(0.5)  # Rate limiting
                
        except Exception as e:
            logger.error(f"Error scraping category page {url}: {e}")
            break
    
    return products

# ==================== API ROUTES ====================

@api_router.get("/")
async def root():
    return {"message": "Gürsan Çelik API"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    return status_checks

# ==================== AUTH ROUTES ====================

@api_router.post("/admin/login", response_model=Token)
async def admin_login(login_data: AdminLogin):
    admin = await db.admin_users.find_one({"username": login_data.username}, {"_id": 0})
    
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı adı veya şifre hatalı"
        )
    
    if not verify_password(login_data.password, admin["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı adı veya şifre hatalı"
        )
    
    access_token = create_access_token(data={"sub": admin["username"]})
    return {"access_token": access_token, "token_type": "bearer"}

@api_router.get("/admin/me")
async def get_admin_profile(current_admin: dict = Depends(get_current_admin)):
    return {"username": current_admin["username"]}

# ==================== CATEGORY ROUTES ====================

@api_router.get("/categories", response_model=List[Category])
async def get_categories():
    categories = await db.categories.find({}, {"_id": 0}).to_list(100)
    for cat in categories:
        if isinstance(cat.get('created_at'), str):
            cat['created_at'] = datetime.fromisoformat(cat['created_at'])
    return categories

@api_router.get("/categories/{category_id}", response_model=Category)
async def get_category(category_id: str):
    category = await db.categories.find_one({"id": category_id}, {"_id": 0})
    if not category:
        raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    if isinstance(category.get('created_at'), str):
        category['created_at'] = datetime.fromisoformat(category['created_at'])
    return category

@api_router.get("/categories/slug/{slug}", response_model=Category)
async def get_category_by_slug(slug: str):
    category = await db.categories.find_one({"slug": slug}, {"_id": 0})
    if not category:
        raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    if isinstance(category.get('created_at'), str):
        category['created_at'] = datetime.fromisoformat(category['created_at'])
    return category

@api_router.post("/categories", response_model=Category)
async def create_category(category_data: CategoryCreate, current_admin: dict = Depends(get_current_admin)):
    category = Category(**category_data.model_dump())
    doc = category.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.categories.insert_one(doc)
    return category

@api_router.delete("/categories/{category_id}")
async def delete_category(category_id: str, current_admin: dict = Depends(get_current_admin)):
    result = await db.categories.delete_one({"id": category_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    # Also delete products in this category
    await db.products.delete_many({"category_id": category_id})
    return {"message": "Kategori ve ürünleri silindi"}

# ==================== PRODUCT ROUTES ====================

@api_router.get("/products", response_model=List[Product])
async def get_products(category_id: Optional[str] = None, limit: int = 100, skip: int = 0):
    query = {}
    if category_id:
        query["category_id"] = category_id
    
    products = await db.products.find(query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    for prod in products:
        if isinstance(prod.get('created_at'), str):
            prod['created_at'] = datetime.fromisoformat(prod['created_at'])
        if isinstance(prod.get('updated_at'), str):
            prod['updated_at'] = datetime.fromisoformat(prod['updated_at'])
    return products

@api_router.get("/products/count")
async def get_products_count(category_id: Optional[str] = None):
    query = {}
    if category_id:
        query["category_id"] = category_id
    count = await db.products.count_documents(query)
    return {"count": count}

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    if isinstance(product.get('created_at'), str):
        product['created_at'] = datetime.fromisoformat(product['created_at'])
    if isinstance(product.get('updated_at'), str):
        product['updated_at'] = datetime.fromisoformat(product['updated_at'])
    return product

@api_router.get("/products/slug/{slug}", response_model=Product)
async def get_product_by_slug(slug: str):
    product = await db.products.find_one({"slug": slug}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    if isinstance(product.get('created_at'), str):
        product['created_at'] = datetime.fromisoformat(product['created_at'])
    if isinstance(product.get('updated_at'), str):
        product['updated_at'] = datetime.fromisoformat(product['updated_at'])
    return product

@api_router.post("/products", response_model=Product)
async def create_product(product_data: ProductCreate, current_admin: dict = Depends(get_current_admin)):
    # Get category name
    category = await db.categories.find_one({"id": product_data.category_id}, {"_id": 0})
    category_name = category["name"] if category else None
    
    product = Product(**product_data.model_dump(), category_name=category_name)
    doc = product.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.products.insert_one(doc)
    return product

@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(product_id: str, product_data: ProductUpdate, current_admin: dict = Depends(get_current_admin)):
    existing = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    
    update_data = {k: v for k, v in product_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # Update category name if category changed
    if "category_id" in update_data:
        category = await db.categories.find_one({"id": update_data["category_id"]}, {"_id": 0})
        update_data["category_name"] = category["name"] if category else None
    
    await db.products.update_one({"id": product_id}, {"$set": update_data})
    
    updated = await db.products.find_one({"id": product_id}, {"_id": 0})
    if isinstance(updated.get('created_at'), str):
        updated['created_at'] = datetime.fromisoformat(updated['created_at'])
    if isinstance(updated.get('updated_at'), str):
        updated['updated_at'] = datetime.fromisoformat(updated['updated_at'])
    return updated

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, current_admin: dict = Depends(get_current_admin)):
    result = await db.products.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    return {"message": "Ürün silindi"}

# ==================== SCRAPER ROUTES ====================

@api_router.post("/scrape/gokerler")
async def scrape_gokerler(current_admin: dict = Depends(get_current_admin)):
    """Scrape all products from gokerler.com"""
    
    gokerler_categories = [
        {"name": "Çelik Dolap", "slug": "celik-dolap", "url": "https://gokerler.com/celik-dolap"},
        {"name": "Soyunma Dolabı", "slug": "soyunma-dolabi", "url": "https://gokerler.com/soyunma-dolabi"},
        {"name": "Demir Dolap", "slug": "demir-dolap", "url": "https://gokerler.com/demir-dolap"},
        {"name": "Dosya Dolabı", "slug": "dosya-dolabi", "url": "https://gokerler.com/dosya-dolabi"},
        {"name": "Malzeme Dolabı", "slug": "malzeme-dolabi", "url": "https://gokerler.com/malzeme-dolabi"},
        {"name": "Çelik Dolap Aksesuarları", "slug": "celik-dolap-aksesuarlari", "url": "https://gokerler.com/celik-dolap-aksesuarlari"},
    ]
    
    total_products = 0
    total_categories = 0
    
    async with aiohttp.ClientSession(headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }) as session:
        
        for cat_info in gokerler_categories:
            # Create or update category
            existing_cat = await db.categories.find_one({"slug": cat_info["slug"]}, {"_id": 0})
            
            if existing_cat:
                category_id = existing_cat["id"]
            else:
                category = Category(
                    name=cat_info["name"],
                    slug=cat_info["slug"],
                    description=f"{cat_info['name']} modelleri Gökerler'de!",
                    source="gokerler"
                )
                doc = category.model_dump()
                doc['created_at'] = doc['created_at'].isoformat()
                await db.categories.insert_one(doc)
                category_id = category.id
                total_categories += 1
            
            # Scrape products
            products = await scrape_gokerler_category(session, cat_info["url"], category_id, cat_info["name"])
            
            for prod_data in products:
                # Check if product already exists
                existing = await db.products.find_one({"slug": prod_data["slug"]}, {"_id": 0})
                if existing:
                    continue
                
                # Download image
                local_image = None
                if prod_data.get("image_url"):
                    local_image = await download_image(session, prod_data["image_url"], prod_data["slug"])
                
                # Create product
                product = Product(
                    name=prod_data["name"],
                    slug=prod_data["slug"],
                    description=prod_data.get("description", ""),
                    category_id=category_id,
                    category_name=cat_info["name"],
                    image_url=prod_data.get("image_url"),
                    local_image=local_image,
                    source_url=prod_data.get("source_url"),
                    price=prod_data.get("price", "Fiyat için iletişime geçin"),
                    source="gokerler"
                )
                
                doc = product.model_dump()
                doc['created_at'] = doc['created_at'].isoformat()
                doc['updated_at'] = doc['updated_at'].isoformat()
                await db.products.insert_one(doc)
                total_products += 1
                
            await asyncio.sleep(1)  # Rate limiting between categories
    
    return {
        "message": "Scraping tamamlandı",
        "categories_added": total_categories,
        "products_added": total_products
    }

@api_router.get("/scrape/status")
async def get_scrape_status():
    """Get current scrape status"""
    categories_count = await db.categories.count_documents({"source": "gokerler"})
    products_count = await db.products.count_documents({"source": "gokerler"})
    
    return {
        "gokerler_categories": categories_count,
        "gokerler_products": products_count
    }

# ==================== INIT ADMIN ====================

@app.on_event("startup")
async def startup_event():
    """Initialize admin user if not exists"""
    admin = await db.admin_users.find_one({"username": "zafer"}, {"_id": 0})
    if not admin:
        admin_user = AdminUser(
            username="zafer",
            hashed_password=get_password_hash("Sefiller4421.")
        )
        doc = admin_user.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.admin_users.insert_one(doc)
        logger.info("Admin user 'zafer' created")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

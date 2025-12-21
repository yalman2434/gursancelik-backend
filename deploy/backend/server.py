from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from jose import jwt, JWTError

load_dotenv()

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', os.environ.get('MONGODB_URL', ''))
db_name = os.environ.get('DB_NAME', 'gursancelik')
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

app = FastAPI(title="Gürsan Çelik API")

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = os.environ.get("SECRET_KEY", "gursancelik-secret-key-2024-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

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
    source: str = "gokerler"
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

# ==================== API ROUTES ====================

@app.get("/api/")
async def root():
    return {"message": "Gürsan Çelik API", "status": "online"}

@app.get("/api/health")
async def health():
    return {"status": "healthy"}

# ==================== AUTH ROUTES ====================

@app.post("/api/admin/login", response_model=Token)
async def admin_login(login_data: AdminLogin):
    admin = await db.admin_users.find_one({"username": login_data.username}, {"_id": 0})
    
    if not admin:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanıcı adı veya şifre hatalı")
    
    if not verify_password(login_data.password, admin["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanıcı adı veya şifre hatalı")
    
    access_token = create_access_token(data={"sub": admin["username"]})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/admin/me")
async def get_admin_profile(current_admin: dict = Depends(get_current_admin)):
    return {"username": current_admin["username"]}

# ==================== CATEGORY ROUTES ====================

@app.get("/api/categories", response_model=List[Category])
async def get_categories():
    categories = await db.categories.find({}, {"_id": 0}).to_list(100)
    for cat in categories:
        if isinstance(cat.get('created_at'), str):
            cat['created_at'] = datetime.fromisoformat(cat['created_at'])
    return categories

@app.get("/api/categories/{category_id}", response_model=Category)
async def get_category(category_id: str):
    category = await db.categories.find_one({"id": category_id}, {"_id": 0})
    if not category:
        raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    return category

@app.get("/api/categories/slug/{slug}", response_model=Category)
async def get_category_by_slug(slug: str):
    category = await db.categories.find_one({"slug": slug}, {"_id": 0})
    if not category:
        raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    return category

@app.post("/api/categories", response_model=Category)
async def create_category(category_data: CategoryCreate, current_admin: dict = Depends(get_current_admin)):
    category = Category(**category_data.model_dump())
    doc = category.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.categories.insert_one(doc)
    return category

@app.delete("/api/categories/{category_id}")
async def delete_category(category_id: str, current_admin: dict = Depends(get_current_admin)):
    result = await db.categories.delete_one({"id": category_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    await db.products.delete_many({"category_id": category_id})
    return {"message": "Kategori ve ürünleri silindi"}

# ==================== PRODUCT ROUTES ====================

@app.get("/api/products", response_model=List[Product])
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

@app.get("/api/products/count")
async def get_products_count(category_id: Optional[str] = None):
    query = {}
    if category_id:
        query["category_id"] = category_id
    count = await db.products.count_documents(query)
    return {"count": count}

@app.get("/api/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    return product

@app.get("/api/products/slug/{slug}", response_model=Product)
async def get_product_by_slug(slug: str):
    product = await db.products.find_one({"slug": slug}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    return product

@app.post("/api/products", response_model=Product)
async def create_product(product_data: ProductCreate, current_admin: dict = Depends(get_current_admin)):
    category = await db.categories.find_one({"id": product_data.category_id}, {"_id": 0})
    category_name = category["name"] if category else None
    
    product = Product(**product_data.model_dump(), category_name=category_name)
    doc = product.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.products.insert_one(doc)
    return product

@app.put("/api/products/{product_id}", response_model=Product)
async def update_product(product_id: str, product_data: ProductUpdate, current_admin: dict = Depends(get_current_admin)):
    existing = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    
    update_data = {k: v for k, v in product_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    if "category_id" in update_data:
        category = await db.categories.find_one({"id": update_data["category_id"]}, {"_id": 0})
        update_data["category_name"] = category["name"] if category else None
    
    await db.products.update_one({"id": product_id}, {"$set": update_data})
    updated = await db.products.find_one({"id": product_id}, {"_id": 0})
    return updated

@app.delete("/api/products/{product_id}")
async def delete_product(product_id: str, current_admin: dict = Depends(get_current_admin)):
    result = await db.products.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    return {"message": "Ürün silindi"}

# ==================== SCRAPE STATUS ====================

@app.get("/api/scrape/status")
async def get_scrape_status():
    categories_count = await db.categories.count_documents({"source": "gokerler"})
    products_count = await db.products.count_documents({"source": "gokerler"})
    return {"gokerler_categories": categories_count, "gokerler_products": products_count}

# ==================== INIT ====================

@app.on_event("startup")
async def startup_event():
    # Initialize admin user if not exists
    admin = await db.admin_users.find_one({"username": "zafer"}, {"_id": 0})
    if not admin:
        from passlib.context import CryptContext
        pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        admin_user = {
            "id": str(uuid.uuid4()),
            "username": "zafer",
            "hashed_password": pwd_ctx.hash("Sefiller4421."),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.admin_users.insert_one(admin_user)
        logger.info("Admin user 'zafer' created")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

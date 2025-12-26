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

mongo_url = os.environ.get('MONGO_URL', os.environ.get('MONGODB_URL', ''))
db_name = os.environ.get('DB_NAME', 'gursancelik')
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

app = FastAPI(title="Gursan Celik API")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = os.environ.get("SECRET_KEY", "gursancelik-secret-key-2024-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
    price: Optional[str] = "Fiyat icin iletisime gecin"
    features: Optional[List[str]] = []
    source: str = "gokerler"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None
    image_url: Optional[str] = None
    price: Optional[str] = None
    features: Optional[List[str]] = None

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Gecersiz token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Gecersiz token")
    admin = await db.admin_users.find_one({"username": username}, {"_id": 0})
    if admin is None:
        raise HTTPException(status_code=401, detail="Admin bulunamadi")
    return admin

@app.get("/api/")
async def root():
    return {"message": "Gursan Celik API", "status": "online"}

@app.get("/api/health")
async def health():
    return {"status": "healthy"}

@app.post("/api/admin/login", response_model=Token)
async def admin_login(login_data: AdminLogin):
    admin = await db.admin_users.find_one({"username": login_data.username}, {"_id": 0})
    if not admin or not verify_password(login_data.password, admin["hashed_password"]):
        raise HTTPException(status_code=401, detail="Kullanici adi veya sifre hatali")
    access_token = create_access_token(data={"sub": admin["username"]})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/categories", response_model=List[Category])
async def get_categories():
    categories = await db.categories.find({}, {"_id": 0}).to_list(100)
    return categories

@app.get("/api/categories/slug/{slug}")
async def get_category_by_slug(slug: str):
    category = await db.categories.find_one({"slug": slug}, {"_id": 0})
    if not category:
        raise HTTPException(status_code=404, detail="Kategori bulunamadi")
    return category

@app.get("/api/products", response_model=List[Product])
async def get_products(category_id: Optional[str] = None, limit: int = 100, skip: int = 0):
    query = {"category_id": category_id} if category_id else {}
    products = await db.products.find(query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    return products

@app.get("/api/products/count")
async def get_products_count(category_id: Optional[str] = None):
    query = {"category_id": category_id} if category_id else {}
    count = await db.products.count_documents(query)
    return {"count": count}

@app.get("/api/products/slug/{slug}")
async def get_product_by_slug(slug: str):
    product = await db.products.find_one({"slug": slug}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Urun bulunamadi")
    return product

@app.put("/api/products/{product_id}")
async def update_product(product_id: str, product_data: ProductUpdate, current_admin: dict = Depends(get_current_admin)):
    existing = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Urun bulunamadi")
    update_data = {k: v for k, v in product_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.products.update_one({"id": product_id}, {"$set": update_data})
    return await db.products.find_one({"id": product_id}, {"_id": 0})

@app.delete("/api/products/{product_id}")
async def delete_product(product_id: str, current_admin: dict = Depends(get_current_admin)):
    result = await db.products.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Urun bulunamadi")
    return {"message": "Urun silindi"}

@app.get("/api/scrape/status")
async def get_scrape_status():
    categories_count = await db.categories.count_documents({})
    products_count = await db.products.count_documents({})
    return {"gokerler_categories": categories_count, "gokerler_products": products_count}

@app.on_event("startup")
async def startup_event():
    admin = await db.admin_users.find_one({"username": "zafer"}, {"_id": 0})
    if not admin:
        admin_user = {
            "id": str(uuid.uuid4()),
            "username": "zafer",
            "hashed_password": pwd_context.hash("Sefiller4421."),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.admin_users.insert_one(admin_user)
        logger.info("Admin user created")

app.add_middleware(CORSMiddleware, allow_credentials=True, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

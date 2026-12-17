"""
TechPrice HK Backend API (FastAPI)
- 本地預設使用 SQLite (免安裝任何資料庫即可啟動測試)
- 正式上線只需設定環境變數 DATABASE_URL=postgresql://... (例如 Supabase)
"""
import os
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import (
    create_engine, Column, String, Float, Boolean, DateTime, Integer, ForeignKey, text
)
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./techprice_local.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Product(Base):
    __tablename__ = "products"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    brand = Column(String, nullable=False)
    category = Column(String, nullable=False)
    specs = Column(String, default="")
    rrp = Column(Float, nullable=False)
    search_key = Column(String, nullable=False)
    best_window = Column(String, default="雙11 / 618 / 聖誕")


class PriceSnapshot(Base):
    __tablename__ = "price_snapshots"
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(String, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    retailer_code = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    currency = Column(String, default="HKD")
    warranty_type = Column(String, default="official")
    note = Column(String, default="")
    source_url = Column(String, default="")
    recorded_at = Column(DateTime, default=datetime.utcnow)


class PriceAlert(Base):
    __tablename__ = "price_alerts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(String, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    target_price = Column(Float, nullable=False)
    email = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)


def seed_if_empty():
    db = SessionLocal()
    try:
        if db.query(Product).count() > 0:
            return
        samples = [
            ("iphone-17-pro-256", "Apple iPhone 17 Pro (256GB)", "Apple", "手機", "6.3吋 · A19 Pro · 12GB RAM", 9399, "iPhone 17 Pro 256GB"),
            ("macbook-air-13-m4", "Apple MacBook Air 13\" M4 (16+256GB)", "Apple", "筆電", "13.6吋 · Apple M4 · 16GB/256GB", 9999, "MacBook Air 13 M4"),
            ("nintendo-switch-2", "Nintendo Switch 2 (256GB 淨主機)", "Nintendo", "遊戲機", "7.9吋 · 4K60 · 256GB", 3700, "Nintendo Switch 2"),
        ]
        for pid, name, brand, cat, specs, rrp, sk in samples:
            db.add(Product(id=pid, name=name, brand=brand, category=cat, specs=specs, rrp=rrp, search_key=sk))
        snaps = [
            ("iphone-17-pro-256", "fortress", 9199, "official", "參考報價"),
            ("iphone-17-pro-256", "price", 8240, "official", "行貨低位參考"),
            ("macbook-air-13-m4", "fortress", 9799, "official", "參考報價"),
            ("macbook-air-13-m4", "price", 9100, "official", "行貨低位參考"),
            ("nintendo-switch-2", "yoho", 3450, "official", "友和淨主機參考"),
            ("nintendo-switch-2", "fortress", 3700, "official", "豐澤參考"),
        ]
        for pid, rcode, price, wtype, note in snaps:
            db.add(PriceSnapshot(product_id=pid, retailer_code=rcode, price=price, warranty_type=wtype, note=note))
        db.commit()
    finally:
        db.close()


seed_if_empty()

app = FastAPI(title="TechPrice HK API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AlertCreate(BaseModel):
    product_id: str
    target_price: float = Field(gt=0)
    email: str


@app.get("/api/health")
def health():
    return {"status": "ok", "database": "sqlite" if DATABASE_URL.startswith("sqlite") else "postgresql"}


@app.get("/api/products")
def list_products(q: Optional[str] = Query(None), category: Optional[str] = Query(None)):
    db = SessionLocal()
    try:
        query = db.query(Product)
        if category and category != "all":
            query = query.filter(Product.category == category)
        if q:
            like = f"%{q}%"
            query = query.filter((Product.name.ilike(like)) | (Product.brand.ilike(like)))
        products = query.all()

        results = []
        for p in products:
            snaps = (
                db.query(PriceSnapshot)
                .filter(PriceSnapshot.product_id == p.id)
                .order_by(PriceSnapshot.recorded_at.desc())
                .all()
            )
            latest_by_retailer = {}
            for s in snaps:
                if s.retailer_code not in latest_by_retailer:
                    latest_by_retailer[s.retailer_code] = {
                        "retailer": s.retailer_code,
                        "price": s.price,
                        "warranty_type": s.warranty_type,
                        "note": s.note,
                        "source_url": s.source_url,
                        "recorded_at": s.recorded_at.isoformat(),
                    }
            retailers = sorted(latest_by_retailer.values(), key=lambda x: x["price"])
            official_low = min((r["price"] for r in retailers if r["warranty_type"] == "official"), default=p.rrp)
            results.append({
                "id": p.id,
                "name": p.name,
                "brand": p.brand,
                "category": p.category,
                "specs": p.specs,
                "rrp": p.rrp,
                "search_key": p.search_key,
                "best_window": p.best_window,
                "official_low": official_low,
                "savings_pct": round(((p.rrp - official_low) / p.rrp) * 100) if p.rrp > 0 else 0,
                "retailers": retailers,
            })
        return {"count": len(results), "items": results}
    finally:
        db.close()


@app.get("/api/products/{product_id}/history")
def product_history(product_id: str, days: int = Query(180, ge=1, le=730)):
    db = SessionLocal()
    try:
        exists = db.query(Product).filter(Product.id == product_id).first()
        if not exists:
            raise HTTPException(status_code=404, detail="Product not found")
        since = datetime.utcnow() - timedelta(days=days)
        rows = (
            db.query(PriceSnapshot)
            .filter(PriceSnapshot.product_id == product_id, PriceSnapshot.recorded_at >= since)
            .order_by(PriceSnapshot.recorded_at.asc())
            .all()
        )
        return {
            "product_id": product_id,
            "days": days,
            "snapshots": [
                {
                    "retailer": r.retailer_code,
                    "price": r.price,
                    "warranty_type": r.warranty_type,
                    "recorded_at": r.recorded_at.isoformat(),
                }
                for r in rows
            ],
        }
    finally:
        db.close()


@app.post("/api/alerts")
def create_alert(payload: AlertCreate):
    db = SessionLocal()
    try:
        exists = db.query(Product).filter(Product.id == payload.product_id).first()
        if not exists:
            raise HTTPException(status_code=404, detail="Product not found")
        alert = PriceAlert(
            product_id=payload.product_id,
            target_price=payload.target_price,
            email=payload.email.strip(),
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return {"id": alert.id, "status": "created", "target_price": alert.target_price}
    finally:
        db.close()

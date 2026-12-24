import json
import os
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Annotated

import jwt
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from psycopg.errors import UniqueViolation
from redis import Redis
from redis.exceptions import RedisError

from .db import connect, migrate
from .orders import place, order_view, InventoryConflict
from .security import secret, hash_password, verify_password, issue, subject

cache=Redis.from_url(os.getenv("REDIS_URL","redis://localhost:6379/0"),decode_responses=True,
                     socket_connect_timeout=1,socket_timeout=1)


@asynccontextmanager
async def lifespan(app):
    secret()
    migrate()
    email=os.getenv("ADMIN_EMAIL","admin@example.com").strip().lower()
    password=os.getenv("ADMIN_PASSWORD")
    if password:
        hashed=hash_password(password)
        with connect() as conn:
            conn.execute("INSERT INTO app_users(email,password_hash,role) VALUES (%s,%s,'ADMIN') ON CONFLICT(email) DO NOTHING",(email,hashed))
    yield


app=FastAPI(title="Scalable Marketplace",lifespan=lifespan)
bearer=HTTPBearer(auto_error=False)


class Credentials(BaseModel):
    email: str = Field(min_length=3,max_length=255)
    password: str = Field(min_length=1,max_length=72)
    @field_validator("email")
    @classmethod
    def valid_email(cls,value):
        val=value.strip().lower()
        if val.count("@")!=1 or not all(val.split("@")) or any(c.isspace() for c in val):
            raise ValueError("invalid email")
        return val


class ProductRequest(BaseModel):
    name: str = Field(min_length=1,max_length=160)
    description: str = Field(default="",max_length=1000)
    price: Decimal = Field(gt=0,max_digits=12,decimal_places=2)
    stock: int = Field(ge=0,le=2147483647)


class Line(BaseModel):
    productId: int = Field(gt=0,le=9223372036854775807)
    quantity: int = Field(gt=0,le=100000)


class OrderRequest(BaseModel):
    items: list[Line] = Field(min_length=1,max_length=100)


def current_user(auth: Annotated[HTTPAuthorizationCredentials | None,Depends(bearer)]):
    try:
        if auth is None:
            raise ValueError()
        user_id=subject(auth.credentials)
    except (jwt.InvalidTokenError,ValueError,TypeError):
        raise HTTPException(401,"invalid or expired token",headers={"WWW-Authenticate":"Bearer"})
    with connect() as conn:
        user=conn.execute("SELECT id,email,role FROM app_users WHERE id=%s",(user_id,)).fetchone()
        if not user:
            raise HTTPException(401,"user not found")
        return user


def admin(user: Annotated[dict,Depends(current_user)]):
    if user["role"]!="ADMIN":
        raise HTTPException(403,"admin required")
    return user


def token_response(user):
    return {"accessToken":issue(user["id"]),"tokenType":"Bearer"}


def invalidate(ids):
    try:
        cache.delete(*(f"marketplace:product:{i}" for i in ids))
    except RedisError:
        pass


@app.post("/api/auth/register",status_code=201)
def register(body: Credentials):
    try:
        hashed=hash_password(body.password)
    except ValueError as exc:
        raise HTTPException(422,str(exc))
    try:
        with connect() as conn:
            user=conn.execute("INSERT INTO app_users(email,password_hash,role) VALUES (%s,%s,'CUSTOMER') RETURNING id",
                              (body.email,hashed)).fetchone()
    except UniqueViolation:
        raise HTTPException(409,"email already registered")
    return token_response(user)


@app.post("/api/auth/login")
def login(body: Credentials):
    with connect() as conn:
        user=conn.execute("SELECT * FROM app_users WHERE email=%s",(body.email,)).fetchone()
    if not user or not verify_password(body.password,user["password_hash"]):
        raise HTTPException(401,"invalid credentials")
    return token_response(user)


@app.get("/api/products")
def products(page: int=Query(0,ge=0),size: int=Query(20,ge=1,le=100)):
    with connect() as conn:
        rows=conn.execute("SELECT * FROM products WHERE active ORDER BY id LIMIT %s OFFSET %s",(size,page*size)).fetchall()
        total=conn.execute("SELECT count(*) AS n FROM products WHERE active").fetchone()["n"]
    return {"content":rows,"number":page,"size":size,"totalElements":total}


@app.get("/api/products/{product_id}")
def product(product_id: int):
    key=f"marketplace:product:{product_id}"
    try:
        cached=cache.get(key)
        if cached:
            return json.loads(cached)
    except (RedisError,ValueError):
        pass
    with connect() as conn:
        row=conn.execute("SELECT * FROM products WHERE id=%s AND active",(product_id,)).fetchone()
    if not row:
        raise HTTPException(404,"product not found")
    try:
        cache.setex(key,300,json.dumps(jsonable_encoder(row)))
    except RedisError:
        pass
    return row


@app.post("/api/products",status_code=201)
def add_product(body: ProductRequest,user: Annotated[dict,Depends(admin)]):
    with connect() as conn:
        return conn.execute("INSERT INTO products(name,description,price,stock) VALUES (%s,%s,%s,%s) RETURNING *",
                            (body.name,body.description,body.price,body.stock)).fetchone()


@app.put("/api/products/{product_id}")
def update_product(product_id: int,body: ProductRequest,user: Annotated[dict,Depends(admin)]):
    with connect() as conn:
        row=conn.execute("UPDATE products SET name=%s,description=%s,price=%s,stock=%s WHERE id=%s RETURNING *",
                         (body.name,body.description,body.price,body.stock,product_id)).fetchone()
        if not row:
            raise HTTPException(404,"product not found")
    invalidate([product_id])
    return row


@app.post("/api/orders",status_code=201)
def create_order(body: OrderRequest,user: Annotated[dict,Depends(current_user)]):
    try:
        with connect() as conn:
            response,changed=place(conn,user["id"],body.items)
    except InventoryConflict as exc:
        raise HTTPException(409,str(exc))
    invalidate(changed)
    return response


@app.get("/api/orders/me")
def my_orders(user: Annotated[dict,Depends(current_user)]):
    with connect() as conn:
        rows=conn.execute("SELECT * FROM purchase_orders WHERE customer_id=%s ORDER BY created_at DESC,id DESC LIMIT 50",(user["id"],)).fetchall()
        return [order_view(conn,row) for row in rows]


@app.get("/health")
def health():
    with connect() as conn:
        conn.execute("SELECT 1")
    return {"status":"ok"}

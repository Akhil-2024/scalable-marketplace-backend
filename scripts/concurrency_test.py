#!/usr/bin/env python3
"""End-to-end concurrent inventory test. Needs running docker compose stack."""
import concurrent.futures
import json
import os
import time
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("MARKETPLACE_URL", "http://localhost:8080")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
if not ADMIN_PASSWORD:
    raise SystemExit("Set ADMIN_PASSWORD to the value from .env before running this test")


def api(path, method="GET", body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                                 headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


status, admin = api("/api/auth/login", "POST", {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
assert status == 200, (status, admin)
admin_token = admin["accessToken"]
unique = uuid.uuid4().hex[:12]
email = f"load-{unique}@example.com"
status, buyer = api("/api/auth/register", "POST", {"email": email, "password": "BuyerPass123!"})
assert status == 201, (status, buyer)
buyer_token = buyer["accessToken"]
status, product = api("/api/products", "POST", {
    "name": "Concurrent test " + unique, "description": "One item, 30 buyers",
    "price": 99.50, "stock": 1}, admin_token)
assert status == 201, (status, product)
id_ = product["id"]


def buy(i):
    return api("/api/orders", "POST", {"items": [{"productId": id_, "quantity": 1}]}, buyer_token)[0]

with concurrent.futures.ThreadPoolExecutor(max_workers=30) as executor:
    statuses = list(executor.map(buy, range(30)))

assert statuses.count(201) == 1, statuses
assert statuses.count(409) == 29, statuses
# Inventory invalidation happens after the winning transaction commits.
status, current = api(f"/api/products/{id_}")
assert status == 200 and current["stock"] == 0, (status, current)
print("PASS: exactly one successful order, 29 inventory conflicts, final stock=0")

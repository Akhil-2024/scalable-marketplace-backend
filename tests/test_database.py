"""Integration tests against a fresh, isolated PostgreSQL database."""
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app.api import app
from app.db import connect


@unittest.skipUnless(os.getenv("RUN_DB_TESTS")=="1","requires isolated PostgreSQL")
class DatabaseTests(unittest.TestCase):
    def test_inventory(self):
        with TestClient(app) as client:
            r=client.post("/api/auth/login",json={"email":os.environ["ADMIN_EMAIL"],"password":os.environ["ADMIN_PASSWORD"]})
            self.assertEqual(r.status_code,200,r.text)
            admin={"Authorization":"Bearer "+r.json()["accessToken"]}
            r=client.post("/api/auth/register",json={"email":"buyer@example.com","password":"BuyerPass123!"})
            self.assertEqual(r.status_code,201,r.text)
            buyer={"Authorization":"Bearer "+r.json()["accessToken"]}
            data={"name":"Keyboard","price":"99.50","stock":1}
            self.assertEqual(client.post("/api/products",json=data,headers=buyer).status_code,403)
            r=client.post("/api/products",json=data,headers=admin)
            self.assertEqual(r.status_code,201,r.text)
            product_id=r.json()["id"]
            def buy(_):
                return client.post("/api/orders",json={"items":[{"productId":product_id,"quantity":1}]},headers=buyer)
            with ThreadPoolExecutor(max_workers=30) as pool:
                responses=list(pool.map(buy,range(30)))
            self.assertEqual(sum(r.status_code==201 for r in responses),1)
            self.assertEqual(sum(r.status_code==409 for r in responses),29)
            self.assertEqual(client.get(f"/api/products/{product_id}").json()["stock"],0)
            history=client.get("/api/orders/me",headers=buyer).json()
            self.assertEqual(len(history),1)
            self.assertEqual(float(history[0]["total"]),99.50)
            with connect() as conn:
                self.assertEqual(conn.execute("SELECT count(*) AS n FROM outbox_events").fetchone()["n"],1)

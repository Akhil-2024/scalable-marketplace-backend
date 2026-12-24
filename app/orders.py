"""Transaction-safe order creation: DB row locks, price snapshot and outbox."""
from collections import Counter
from decimal import Decimal
from uuid import uuid4


class InventoryConflict(Exception):
    pass


def quantities(items):
    counts=Counter()
    for item in items:
        counts[item.productId] += item.quantity
    return sorted(counts.items())


def order_view(conn, row):
    items=conn.execute("""
        SELECT i.product_id AS "productId",p.name AS "productName",i.quantity,i.unit_price AS "unitPrice"
        FROM order_items i JOIN products p ON p.id=i.product_id WHERE i.order_id=%s ORDER BY i.id
    """,(row["id"],)).fetchall()
    return {"id":row["id"],"status":row["status"],"total":row["total"],"createdAt":row["created_at"],"items":items}


def place(conn, customer_id, items):
    locked=[]
    for product_id,qty in quantities(items):
        product=conn.execute("SELECT * FROM products WHERE id=%s FOR UPDATE",(product_id,)).fetchone()
        if not product or not product["active"] or product["stock"]<qty:
            raise InventoryConflict(f"Insufficient stock for product {product_id}")
        locked.append((product,qty))
    total=sum((p["price"]*q for p,q in locked),Decimal("0"))
    if total>Decimal("999999999999.99"):
        raise InventoryConflict("Order total exceeds supported limit")
    row=conn.execute("INSERT INTO purchase_orders(customer_id,status,total,created_at) VALUES (%s,'PLACED',%s,now()) RETURNING *",
                     (customer_id,total)).fetchone()
    for p,qty in locked:
        conn.execute("UPDATE products SET stock=stock-%s WHERE id=%s",(qty,p["id"]))
        conn.execute("INSERT INTO order_items(order_id,product_id,quantity,unit_price) VALUES (%s,%s,%s,%s)",
                     (row["id"],p["id"],qty,p["price"]))
    conn.execute("INSERT INTO outbox_events(id,order_id,created_at) VALUES (%s,%s,now())",(uuid4(),row["id"]))
    return order_view(conn,row),[p["id"] for p,q in locked]

"""Transactional outbox publisher and deduplicating Kafka notification consumer."""
import json
import logging
import os
import sys
import time
from uuid import UUID
from confluent_kafka import Consumer, Producer
from .db import connect,migrate

logging.basicConfig(level=logging.INFO)
BROKER=os.getenv("KAFKA_BOOTSTRAP_SERVERS","localhost:29092")
TOPIC="order-placed"


def publish():
    producer=Producer({"bootstrap.servers":BROKER,"enable.idempotence":True,"message.timeout.ms":5000})
    while True:
        try:
            failed=False
            with connect() as conn:
                row=conn.execute("SELECT * FROM outbox_events WHERE published_at IS NULL ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
                if row:
                    outcome=[]
                    producer.produce(TOPIC,key=str(row["order_id"]),value=json.dumps({"eventId":str(row["id"]),"orderId":row["order_id"]}),on_delivery=lambda err,msg:outcome.append(err))
                    failed=bool(producer.flush(6) or not outcome or outcome[0] is not None)
                    if failed:
                        conn.execute("UPDATE outbox_events SET attempts=attempts+1 WHERE id=%s",(row["id"],))
                    else:
                        conn.execute("UPDATE outbox_events SET attempts=attempts+1,published_at=now() WHERE id=%s",(row["id"],))
            if failed or not row:
                time.sleep(2 if failed else .5)
        except Exception:
            logging.exception("Outbox publish failed")
            time.sleep(2)


def consume():
    consumer=Consumer({"bootstrap.servers":BROKER,"group.id":"marketplace-notifications",
                       "auto.offset.reset":"earliest","enable.auto.commit":False})
    consumer.subscribe([TOPIC])
    try:
        while True:
            msg=consumer.poll(1)
            if msg is None or msg.error():
                continue
            try:
                payload=json.loads(msg.value())
                event_id=UUID(payload["eventId"])
            except (ValueError,TypeError,KeyError):
                logging.warning("Ignoring malformed demo event")
                consumer.commit(message=msg,asynchronous=False)
                continue
            with connect() as conn:
                inserted=conn.execute("INSERT INTO consumed_events(id,processed_at) VALUES (%s,now()) ON CONFLICT DO NOTHING RETURNING id",(event_id,)).fetchone()
            if inserted:
                logging.info("Simulated notification for event %s",event_id)
            consumer.commit(message=msg,asynchronous=False)
    finally:
        consumer.close()


if __name__=="__main__":
    migrate()
    {"publish":publish,"consume":consume}[sys.argv[1]]()

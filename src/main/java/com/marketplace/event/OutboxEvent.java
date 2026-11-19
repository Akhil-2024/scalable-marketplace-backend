package com.marketplace.event;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "outbox_events", indexes = @Index(name = "idx_outbox_pending", columnList = "published_at,created_at"))
public class OutboxEvent {
    @Id
    private UUID id;
    @Column(name = "order_id", nullable = false)
    private Long orderId;
    @Column(name = "created_at", nullable = false)
    private Instant createdAt;
    @Column(name = "published_at")
    private Instant publishedAt;
    @Column(nullable = false)
    private int attempts;

    protected OutboxEvent() {}
    public OutboxEvent(Long orderId) {
        this.id = UUID.randomUUID(); this.orderId = orderId;
        this.createdAt = Instant.now(); this.attempts = 0;
    }
    public UUID getId() { return id; }
    public Long getOrderId() { return orderId; }
    public void published() { this.publishedAt = Instant.now(); }
    public void attempted() { this.attempts++; }
}

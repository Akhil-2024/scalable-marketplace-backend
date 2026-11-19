package com.marketplace.event;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "consumed_events")
public class ConsumedEvent {
    @Id private UUID id;
    @Column(name = "processed_at", nullable = false)
    private Instant processedAt;
    protected ConsumedEvent() {}
    public ConsumedEvent(UUID id) { this.id = id; this.processedAt = Instant.now(); }
}

package com.marketplace.event;

import java.util.UUID;

public record OrderPlacedEvent(UUID eventId, Long orderId) {}

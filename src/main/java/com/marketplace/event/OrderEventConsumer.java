package com.marketplace.event;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.databind.ObjectMapper;

@Component
@ConditionalOnProperty(name = "marketplace.kafka.enabled", havingValue = "true", matchIfMissing = true)
public class OrderEventConsumer {
    private static final Logger log = LoggerFactory.getLogger(OrderEventConsumer.class);
    private final ConsumedEventRepository consumed;
    private final ObjectMapper json;
    public OrderEventConsumer(ConsumedEventRepository consumed, ObjectMapper json) {
        this.consumed = consumed; this.json = json;
    }

    @KafkaListener(topics = "${marketplace.kafka.topic}", groupId = "marketplace-notifications")
    @Transactional
    public void handle(String payload) {
        OrderPlacedEvent event = json.readValue(payload, OrderPlacedEvent.class);
        if (consumed.existsById(event.eventId())) return;
        // Demonstration side effect: store a receipt + log. Real email is deliberately omitted.
        consumed.saveAndFlush(new ConsumedEvent(event.eventId()));
        log.info("DEMO NOTIFICATION: order {} was placed (event {})", event.orderId(), event.eventId());
    }
}

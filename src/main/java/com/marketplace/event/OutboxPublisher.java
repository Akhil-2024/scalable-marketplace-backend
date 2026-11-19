package com.marketplace.event;

import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.databind.ObjectMapper;

@Component
@ConditionalOnProperty(name = "marketplace.kafka.enabled", havingValue = "true", matchIfMissing = true)
public class OutboxPublisher {
    private static final Logger log = LoggerFactory.getLogger(OutboxPublisher.class);
    private final OutboxRepository outbox;
    private final KafkaTemplate<String, String> kafka;
    private final ObjectMapper json;
    private final String topic;

    public OutboxPublisher(OutboxRepository outbox, KafkaTemplate<String, String> kafka,
                           ObjectMapper json, @Value("${marketplace.kafka.topic}") String topic) {
        this.outbox = outbox; this.kafka = kafka; this.json = json; this.topic = topic;
    }

    @Scheduled(fixedDelayString = "${marketplace.outbox.poll-ms:2000}")
    @Transactional
    public void flushOutbox() {
        for (OutboxEvent event : outbox.lockPendingBatch()) {
            try {
                String payload = json.writeValueAsString(new OrderPlacedEvent(event.getId(), event.getOrderId()));
                // Wait for the broker acknowledgement before marking the row published.
                kafka.send(topic, event.getOrderId().toString(), payload).get(5, TimeUnit.SECONDS);
                event.published();
            } catch (Exception e) {
                event.attempted();
                log.warn("Kafka unavailable for outbox event {}; will retry: {}", event.getId(), e.toString());
                break; // avoid blocking every pending event when Kafka is down
            }
        }
    }
}

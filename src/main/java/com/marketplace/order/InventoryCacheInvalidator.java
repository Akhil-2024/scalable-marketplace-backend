package com.marketplace.order;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

@Component
public class InventoryCacheInvalidator {
    private static final Logger log = LoggerFactory.getLogger(InventoryCacheInvalidator.class);
    private final CacheManager cacheManager;
    public InventoryCacheInvalidator(CacheManager cacheManager) { this.cacheManager = cacheManager; }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    public void onInventoryChanged(InventoryChangedEvent event) {
        try {
            Cache cache = cacheManager.getCache("products");
            if (cache != null) event.productIds().forEach(cache::evict);
        } catch (RuntimeException ex) {
            // A cache outage must not turn a COMMITTED order into an HTTP failure.
            log.warn("Redis invalidation failed; cached entries still expire by TTL", ex);
        }
    }
}

package com.marketplace.order;
import java.util.List;
public record InventoryChangedEvent(List<Long> productIds) {}

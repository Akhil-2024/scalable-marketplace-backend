package com.marketplace.order;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;

public record OrderResponse(Long id, String status, BigDecimal total,
                            Instant createdAt, List<Line> items) {
    public record Line(Long productId, String productName, int quantity, BigDecimal unitPrice) {}
    public static OrderResponse from(Order order) {
        return new OrderResponse(order.getId(), order.getStatus().name(), order.getTotal(),
                order.getCreatedAt(), order.getItems().stream().map(item ->
                    new Line(item.getProduct().getId(), item.getProduct().getName(),
                            item.getQuantity(), item.getUnitPrice())).toList());
    }
}

package com.marketplace.product;

import java.io.Serializable;
import java.math.BigDecimal;

// Serializable for the default Spring Redis cache value serializer.
public record ProductResponse(Long id, String name, String description,
                              BigDecimal price, int stock) implements Serializable {
    public static ProductResponse from(Product product) {
        return new ProductResponse(product.getId(), product.getName(), product.getDescription(),
                product.getPrice(), product.getStock());
    }
}

package com.marketplace.product;

import jakarta.persistence.*;
import java.math.BigDecimal;

@Entity
@Table(name = "products", indexes = @Index(name = "idx_product_active", columnList = "active"))
public class Product {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false, length = 160)
    private String name;
    @Column(nullable = false, length = 1000)
    private String description;
    @Column(nullable = false, precision = 12, scale = 2)
    private BigDecimal price;
    @Column(nullable = false)
    private int stock;
    @Column(nullable = false)
    private boolean active;

    protected Product() {}
    public Product(String name, String description, BigDecimal price, int stock) {
        this.name = name; this.description = description; this.price = price; this.stock = stock;
        this.active = true;
    }
    public Long getId() { return id; }
    public String getName() { return name; }
    public String getDescription() { return description; }
    public BigDecimal getPrice() { return price; }
    public int getStock() { return stock; }
    public boolean isActive() { return active; }
    public void update(String name, String description, BigDecimal price, int stock) {
        this.name = name; this.description = description; this.price = price; this.stock = stock;
    }
    public void decreaseStock(int amount) {
        if (amount < 1 || stock < amount) throw new com.marketplace.common.ConflictException("Insufficient stock: " + name);
        stock -= amount;
    }
}

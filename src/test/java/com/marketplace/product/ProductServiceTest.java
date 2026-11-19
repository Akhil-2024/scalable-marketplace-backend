package com.marketplace.product;

import com.marketplace.common.NotFoundException;
import java.math.BigDecimal;
import java.util.Optional;
import org.springframework.context.ApplicationEventPublisher;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class ProductServiceTest {
    @Mock ProductRepository products;
    @Mock ApplicationEventPublisher events;
    @InjectMocks ProductService service;

    @Test
    void missingProductThrows404DomainError() {
        when(products.findByIdAndActiveTrue(42L)).thenReturn(Optional.empty());
        assertThrows(NotFoundException.class, () -> service.get(42L));
    }

    @Test
    void productResponseHasCorrectValues() {
        Product product = new Product("Laptop", "16GB RAM", new BigDecimal("699.99"), 7);
        ProductResponse response = ProductResponse.from(product);
        assertEquals(7, response.stock());
        assertEquals(new BigDecimal("699.99"), response.price());
    }
}

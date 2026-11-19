package com.marketplace.order;

import com.marketplace.common.ConflictException;
import com.marketplace.event.OutboxRepository;
import com.marketplace.product.Product;
import com.marketplace.product.ProductRepository;
import com.marketplace.user.Role;
import com.marketplace.user.User;
import com.marketplace.user.UserRepository;
import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.context.ApplicationEventPublisher;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class OrderServiceTest {
    @Mock UserRepository users;
    @Mock ProductRepository products;
    @Mock OrderRepository orders;
    @Mock OutboxRepository outbox;
    @Mock ApplicationEventPublisher events;
    @InjectMocks OrderService service;

    @Test
    void insufficientStockPreventsOrderCreation() {
        User user = new User("buyer@example.com", "hash", Role.CUSTOMER);
        Product product = new Product("Camera", "Body", new BigDecimal("200.00"), 1);
        when(users.findByEmail("buyer@example.com")).thenReturn(Optional.of(user));
        when(products.lockActiveById(4L)).thenReturn(Optional.of(product));
        PlaceOrderRequest request = new PlaceOrderRequest(List.of(
                new PlaceOrderRequest.OrderLineRequest(4L, 2)));
        assertThrows(ConflictException.class, () -> service.place("buyer@example.com", request));
        verifyNoInteractions(orders, outbox);
        assertEquals(1, product.getStock());
    }

    @Test
    void productDecreasesInventoryWhenAvailable() {
        Product product = new Product("Keyboard", "Mechanical", new BigDecimal("50.00"), 5);
        product.decreaseStock(3);
        assertEquals(2, product.getStock());
    }
}

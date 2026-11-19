package com.marketplace.order;

import com.marketplace.common.NotFoundException;
import com.marketplace.event.OutboxEvent;
import com.marketplace.event.OutboxRepository;
import com.marketplace.product.Product;
import com.marketplace.product.ProductRepository;
import com.marketplace.user.User;
import com.marketplace.user.UserRepository;
import java.util.*;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderService {
    private final UserRepository users;
    private final ProductRepository products;
    private final OrderRepository orders;
    private final OutboxRepository outbox;
    private final ApplicationEventPublisher events;

    public OrderService(UserRepository users, ProductRepository products, OrderRepository orders,
                        OutboxRepository outbox, ApplicationEventPublisher events) {
        this.users = users; this.products = products; this.orders = orders;
        this.outbox = outbox; this.events = events;
    }

    @Transactional
    public OrderResponse place(String email, PlaceOrderRequest request) {
        User customer = users.findByEmail(email)
                .orElseThrow(() -> new NotFoundException("User not found"));

        // Sort by product ID so concurrent multi-product orders acquire locks in a consistent order.
        TreeMap<Long, Integer> requested = new TreeMap<>();
        for (PlaceOrderRequest.OrderLineRequest line : request.items()) {
            requested.merge(line.productId(), line.quantity(), (a, b) -> Math.addExact(a, b));
        }
        Order order = new Order(customer);
        for (Map.Entry<Long, Integer> line : requested.entrySet()) {
            Product product = products.lockActiveById(line.getKey())
                    .orElseThrow(() -> new NotFoundException("Product " + line.getKey() + " not found"));
            product.decreaseStock(line.getValue()); // rolls back on any failure
            order.addItem(new OrderItem(product, line.getValue(), product.getPrice()));
        }
        Order saved = orders.saveAndFlush(order);
        outbox.save(new OutboxEvent(saved.getId())); // same DB transaction as inventory/order
        events.publishEvent(new InventoryChangedEvent(List.copyOf(requested.keySet())));
        return OrderResponse.from(saved);
    }

    @Transactional(readOnly = true)
    public List<OrderResponse> mine(String email) {
        User customer = users.findByEmail(email)
                .orElseThrow(() -> new NotFoundException("User not found"));
        return orders.findTop50ByCustomerIdOrderByCreatedAtDesc(customer.getId())
                .stream().map(OrderResponse::from).toList();
    }
}

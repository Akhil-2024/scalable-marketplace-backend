package com.marketplace.product;

import com.marketplace.common.NotFoundException;
import com.marketplace.order.InventoryChangedEvent;
import java.util.List;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.data.domain.*;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ProductService {
    private final ProductRepository repository;
    private final ApplicationEventPublisher events;
    public ProductService(ProductRepository repository, ApplicationEventPublisher events) {
        this.repository = repository; this.events = events;
    }

    @Transactional
    public ProductResponse create(ProductRequest request) {
        Product entity = repository.save(new Product(request.name(), request.description(),
                request.price(), request.stock()));
        return ProductResponse.from(entity);
    }

    @Transactional(readOnly = true)
    public Page<ProductResponse> list(int page, int size) {
        int cappedSize = Math.min(Math.max(size, 1), 100);
        return repository.findByActiveTrue(PageRequest.of(Math.max(page, 0), cappedSize,
                Sort.by(Sort.Direction.ASC, "id"))).map(ProductResponse::from);
    }

    @Cacheable(cacheNames = "products", key = "#id")
    @Transactional(readOnly = true)
    public ProductResponse get(Long id) {
        return ProductResponse.from(repository.findByIdAndActiveTrue(id)
                .orElseThrow(() -> new NotFoundException("Product not found")));
    }

    @Transactional
    public ProductResponse update(Long id, ProductRequest request) {
        Product product = repository.lockActiveById(id)
                .orElseThrow(() -> new NotFoundException("Product not found"));
        product.update(request.name(), request.description(), request.price(), request.stock());
        events.publishEvent(new InventoryChangedEvent(List.of(id)));
        return ProductResponse.from(product);
    }
}

package com.marketplace.order;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.util.List;

public record PlaceOrderRequest(@NotEmpty @Valid List<OrderLineRequest> items) {
    public record OrderLineRequest(@NotNull @Positive Long productId,
                                   @NotNull @Positive Integer quantity) {}
}

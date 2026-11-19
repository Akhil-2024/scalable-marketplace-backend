package com.marketplace.auth;

public record AuthResponse(String accessToken, String tokenType, String role) {}

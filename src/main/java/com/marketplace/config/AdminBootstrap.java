package com.marketplace.config;

import com.marketplace.user.Role;
import com.marketplace.user.User;
import com.marketplace.user.UserRepository;
import java.util.Locale;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.crypto.password.PasswordEncoder;

@Configuration
public class AdminBootstrap {
    @Bean
    CommandLineRunner bootstrapAdmin(UserRepository users, PasswordEncoder encoder,
            @Value("${marketplace.bootstrap-admin.email:}") String adminEmail,
            @Value("${marketplace.bootstrap-admin.password:}") String adminPassword) {
        return args -> {
            if (adminEmail.isBlank() && adminPassword.isBlank()) return;
            if (adminEmail.isBlank() || adminPassword.length() < 12) {
                throw new IllegalArgumentException("Admin email and password (minimum 12 characters) are required together");
            }
            String normalized = adminEmail.trim().toLowerCase(Locale.ROOT);
            if (!users.existsByEmail(normalized)) {
                users.save(new User(normalized, encoder.encode(adminPassword), Role.ADMIN));
            }
        };
    }
}

package com.scmplatform.app.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestClient;

@Configuration
public class PythonRuntimeConfig {

    @Bean
    public RestClient pythonRuntimeRestClient(
            @Value("${platform.python-runtime.base-url}") String baseUrl,
            @Value("${platform.python-runtime.api-key}") String apiKey) {
        return RestClient.builder()
                .baseUrl(baseUrl)
                .defaultHeader("X-Internal-Api-Key", apiKey)
                .build();
    }
}

package com.scmplatform.app.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

import java.net.http.HttpClient;

@Configuration
public class PythonRuntimeConfig {

    @Bean
    public RestClient pythonRuntimeRestClient(
            @Value("${platform.python-runtime.base-url}") String baseUrl,
            @Value("${platform.python-runtime.api-key}") String apiKey) {
        // Explicit HTTP/1.1: the default JdkClientHttpRequestFactory's
        // HttpClient prefers HTTP/2, and against uvicorn (HTTP/1.1 only,
        // plaintext, no h2c upgrade) that preference silently drops the
        // request body on POSTs -- python-runtime then sees an empty body
        // and rejects it with 422. GETs have no body, so they're unaffected
        // and worked fine, which is what made this easy to miss.
        HttpClient httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .build();
        return RestClient.builder()
                .baseUrl(baseUrl)
                .defaultHeader("X-Internal-Api-Key", apiKey)
                .requestFactory(new JdkClientHttpRequestFactory(httpClient))
                .build();
    }
}

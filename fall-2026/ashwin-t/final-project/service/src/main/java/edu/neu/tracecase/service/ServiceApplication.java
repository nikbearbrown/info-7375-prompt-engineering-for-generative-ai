package edu.neu.tracecase.service;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * One jar, two roles.
 *
 * <pre>
 *   TRACECASE_ROLE=api    ./service   HTTP: GET/POST /price/{id}
 *   TRACECASE_ROLE=worker ./service   drains the Redis price-update queue
 * </pre>
 *
 * Both write into the same run folder, in the shapes CONTRACT.md 2.6 fixes.
 */
@SpringBootApplication
public class ServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(ServiceApplication.class, args);
    }
}

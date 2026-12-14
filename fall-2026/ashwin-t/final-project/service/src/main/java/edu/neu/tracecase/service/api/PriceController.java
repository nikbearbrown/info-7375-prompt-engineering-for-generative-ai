package edu.neu.tracecase.service.api;

import edu.neu.tracecase.service.config.ServiceProperties;
import edu.neu.tracecase.service.domain.PriceService;
import edu.neu.tracecase.service.evidence.JsonLogger;
import edu.neu.tracecase.service.evidence.Tracing;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.context.Scope;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

/**
 * The HTTP half of the demo: read a price, enqueue a price update.
 *
 * <p>Two endpoints. {@code GET /price/{id}} is the read-through path that goes
 * wrong; {@code POST /price/{id}} is how a demo puts work on the worker's
 * queue. Anything else would be another feature to keep working while the
 * service is being deliberately broken.
 *
 * <p>Each request opens one root span, so a trace file is one request from
 * start to finish -- which is the unit the agent's {@code query_traces} reads.
 */
@RestController
@ConditionalOnProperty(name = "tracecase.role", havingValue = "api", matchIfMissing = true)
public class PriceController {

    private final PriceService prices;
    private final StringRedisTemplate redis;
    private final ServiceProperties props;
    private final JsonLogger log;
    private final Tracing tracing;

    public PriceController(PriceService prices,
                           StringRedisTemplate redis,
                           ServiceProperties props,
                           JsonLogger log,
                           Tracing tracing) {
        this.prices = prices;
        this.redis = redis;
        this.props = props;
        this.log = log;
        this.tracing = tracing;
    }

    @GetMapping("/price/{id}")
    public ResponseEntity<Map<String, Object>> get(@PathVariable("id") String id) {
        String requestId = "req-" + UUID.randomUUID().toString().substring(0, 8);
        Span span = tracing.start("GET /price/{id}", "api");
        try (Scope ignored = span.makeCurrent()) {
            span.setAttribute("sku", id);
            span.setAttribute("request_id", requestId);
            log.info("request start", JsonLogger.fields(
                    "route", "GET /price/{id}", "sku", id, "request_id", requestId));

            Optional<PriceService.PriceView> view = prices.read(id);
            if (view.isEmpty()) {
                span.setAttribute("status", 404);
                log.warn("request end", JsonLogger.fields(
                        "route", "GET /price/{id}", "sku", id,
                        "request_id", requestId, "status", 404));
                return ResponseEntity.status(HttpStatus.NOT_FOUND)
                        .body(error("unknown sku", id));
            }

            Map<String, Object> body = new LinkedHashMap<>();
            body.put("sku", view.get().sku());
            body.put("price", view.get().price());
            body.put("source", view.get().source());
            span.setAttribute("status", 200);
            span.setAttribute("source", view.get().source());
            span.setAttribute("price", view.get().price());
            log.info("request end", JsonLogger.fields(
                    "route", "GET /price/{id}", "sku", id, "request_id", requestId,
                    "status", 200, "price", view.get().price(),
                    "source", view.get().source()));
            return ResponseEntity.ok(body);
        } catch (RuntimeException e) {
            // The connection-pool fault surfaces here, as a real one would: the
            // read never gets a connection and the request fails with whatever
            // Hikari threw. The exception type and message are the evidence.
            span.setAttribute("status", 500);
            span.setAttribute("error", true);
            log.error("request failed", JsonLogger.fields(
                    "route", "GET /price/{id}", "sku", id, "request_id", requestId,
                    "status", 500,
                    "error_class", e.getClass().getName(),
                    "error", String.valueOf(rootMessage(e))));
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                    .body(error(e.getClass().getSimpleName(), id));
        } finally {
            span.end();
        }
    }

    /** Enqueue a price update for the worker. Body: {@code {"price":"24.99"}}. */
    @PostMapping("/price/{id}")
    public ResponseEntity<Map<String, Object>> enqueue(@PathVariable("id") String id,
                                                       @RequestBody Map<String, Object> body) {
        String requestId = "req-" + UUID.randomUUID().toString().substring(0, 8);
        Span span = tracing.start("POST /price/{id}", "api");
        try (Scope ignored = span.makeCurrent()) {
            span.setAttribute("sku", id);
            span.setAttribute("request_id", requestId);

            BigDecimal price;
            try {
                price = new BigDecimal(String.valueOf(body.get("price")));
            } catch (NumberFormatException e) {
                span.setAttribute("status", 400);
                log.warn("bad price update request", JsonLogger.fields(
                        "sku", id, "request_id", requestId,
                        "body_price", String.valueOf(body.get("price"))));
                return ResponseEntity.badRequest().body(error("price must be a number", id));
            }

            long depth = push(id, price);
            span.setAttribute("status", 202);
            span.setAttribute("queue_depth", depth);
            log.info("price update enqueued", JsonLogger.fields(
                    "sku", id, "new", price.toPlainString(),
                    "queue", props.getQueue(), "queue_depth", depth,
                    "request_id", requestId));

            Map<String, Object> ok = new LinkedHashMap<>();
            ok.put("sku", id);
            ok.put("queued_price", price.toPlainString());
            ok.put("queue_depth", depth);
            return ResponseEntity.accepted().body(ok);
        } finally {
            span.end();
        }
    }

    private long push(String sku, BigDecimal price) {
        Span span = tracing.start("queue.push", "api");
        try (Scope ignored = span.makeCurrent()) {
            String message = "{\"sku\":\"" + sku + "\",\"price\":\"" + price.toPlainString() + "\"}";
            Long depth = redis.opsForList().leftPush(props.getQueue(), message);
            long size = depth == null ? -1 : depth;
            span.setAttribute("queue", props.getQueue());
            span.setAttribute("queue_depth", size);
            return size;
        } finally {
            span.end();
        }
    }

    private static Map<String, Object> error(String message, String sku) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("error", message);
        body.put("sku", sku);
        return body;
    }

    private static String rootMessage(Throwable e) {
        Throwable cursor = e;
        while (cursor.getCause() != null && cursor.getCause() != cursor) {
            cursor = cursor.getCause();
        }
        return cursor.getMessage();
    }
}

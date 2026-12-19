package edu.neu.tracecase.service.worker;

import com.fasterxml.jackson.databind.ObjectMapper;
import edu.neu.tracecase.service.config.ServiceProperties;
import edu.neu.tracecase.service.domain.PriceService;
import edu.neu.tracecase.service.evidence.JsonLogger;
import edu.neu.tracecase.service.evidence.Tracing;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.context.Scope;
import jakarta.annotation.PreDestroy;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.time.Duration;
import java.util.Map;

/**
 * The background half of the demo: drain the Redis queue, apply price updates.
 *
 * <p>Redis is both the cache and the queue here. That is not a shortcut for its
 * own sake -- it means one dependency can produce two different failure
 * families (a stale key and a growing list), which is what the fault catalogue
 * needs from a service this small.
 *
 * <p>Only runs when {@code tracecase.role=worker}. The same jar is the API
 * under {@code tracecase.role=api}, so the two roles can be started, stopped
 * and broken independently while sharing one run folder.
 */
@Component
@ConditionalOnProperty(name = "tracecase.role", havingValue = "worker")
public class PriceWorker implements ApplicationRunner {

    private static final ObjectMapper MAPPER = new ObjectMapper();

    private final PriceService prices;
    private final StringRedisTemplate redis;
    private final ServiceProperties props;
    private final JsonLogger log;
    private final Tracing tracing;

    private volatile boolean running = true;
    private Thread thread;

    public PriceWorker(PriceService prices,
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

    @Override
    public void run(ApplicationArguments args) {
        thread = new Thread(this::loop, "price-worker");
        // Daemon: the demo is stopped with a signal and should not hang waiting
        // for a blocking pop to time out.
        thread.setDaemon(true);
        thread.start();
        log.info("worker started", JsonLogger.fields(
                "queue", props.getQueue(), "version", props.getVersion()));
    }

    /**
     * How long the blocking pop waits on an empty queue.
     *
     * <p>MUST STAY BELOW spring.data.redis.timeout. Both were two seconds
     * until 2026-12-19, so on an idle queue the server-side wait and the
     * client-side command timeout expired together and the client usually won:
     * every couple of seconds the worker logged "worker error /
     * org.springframework.dao.QueryTimeoutException" at level ERROR against a
     * Redis that was healthy the whole time. 17 of the first 27 lines of a live
     * worker.log were that. logs/worker.log is evidence the agent reads, and
     * the comment below -- that an idle worker should be silent so a demo's log
     * is all signal -- was exactly inverted in practice.
     */
    private static final Duration POP_TIMEOUT = Duration.ofSeconds(2);

    private void loop() {
        while (running) {
            try {
                // Blocking pop with a short timeout rather than a poll loop:
                // an idle worker should be silent in the log, so that a demo's
                // log file is all signal.
                String message = redis.opsForList().rightPop(props.getQueue(), POP_TIMEOUT);
                if (message == null) {
                    continue;
                }
                handle(message);
            } catch (Exception e) {
                log.error("worker error", JsonLogger.fields(
                        "error_class", e.getClass().getName(),
                        "error", String.valueOf(e.getMessage())));
                sleep(1000);
            }
        }
    }

    private void handle(String message) throws Exception {
        Span span = tracing.start("worker.price.update", "worker");
        try (Scope ignored = span.makeCurrent()) {
            Map<?, ?> parsed = MAPPER.readValue(message, Map.class);
            String sku = String.valueOf(parsed.get("sku"));
            BigDecimal price = new BigDecimal(String.valueOf(parsed.get("price")));
            long depth = depth();
            span.setAttribute("sku", sku);
            span.setAttribute("new", price.toPlainString());
            span.setAttribute("queue_depth", depth);

            log.info("price update dequeued", JsonLogger.fields(
                    "sku", sku, "new", price.toPlainString(),
                    "queue", props.getQueue(), "queue_depth", depth));

            // The queue-backlog fault: each message costs this much, so the
            // list grows while the worker looks busy and healthy.
            long backlogMs = props.getFaults().getQueueBacklogMs();
            if (backlogMs > 0) {
                sleep(backlogMs);
            }

            prices.applyUpdate(sku, price);
        } finally {
            span.end();
        }
    }

    private long depth() {
        Long size = redis.opsForList().size(props.getQueue());
        return size == null ? -1 : size;
    }

    private static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    @PreDestroy
    public void stop() {
        running = false;
        if (thread != null) {
            thread.interrupt();
        }
        log.info("worker stopped", JsonLogger.fields("queue", props.getQueue()));
    }
}

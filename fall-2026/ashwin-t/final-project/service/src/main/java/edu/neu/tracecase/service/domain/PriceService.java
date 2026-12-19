package edu.neu.tracecase.service.domain;

import edu.neu.tracecase.service.config.ServiceProperties;
import edu.neu.tracecase.service.evidence.JsonLogger;
import edu.neu.tracecase.service.evidence.Tracing;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.context.Scope;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.datasource.DataSourceUtils;
import org.springframework.stereotype.Service;

import javax.sql.DataSource;

import java.math.BigDecimal;
import java.sql.Connection;
import java.time.Duration;
import java.time.Instant;
import java.util.Optional;

/**
 * Cache-aside price reads and writes: Redis in front of Postgres.
 *
 * <p>Read path: look in Redis, fall through to Postgres on a miss, write the
 * value back with a TTL. Write path (the worker's): update Postgres, then
 * invalidate the key. The bug the demo is built around is the write path
 * skipping that invalidation.
 *
 * <p><b>Faults do not announce themselves.</b> No log line and no span
 * attribute here says "a fault is injected". A slow query logs as a slow query
 * and a skipped invalidation logs the reason a real service would log. If the
 * evidence carried a {@code fault: true} flag the agent would not be
 * diagnosing anything, and the evaluation in CONTRACT.md 5 would measure
 * nothing. The one exception is the bad-config deploy, which writes a deploy
 * record -- because a real config change really does leave one.
 */
@Service
public class PriceService {

    private final ProductRepository products;
    private final StringRedisTemplate redis;
    private final ServiceProperties props;
    private final JsonLogger log;
    private final Tracing tracing;
    private final DataSource dataSource;

    public PriceService(ProductRepository products,
                        StringRedisTemplate redis,
                        ServiceProperties props,
                        JsonLogger log,
                        Tracing tracing,
                        DataSource dataSource) {
        this.products = products;
        this.redis = redis;
        this.props = props;
        this.log = log;
        this.tracing = tracing;
        this.dataSource = dataSource;
    }

    public record PriceView(String sku, String price, String source) {
    }

    /** Key the demo talks about out loud: {@code price:sku-884}. */
    public String key(String sku) {
        return "price:" + sku;
    }

    private String writtenAtKey(String sku) {
        return key(sku) + ":written_at";
    }

    /** The read path behind {@code GET /price/{id}}. */
    public Optional<PriceView> read(String sku) {
        String cached = cacheGet(sku);
        if (cached != null) {
            return Optional.of(new PriceView(sku, cached, "cache"));
        }
        Optional<Product> found = dbLookup(sku);
        if (found.isEmpty()) {
            log.warn("price not found", JsonLogger.fields("sku", sku));
            return Optional.empty();
        }
        String price = found.get().getPrice().toPlainString();
        cachePut(sku, price);
        return Optional.of(new PriceView(sku, price, "db"));
    }

    private String cacheGet(String sku) {
        Span span = tracing.start("cache.get", "api");
        try (Scope ignored = span.makeCurrent()) {
            String value = redis.opsForValue().get(key(sku));
            long ageSeconds = cachedAgeSeconds(sku);
            span.setAttribute("key", key(sku));
            span.setAttribute("hit", value != null);
            if (value != null) {
                span.setAttribute("age_s", ageSeconds);
                log.info("cache hit", JsonLogger.fields(
                        "key", key(sku), "value", value, "age_s", ageSeconds));
            } else {
                log.info("cache miss", JsonLogger.fields("key", key(sku)));
            }
            return value;
        } finally {
            span.end();
        }
    }

    private long cachedAgeSeconds(String sku) {
        String writtenAt = redis.opsForValue().get(writtenAtKey(sku));
        if (writtenAt == null) {
            return -1;
        }
        try {
            return Instant.now().getEpochSecond() - Long.parseLong(writtenAt);
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    private Optional<Product> dbLookup(String sku) {
        Span span = tracing.start("db.price.lookup", "api");
        try (Scope ignored = span.makeCurrent()) {
            span.setAttribute("sku", sku);
            span.setAttribute("db.statement", "select price from products where sku = ?");
            injectQueryLatency();
            Optional<Product> found = products.findById(sku);
            found.ifPresent(p -> span.setAttribute("price", p.getPrice().toPlainString()));
            return found;
        } finally {
            span.end();
        }
    }

    /**
     * The slow-query fault. A sleep inside the DB span, so the span's
     * duration_ms carries the symptom and nothing labels it as injected.
     *
     * <p>THE SLEEP HOLDS A POOLED CONNECTION, and that is not decoration.
     * Until 2026-12-19 this was a bare {@code Thread.sleep}, which runs before
     * any connection is borrowed -- {@code open-in-view} is false, so nothing
     * else holds one either. A slow query that holds no connection cannot
     * starve a pool, so fault 3 in service/README.md could not fire however
     * small the pool was set: verified live with maximumPoolSize=1,
     * connectionTimeout=250 and 20 concurrent cold reads, which produced zero
     * errors. Holding the connection for the duration of the injected latency
     * is what makes a slow query behave like a slow query.
     *
     * <p>{@link DataSourceUtils#getConnection} rather than
     * {@code dataSource.getConnection()} on purpose: it translates Hikari's
     * timeout into {@code CannotGetJdbcConnectionException}, which is the
     * error class service/README.md tells a reader to look for.
     */
    private void injectQueryLatency() {
        long ms = props.getFaults().getSlowQueryMs();
        if (ms <= 0) {
            return;
        }
        Connection held = DataSourceUtils.getConnection(dataSource);
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } finally {
            DataSourceUtils.releaseConnection(held, dataSource);
        }
    }

    private void cachePut(String sku, String price) {
        Span span = tracing.start("cache.set", "api");
        try (Scope ignored = span.makeCurrent()) {
            long ttl = props.effectiveTtlSeconds();
            Duration duration = Duration.ofSeconds(ttl);
            redis.opsForValue().set(key(sku), price, duration);
            redis.opsForValue().set(
                    writtenAtKey(sku), String.valueOf(Instant.now().getEpochSecond()), duration);
            span.setAttribute("key", key(sku));
            span.setAttribute("ttl_s", ttl);
            log.info("cache fill", JsonLogger.fields(
                    "key", key(sku), "value", price, "ttl_s", ttl));
        } finally {
            span.end();
        }
    }

    /**
     * The worker's write path: Postgres first, then the invalidation that the
     * stale-cache fault removes.
     */
    public void applyUpdate(String sku, BigDecimal newPrice) {
        String old = dbWrite(sku, newPrice);
        invalidate(sku, old, newPrice);
    }

    private String dbWrite(String sku, BigDecimal newPrice) {
        Span span = tracing.start("db.price.write", "worker");
        try (Scope ignored = span.makeCurrent()) {
            span.setAttribute("sku", sku);
            injectQueryLatency();
            Product product = products.findById(sku).orElse(null);
            if (product == null) {
                span.setAttribute("found", false);
                log.warn("price update skipped, unknown sku", JsonLogger.fields("sku", sku));
                return null;
            }
            String old = product.getPrice().toPlainString();
            product.setPrice(newPrice);
            products.save(product);
            span.setAttribute("old", old);
            span.setAttribute("new", newPrice.toPlainString());
            log.info("price update applied", JsonLogger.fields(
                    "sku", sku, "old", old, "new", newPrice.toPlainString()));
            return old;
        } finally {
            span.end();
        }
    }

    private void invalidate(String sku, String old, BigDecimal newPrice) {
        Span span = tracing.start("cache.invalidate", "worker");
        try (Scope ignored = span.makeCurrent()) {
            span.setAttribute("key", key(sku));
            if (props.getFaults().isStaleCache()) {
                // The fault. The service believes the TTL will handle it, which
                // is the mistake a real cache-aside bug makes.
                span.setAttribute("evicted", false);
                log.info("cache invalidate skipped", JsonLogger.fields(
                        "key", key(sku),
                        "reason", "ttl policy, invalidate-on-write disabled in "
                                + props.getVersion()));
                return;
            }
            redis.delete(key(sku));
            redis.delete(writtenAtKey(sku));
            span.setAttribute("evicted", true);
            log.info("cache invalidated", JsonLogger.fields(
                    "key", key(sku), "old", String.valueOf(old),
                    "new", newPrice.toPlainString()));
        } finally {
            span.end();
        }
    }
}

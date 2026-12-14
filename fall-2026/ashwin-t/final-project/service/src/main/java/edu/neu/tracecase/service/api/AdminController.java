package edu.neu.tracecase.service.api;

import edu.neu.tracecase.service.config.ServiceProperties;
import edu.neu.tracecase.service.evidence.DeployLog;
import edu.neu.tracecase.service.evidence.JsonLogger;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.net.InetAddress;
import java.net.UnknownHostException;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Arms and disarms faults on a running process, without an edit or a restart.
 *
 * <p><b>Loopback only.</b> Every method checks that the peer address is a
 * loopback address and returns 403 otherwise. This endpoint changes how the
 * service behaves and writes deploy records; it is a demo switchboard, not an
 * API, and it must not be reachable from anywhere but the machine it runs on.
 * The check is on the socket's own remote address and deliberately ignores
 * {@code X-Forwarded-For}, which a caller can set to anything it likes.
 *
 * <p>Faults that need a restart -- the connection-pool size, which Hikari reads
 * once at startup -- are not settable here. See service/README.md for which is
 * which; this endpoint will say so rather than pretend.
 */
@RestController
@RequestMapping("/admin")
public class AdminController {

    private final ServiceProperties props;
    private final JsonLogger log;
    private final DeployLog deploys;

    public AdminController(ServiceProperties props, JsonLogger log, DeployLog deploys) {
        this.props = props;
        this.log = log;
        this.deploys = deploys;
    }

    @GetMapping("/faults")
    public ResponseEntity<Map<String, Object>> show(HttpServletRequest request) {
        if (!isLoopback(request)) {
            return forbidden();
        }
        return ResponseEntity.ok(state());
    }

    /**
     * Body keys, all optional: {@code stale_cache}, {@code slow_query_ms},
     * {@code queue_backlog_ms}, {@code bad_config}, {@code cache_ttl_seconds}.
     */
    @PostMapping("/faults")
    public ResponseEntity<Map<String, Object>> set(HttpServletRequest request,
                                                   @RequestBody Map<String, Object> body) {
        if (!isLoopback(request)) {
            return forbidden();
        }
        ServiceProperties.Faults faults = props.getFaults();

        if (body.containsKey("stale_cache")) {
            faults.setStaleCache(asBoolean(body.get("stale_cache")));
        }
        if (body.containsKey("slow_query_ms")) {
            faults.setSlowQueryMs(asLong(body.get("slow_query_ms"), faults.getSlowQueryMs()));
        }
        if (body.containsKey("queue_backlog_ms")) {
            faults.setQueueBacklogMs(
                    asLong(body.get("queue_backlog_ms"), faults.getQueueBacklogMs()));
        }
        if (body.containsKey("cache_ttl_seconds")) {
            props.setCacheTtlSeconds(
                    asLong(body.get("cache_ttl_seconds"), props.getCacheTtlSeconds()));
        }
        if (body.containsKey("bad_config")) {
            boolean on = asBoolean(body.get("bad_config"));
            boolean was = faults.isBadConfig();
            faults.setBadConfig(on);
            if (on && !was) {
                // A config change that leaves a deploy record, which is the
                // only honest way for the agent to be able to find it.
                deploys.append("api",
                        "price cache ttl " + props.getCacheTtlSeconds() + "s -> "
                                + faults.getBadConfigTtlSeconds()
                                + "s, invalidate-on-write removed",
                        props.getVersion());
            }
        }

        log.info("admin fault state changed", new LinkedHashMap<>(state()));
        return ResponseEntity.ok(state());
    }

    private Map<String, Object> state() {
        ServiceProperties.Faults faults = props.getFaults();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("role", props.getRole());
        out.put("version", props.getVersion());
        out.put("cache_ttl_seconds", props.getCacheTtlSeconds());
        out.put("effective_ttl_seconds", props.effectiveTtlSeconds());
        out.put("stale_cache", faults.isStaleCache());
        out.put("slow_query_ms", faults.getSlowQueryMs());
        out.put("queue_backlog_ms", faults.getQueueBacklogMs());
        out.put("bad_config", faults.isBadConfig());
        out.put("restart_only", "pool_size, pool_timeout_ms (Hikari reads them once)");
        return out;
    }

    private static ResponseEntity<Map<String, Object>> forbidden() {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("error", "admin endpoints are loopback-only");
        return ResponseEntity.status(HttpStatus.FORBIDDEN).body(body);
    }

    private static boolean isLoopback(HttpServletRequest request) {
        try {
            return InetAddress.getByName(request.getRemoteAddr()).isLoopbackAddress();
        } catch (UnknownHostException e) {
            return false;
        }
    }

    private static boolean asBoolean(Object value) {
        return value instanceof Boolean b ? b : Boolean.parseBoolean(String.valueOf(value));
    }

    private static long asLong(Object value, long fallback) {
        if (value instanceof Number n) {
            return n.longValue();
        }
        try {
            return Long.parseLong(String.valueOf(value));
        } catch (NumberFormatException e) {
            return fallback;
        }
    }
}

package edu.neu.tracecase.service.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Everything about this service that a demo needs to change without editing
 * code: which role to run, where evidence goes, and which faults are armed.
 *
 * <p>The fault switches live here rather than in the code they affect so that
 * there is exactly one list of ways this service can be broken. Every one of
 * them is bound to an environment variable in application.yml and documented
 * with its exact command in service/README.md.
 *
 * <p>The nested {@code faults} object is mutable at runtime: AdminController
 * flips these fields so a fault can be armed and disarmed mid-run against a
 * live process. That is also why the fields are plain and not {@code final}.
 */
@ConfigurationProperties(prefix = "tracecase")
public class ServiceProperties {

    /** Run folder for logs/, traces/ and deploys/. See RunDir. */
    private String runDir = "out/run";

    /** "api" or "worker". Chooses which half of the service this process is. */
    private String role = "api";

    /** Reported in deploy records. */
    private String version = "1.0.0";

    /** Redis list used as the price-update queue. */
    private String queue = "price-updates";

    /** Cache TTL in seconds for price:<id> keys. */
    private long cacheTtlSeconds = 60;

    /** Append a deploy record when this process starts. */
    private boolean recordStartupDeploy = true;

    private final Faults faults = new Faults();

    public static class Faults {

        /**
         * Stale cache: the worker stops invalidating {@code price:<id>} after a
         * write, so reads keep serving the old value until the TTL expires.
         * Usually paired with a long TTL.
         */
        private boolean staleCache = false;

        /** Slow query: milliseconds of latency injected into the DB read. */
        private long slowQueryMs = 0;

        /**
         * Queue backlog: the worker sleeps this many milliseconds per message,
         * so the Redis list grows faster than it drains.
         */
        private long queueBacklogMs = 0;

        /**
         * Bad config deploy: load a wrong cache TTL and write a deploy record
         * saying so. The symptom is stale prices; the evidence that explains it
         * is the deploy entry, which is the point of the scenario.
         */
        private boolean badConfig = false;

        /** TTL the bad-config deploy switches to. */
        private long badConfigTtlSeconds = 3600;

        public boolean isStaleCache() {
            return staleCache;
        }

        public void setStaleCache(boolean staleCache) {
            this.staleCache = staleCache;
        }

        public long getSlowQueryMs() {
            return slowQueryMs;
        }

        public void setSlowQueryMs(long slowQueryMs) {
            this.slowQueryMs = slowQueryMs;
        }

        public long getQueueBacklogMs() {
            return queueBacklogMs;
        }

        public void setQueueBacklogMs(long queueBacklogMs) {
            this.queueBacklogMs = queueBacklogMs;
        }

        public boolean isBadConfig() {
            return badConfig;
        }

        public void setBadConfig(boolean badConfig) {
            this.badConfig = badConfig;
        }

        public long getBadConfigTtlSeconds() {
            return badConfigTtlSeconds;
        }

        public void setBadConfigTtlSeconds(long badConfigTtlSeconds) {
            this.badConfigTtlSeconds = badConfigTtlSeconds;
        }
    }

    public String getRunDir() {
        return runDir;
    }

    public void setRunDir(String runDir) {
        this.runDir = runDir;
    }

    public String getRole() {
        return role;
    }

    public void setRole(String role) {
        this.role = role;
    }

    public String getVersion() {
        return version;
    }

    public void setVersion(String version) {
        this.version = version;
    }

    public String getQueue() {
        return queue;
    }

    public void setQueue(String queue) {
        this.queue = queue;
    }

    public long getCacheTtlSeconds() {
        return cacheTtlSeconds;
    }

    public void setCacheTtlSeconds(long cacheTtlSeconds) {
        this.cacheTtlSeconds = cacheTtlSeconds;
    }

    public boolean isRecordStartupDeploy() {
        return recordStartupDeploy;
    }

    public void setRecordStartupDeploy(boolean recordStartupDeploy) {
        this.recordStartupDeploy = recordStartupDeploy;
    }

    public Faults getFaults() {
        return faults;
    }

    /** The TTL actually in force, after the bad-config fault has had its say. */
    public long effectiveTtlSeconds() {
        return faults.isBadConfig() ? faults.getBadConfigTtlSeconds() : cacheTtlSeconds;
    }

    public boolean isWorker() {
        return "worker".equalsIgnoreCase(role);
    }
}

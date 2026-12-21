package edu.neu.tracecase.service.evidence;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Instant;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;

/**
 * The run folder this service writes its evidence into.
 *
 * <p>CONTRACT.md 2.6 fixes the layout exactly:
 *
 * <pre>
 *   logs/&lt;service&gt;.log        JSONL, one object per line
 *   traces/&lt;trace_id&gt;.json    one object per trace
 *   deploys/deploys.json       one JSON array
 * </pre>
 *
 * <p>Nothing else goes in here. The investigating agent reads this folder and
 * only this folder, so a stray file is not harmless clutter -- it is an input
 * the agent was never built to understand.
 */
public final class RunDir {

    /** Overrides the run folder. Set by scripts/service-up.sh. */
    public static final String ENV = "TRACECASE_RUN_DIR";

    /** Used when neither the env var nor configuration says otherwise. */
    public static final String DEFAULT = "out/run";

    private final Path root;

    private RunDir(Path root) {
        this.root = root;
    }

    /**
     * Resolve the run folder and create its three subfolders.
     *
     * @param configured an explicit path, or null/blank to fall back to
     *                   {@code $TRACECASE_RUN_DIR} and then to {@link #DEFAULT}
     */
    public static RunDir resolve(String configured) {
        String chosen = firstNonBlank(configured, System.getenv(ENV), DEFAULT);
        Path path = Paths.get(chosen).toAbsolutePath().normalize();
        try {
            Files.createDirectories(path.resolve("logs"));
            Files.createDirectories(path.resolve("traces"));
            Files.createDirectories(path.resolve("deploys"));
        } catch (IOException e) {
            throw new UncheckedIOException("cannot create run folder " + path, e);
        }
        return new RunDir(path);
    }

    public Path root() {
        return root;
    }

    /** {@code logs/<service>.log} -- the file a log locator names. */
    public Path logFile(String service) {
        return root.resolve("logs").resolve(service + ".log");
    }

    /** {@code traces/<trace_id>.json}. */
    public Path traceFile(String traceId) {
        return root.resolve("traces").resolve(traceId + ".json");
    }

    /** {@code deploys/deploys.json}. */
    public Path deploysFile() {
        return root.resolve("deploys").resolve("deploys.json");
    }

    /**
     * "2026-12-14T18:30:02Z".
     *
     * <p>CONTRACT.md 2 fixes UTC ISO-8601 with a Z and no fractional seconds.
     * The width has to be constant: agent/tools/read_deploys.py compares these
     * timestamps as plain strings, which is only chronological if every stamp
     * is the same shape. Truncating to seconds is what makes that true, so it
     * is a requirement and not a cosmetic choice.
     */
    public static String iso(Instant instant) {
        return DateTimeFormatter.ISO_INSTANT.format(instant.truncatedTo(ChronoUnit.SECONDS));
    }

    public static String nowIso() {
        return iso(Instant.now());
    }

    private static String firstNonBlank(String... candidates) {
        for (String candidate : candidates) {
            if (candidate != null && !candidate.trim().isEmpty()) {
                return candidate.trim();
            }
        }
        return DEFAULT;
    }
}

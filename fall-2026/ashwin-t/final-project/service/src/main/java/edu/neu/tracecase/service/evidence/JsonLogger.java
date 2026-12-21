package edu.neu.tracecase.service.evidence;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Writes {@code logs/<service>.log} as JSONL.
 *
 * <p>CONTRACT.md 2.6: one object per line, keys {@code ts, level, service,
 * msg, fields}. CONTRACT.md 2 adds "keys in the order given", so the record is
 * assembled in a {@link LinkedHashMap} in that order and never from a POJO
 * whose field order a later edit could shuffle.
 *
 * <p>A log line's locator is {@code {"file":"logs/api.log","line":N}} with N
 * 1-based, and the agent's checker re-reads that line and compares a sha256 of
 * the exact bytes. Two consequences this class has to honour:
 *
 * <ul>
 *   <li>Exactly one '\n' terminates every line, and nothing else ever writes
 *       to the file -- a blank or partial line shifts every line number after
 *       it and silently invalidates citations already made.
 *   <li>Lines are appended under a lock and flushed immediately. Two threads
 *       interleaving half-lines would corrupt a locator that already resolved.
 * </ul>
 */
public final class JsonLogger {

    private static final ObjectMapper MAPPER = new ObjectMapper();

    private final String service;
    private final Path file;
    private final Object lock = new Object();

    public JsonLogger(RunDir runDir, String service) {
        this.service = service;
        this.file = runDir.logFile(service);
    }

    public void info(String msg, Map<String, Object> fields) {
        log("info", msg, fields);
    }

    public void warn(String msg, Map<String, Object> fields) {
        log("warn", msg, fields);
    }

    public void error(String msg, Map<String, Object> fields) {
        log("error", msg, fields);
    }

    public void log(String level, String msg, Map<String, Object> fields) {
        log(Instant.now(), level, msg, fields);
    }

    /** Explicit-clock overload, so a test can pin the timestamp. */
    public void log(Instant at, String level, String msg, Map<String, Object> fields) {
        Map<String, Object> record = new LinkedHashMap<>();
        record.put("ts", RunDir.iso(at));
        record.put("level", level);
        record.put("service", service);
        record.put("msg", msg);
        // "fields":{} rather than null: the agent indexes into it without a
        // null check, and an absent key is a different shape from an empty one.
        record.put("fields", fields == null ? new LinkedHashMap<String, Object>() : fields);

        String line;
        try {
            line = MAPPER.writeValueAsString(record);
        } catch (JsonProcessingException e) {
            // Never let a bad field value cost us a log line AND corrupt the
            // numbering: degrade to a line that is still valid JSONL.
            Map<String, Object> fallback = new LinkedHashMap<>();
            fallback.put("ts", RunDir.iso(at));
            fallback.put("level", "error");
            fallback.put("service", service);
            fallback.put("msg", "log record could not be serialised");
            Map<String, Object> why = new LinkedHashMap<>();
            why.put("original_msg", String.valueOf(msg));
            why.put("error", String.valueOf(e.getMessage()));
            fallback.put("fields", why);
            try {
                line = MAPPER.writeValueAsString(fallback);
            } catch (JsonProcessingException fatal) {
                return;
            }
        }
        append(line);
    }

    private void append(String line) {
        synchronized (lock) {
            try (Writer out = Files.newBufferedWriter(
                    file,
                    StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE,
                    StandardOpenOption.WRITE,
                    StandardOpenOption.APPEND)) {
                // '\n' explicitly, not println: the line terminator must not
                // depend on the platform, because the sha256 of the line does.
                out.write(line);
                out.write('\n');
            } catch (IOException e) {
                throw new UncheckedIOException("cannot append to " + file, e);
            }
        }
    }

    public String service() {
        return service;
    }

    public Path file() {
        return file;
    }

    /** Convenience for the common one- and two-field cases. */
    public static Map<String, Object> fields(Object... keyValues) {
        if (keyValues.length % 2 != 0) {
            throw new IllegalArgumentException("fields() takes key, value pairs");
        }
        Map<String, Object> map = new LinkedHashMap<>();
        for (int i = 0; i < keyValues.length; i += 2) {
            map.put(String.valueOf(keyValues[i]), keyValues[i + 1]);
        }
        return map;
    }
}

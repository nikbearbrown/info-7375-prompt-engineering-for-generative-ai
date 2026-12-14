package edu.neu.tracecase.service.evidence;

import com.fasterxml.jackson.core.util.DefaultIndenter;
import com.fasterxml.jackson.core.util.DefaultPrettyPrinter;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.ObjectWriter;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Appends to {@code deploys/deploys.json}.
 *
 * <p>CONTRACT.md 2.6: a single JSON array of
 * {@code {"deploy_id","ts","service","change","version"}}. A deploy's locator
 * is {@code {"deploy_id": "..."}}, so deploy_ids must be unique within the run
 * folder; they are allocated here as {@code dp-0001}, {@code dp-0002}, ... from
 * the count already on disk.
 *
 * <p>This is how a configuration change becomes visible to the investigating
 * agent. The bad-config fault writes one of these on startup: without it the
 * agent can see the symptom but has no record that anything changed, which is
 * exactly the scenario the fault catalogue wants to be answerable.
 */
public final class DeployLog {

    private static final ObjectMapper MAPPER = new ObjectMapper();
    private static final ObjectWriter WRITER = prettyWriter();

    private final Path file;
    private final Object lock = new Object();

    public DeployLog(RunDir runDir) {
        this.file = runDir.deploysFile();
    }

    public Map<String, Object> append(String service, String change, String version) {
        return append(Instant.now(), service, change, version);
    }

    /** Explicit-clock overload, so a test can pin the timestamp. */
    @SuppressWarnings("unchecked")
    public Map<String, Object> append(Instant at, String service, String change, String version) {
        synchronized (lock) {
            List<Object> events = new ArrayList<>();
            if (Files.isRegularFile(file)) {
                try {
                    Object parsed = MAPPER.readValue(file.toFile(), Object.class);
                    if (parsed instanceof List) {
                        events = (List<Object>) parsed;
                    }
                } catch (IOException e) {
                    throw new UncheckedIOException("cannot read " + file, e);
                }
            }

            Map<String, Object> event = new LinkedHashMap<>();
            event.put("deploy_id", String.format("dp-%04d", events.size() + 1));
            event.put("ts", RunDir.iso(at));
            event.put("service", service);
            event.put("change", change);
            event.put("version", version);
            events.add(event);

            try {
                String json = WRITER.writeValueAsString(events);
                Files.write(file, (json + "\n").getBytes(StandardCharsets.UTF_8));
            } catch (IOException e) {
                throw new UncheckedIOException("cannot write " + file, e);
            }
            return event;
        }
    }

    public Path file() {
        return file;
    }

    private static ObjectWriter prettyWriter() {
        DefaultIndenter indenter = new DefaultIndenter("  ", "\n");
        // Same "key": value spelling as the trace files; see FileSpanExporter.
        DefaultPrettyPrinter printer = new FileSpanExporter.ContractPrettyPrinter();
        printer.indentObjectsWith(indenter);
        printer.indentArraysWith(indenter);
        return MAPPER.writer(printer);
    }
}

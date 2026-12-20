package edu.neu.tracecase.service.evidence;

import com.fasterxml.jackson.core.util.DefaultIndenter;
import com.fasterxml.jackson.core.util.DefaultPrettyPrinter;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.ObjectWriter;
import io.opentelemetry.api.common.AttributeKey;
import io.opentelemetry.sdk.common.CompletableResultCode;
import io.opentelemetry.sdk.trace.data.SpanData;
import io.opentelemetry.sdk.trace.export.SpanExporter;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/**
 * An OpenTelemetry {@link SpanExporter} that writes {@code traces/<trace_id>.json}
 * in the shape CONTRACT.md 2.6 fixes:
 *
 * <pre>
 *   {"trace_id", "spans":[
 *     {"span_id","parent_id","name","start","duration_ms","attrs":{}}]}
 * </pre>
 *
 * <p><b>Why this class exists at all.</b> The OTel SDK's own exporters speak
 * OTLP, Zipkin or Jaeger. None of them produce one file per trace, and none of
 * them produce these six keys: OTLP gives nanosecond epochs, a status, a kind,
 * events, links, a resource and a scope, and it batches spans from many traces
 * into one payload. §2.6 is a deliberately smaller shape. So the instrumentation
 * is real OTel -- real Tracer, real spans, real parent/child context -- and this
 * exporter is the one place where SpanData is projected down onto the contract.
 * Everything dropped here (kind, status, events, links, resource) is dropped on
 * purpose and documented in service/README.md.
 *
 * <p><b>Why it merges instead of appending.</b> A trace's spans do not all end
 * at once, so they reach an exporter in several batches. The file for a trace
 * is therefore read back, merged by span_id and rewritten whole. That is fine
 * at demo scale and wrong at production scale; the README says so.
 */
public final class FileSpanExporter implements SpanExporter {

    private static final ObjectMapper MAPPER = new ObjectMapper();
    private static final ObjectWriter WRITER = prettyWriter();

    private final RunDir runDir;
    private final Object lock = new Object();
    private volatile boolean stopped = false;

    public FileSpanExporter(RunDir runDir) {
        this.runDir = runDir;
    }

    @Override
    public CompletableResultCode export(Collection<SpanData> spans) {
        if (stopped) {
            return CompletableResultCode.ofFailure();
        }
        // Group first: one write per trace per batch, not one per span.
        Map<String, List<SpanData>> byTrace = new LinkedHashMap<>();
        for (SpanData span : spans) {
            byTrace.computeIfAbsent(span.getTraceId(), k -> new ArrayList<>()).add(span);
        }
        try {
            synchronized (lock) {
                for (Map.Entry<String, List<SpanData>> entry : byTrace.entrySet()) {
                    merge(entry.getKey(), entry.getValue());
                }
            }
        } catch (IOException e) {
            return CompletableResultCode.ofFailure();
        }
        return CompletableResultCode.ofSuccess();
    }

    @SuppressWarnings("unchecked")
    private void merge(String traceId, List<SpanData> incoming) throws IOException {
        Path file = runDir.traceFile(traceId);

        // span_id -> span object, so a re-export of the same span replaces it
        // rather than appearing twice under one locator.
        Map<String, Map<String, Object>> spans = new LinkedHashMap<>();
        if (Files.isRegularFile(file)) {
            Map<String, Object> existing = MAPPER.readValue(file.toFile(), Map.class);
            Object got = existing.get("spans");
            if (got instanceof List) {
                for (Object item : (List<Object>) got) {
                    if (item instanceof Map) {
                        Map<String, Object> span = (Map<String, Object>) item;
                        spans.put(String.valueOf(span.get("span_id")), span);
                    }
                }
            }
        }
        for (SpanData span : incoming) {
            spans.put(span.getSpanId(), toContractSpan(span));
        }

        List<Map<String, Object>> ordered = new ArrayList<>(spans.values());
        // Deterministic order: by start, then by span_id. Without this the file
        // changes shape between runs for no reason, and the agent's evidence
        // ordering would wobble with it.
        // Stable sort on `start` alone. `start` is second-precision (the
        // contract's timestamp format), so a tie-break on span_id would reorder
        // spans inside a second by a hex string -- which reads as nonsense to a
        // person. List.sort is stable, so ties keep the order the spans were
        // exported in, which is the order they completed in.
        ordered.sort(Comparator.comparing(s -> String.valueOf(s.get("start"))));

        Map<String, Object> doc = new LinkedHashMap<>();
        doc.put("trace_id", traceId);
        doc.put("spans", ordered);

        String json = WRITER.writeValueAsString(doc);
        Files.write(file, (json + "\n").getBytes(StandardCharsets.UTF_8));
    }

    /** Project one SpanData onto the six keys CONTRACT.md 2.6 allows. */
    static Map<String, Object> toContractSpan(SpanData span) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("span_id", span.getSpanId());
        // A root span's parent is the invalid context, not a missing one. The
        // contract's fixtures use JSON null for a root, so normalise to null.
        out.put("parent_id", span.getParentSpanContext().isValid()
                ? span.getParentSpanId()
                : null);
        out.put("name", span.getName());
        out.put("start", RunDir.iso(Instant.ofEpochSecond(
                span.getStartEpochNanos() / 1_000_000_000L,
                span.getStartEpochNanos() % 1_000_000_000L)));
        // Rounded, not truncated: truncation makes a 1.9 ms span report 1 ms,
        // and the slow-query fault is judged on exactly this number.
        out.put("duration_ms", Math.round(
                (span.getEndEpochNanos() - span.getStartEpochNanos()) / 1_000_000.0d));
        out.put("attrs", attrs(span));
        return out;
    }

    /** TreeMap: attribute order is stable, which keeps file diffs meaningful. */
    private static Map<String, Object> attrs(SpanData span) {
        Map<String, Object> attrs = new TreeMap<>();
        span.getAttributes().forEach((AttributeKey<?> key, Object value) ->
                attrs.put(key.getKey(), value));
        return new LinkedHashMap<>(attrs);
    }

    @Override
    public CompletableResultCode flush() {
        return CompletableResultCode.ofSuccess();
    }

    @Override
    public CompletableResultCode shutdown() {
        stopped = true;
        return CompletableResultCode.ofSuccess();
    }

    private static ObjectWriter prettyWriter() {
        // Two-space indent, '\n' endings, arrays indented like objects. Jackson's
        // stock pretty printer puts arrays on one line and uses the platform
        // line separator; neither is acceptable in a file that gets diffed and
        // read by a person during a demo.
        DefaultIndenter indenter = new DefaultIndenter("  ", "\n");
        DefaultPrettyPrinter printer = new ContractPrettyPrinter();
        printer.indentObjectsWith(indenter);
        printer.indentArraysWith(indenter);
        return MAPPER.writer(printer);
    }

    /**
     * Jackson's stock pretty printer writes {@code "key" : value}. Every
     * fixture and every other JSON file in this project writes
     * {@code "key": value}, and a reviewer diffing a trace against a fixture
     * should not have to discount a space. Subclassing is the one way to change
     * this that does not depend on a Jackson minor version's Separators API.
     */
    static final class ContractPrettyPrinter extends DefaultPrettyPrinter {

        ContractPrettyPrinter() {
            super();
        }

        ContractPrettyPrinter(ContractPrettyPrinter base) {
            super(base);
        }

        @Override
        public DefaultPrettyPrinter createInstance() {
            return new ContractPrettyPrinter(this);
        }

        @Override
        public void writeObjectFieldValueSeparator(com.fasterxml.jackson.core.JsonGenerator g)
                throws java.io.IOException {
            g.writeRaw(": ");
        }
    }
}

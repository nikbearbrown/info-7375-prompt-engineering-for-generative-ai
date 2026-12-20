package edu.neu.tracecase.service.evidence;

import io.opentelemetry.api.common.Attributes;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.api.trace.Tracer;
import io.opentelemetry.sdk.OpenTelemetrySdk;
import io.opentelemetry.sdk.resources.Resource;
import io.opentelemetry.sdk.trace.SdkTracerProvider;
import io.opentelemetry.sdk.trace.export.SimpleSpanProcessor;

/**
 * The OpenTelemetry SDK wiring: a real {@link Tracer} whose spans land on disk
 * through {@link FileSpanExporter}.
 *
 * <p>{@link SimpleSpanProcessor}, not batching, on purpose: a span is written
 * the moment it ends. During a demo somebody is tailing those files while the
 * fault is live, and a batch delay of seconds would look like the service had
 * stopped. The cost is a file write per span, which at this scale is nothing.
 *
 * <p>The SDK is deliberately NOT registered as the global OpenTelemetry
 * instance. Two roles run from one jar and tests build their own; a global
 * would make the second one a no-op and the lost spans would be invisible.
 */
public final class Tracing implements AutoCloseable {

    private final OpenTelemetrySdk sdk;
    private final Tracer tracer;

    private Tracing(OpenTelemetrySdk sdk, Tracer tracer) {
        this.sdk = sdk;
        this.tracer = tracer;
    }

    public static Tracing create(RunDir runDir, String serviceName) {
        SdkTracerProvider provider = SdkTracerProvider.builder()
                .setResource(Resource.getDefault().merge(Resource.create(
                        Attributes.builder().put("service.name", serviceName).build())))
                .addSpanProcessor(SimpleSpanProcessor.create(new FileSpanExporter(runDir)))
                .build();
        OpenTelemetrySdk sdk = OpenTelemetrySdk.builder()
                .setTracerProvider(provider)
                .build();
        return new Tracing(sdk, sdk.getTracer("tracecase/" + serviceName));
    }

    public Tracer tracer() {
        return tracer;
    }

    /**
     * Start a span as a child of whatever span is current on this thread.
     *
     * <p>Every span gets a {@code service} attribute because the agent reads
     * {@code attrs.service} to decide which component a span belongs to
     * (agent/tools/query_traces.py). Without it a span's evidence record falls
     * back to naming the trace file, which is useless in a claim.
     */
    public Span start(String name, String service) {
        return tracer.spanBuilder(name)
                .setAttribute("service", service)
                .startSpan();
    }

    @Override
    public void close() {
        sdk.getSdkTracerProvider().shutdown().join(5, java.util.concurrent.TimeUnit.SECONDS);
    }
}

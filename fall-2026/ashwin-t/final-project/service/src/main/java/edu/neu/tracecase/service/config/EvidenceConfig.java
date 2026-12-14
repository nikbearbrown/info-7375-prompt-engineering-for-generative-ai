package edu.neu.tracecase.service.config;

import edu.neu.tracecase.service.evidence.DeployLog;
import edu.neu.tracecase.service.evidence.JsonLogger;
import edu.neu.tracecase.service.evidence.RunDir;
import edu.neu.tracecase.service.evidence.Tracing;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Wires the three evidence emitters and names this process.
 *
 * <p>The log file is named after the role -- {@code logs/api.log} or
 * {@code logs/worker.log} -- which is what makes {@code read_logs(service=...)}
 * work on the agent side. Both roles share one run folder; that is the whole
 * point, since an investigation needs the API's symptom and the worker's cause
 * side by side.
 */
@Configuration
@EnableConfigurationProperties(ServiceProperties.class)
public class EvidenceConfig {

    @Bean
    public RunDir runDir(ServiceProperties props) {
        return RunDir.resolve(props.getRunDir());
    }

    @Bean
    public JsonLogger jsonLogger(RunDir runDir, ServiceProperties props) {
        return new JsonLogger(runDir, props.isWorker() ? "worker" : "api");
    }

    @Bean(destroyMethod = "close")
    public Tracing tracing(RunDir runDir, ServiceProperties props) {
        return Tracing.create(runDir, props.isWorker() ? "worker" : "api");
    }

    @Bean
    public DeployLog deployLog(RunDir runDir) {
        return new DeployLog(runDir);
    }
}

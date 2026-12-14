package edu.neu.tracecase.service.config;

import edu.neu.tracecase.service.domain.Product;
import edu.neu.tracecase.service.domain.ProductRepository;
import edu.neu.tracecase.service.evidence.DeployLog;
import edu.neu.tracecase.service.evidence.JsonLogger;
import edu.neu.tracecase.service.evidence.RunDir;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.util.List;

/**
 * Seeds the three demo products and records that this process deployed.
 *
 * <p>The startup deploy record is what gives the agent a baseline deploy
 * history to reason against: "nothing changed" is only a finding if there is a
 * history in which nothing changed. The bad-config fault then adds a second
 * record, and the contrast between them is the evidence.
 */
@Component
public class Startup implements ApplicationRunner {

    private final ProductRepository products;
    private final ServiceProperties props;
    private final DeployLog deploys;
    private final JsonLogger log;
    private final RunDir runDir;

    public Startup(ProductRepository products,
                   ServiceProperties props,
                   DeployLog deploys,
                   JsonLogger log,
                   RunDir runDir) {
        this.products = products;
        this.props = props;
        this.deploys = deploys;
        this.log = log;
        this.runDir = runDir;
    }

    @Override
    public void run(ApplicationArguments args) {
        seed();

        if (props.isRecordStartupDeploy()) {
            deploys.append(
                    props.isWorker() ? "worker" : "api",
                    "rollout of " + (props.isWorker() ? "price worker" : "price api"),
                    props.getVersion());
        }

        if (props.getFaults().isBadConfig()) {
            // Armed from the environment rather than the admin endpoint, so the
            // deploy record has to be written here instead.
            deploys.append("api",
                    "price cache ttl " + props.getCacheTtlSeconds() + "s -> "
                            + props.getFaults().getBadConfigTtlSeconds()
                            + "s, invalidate-on-write removed",
                    props.getVersion());
        }

        log.info("service started", JsonLogger.fields(
                "role", props.getRole(),
                "version", props.getVersion(),
                "run_dir", runDir.root().toString(),
                "cache_ttl_s", props.effectiveTtlSeconds()));
    }

    private void seed() {
        if (products.count() > 0) {
            return;
        }
        products.saveAll(List.of(
                new Product("sku-884", "Aeron chair caster set", new BigDecimal("19.99")),
                new Product("sku-885", "Standing desk crank", new BigDecimal("48.50")),
                new Product("sku-886", "Monitor arm, single", new BigDecimal("129.00"))));
        log.info("seeded products", JsonLogger.fields("count", 3));
    }
}

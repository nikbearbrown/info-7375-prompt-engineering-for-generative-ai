package edu.neu.tracecase.service.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.math.BigDecimal;

/**
 * A product and its price. The whole domain, on purpose.
 *
 * <p>The demo exists to be broken, not to be a catalogue: one table with a sku
 * and a price is enough to show a cache serving a value Postgres has moved past,
 * and every extra entity would be another thing to explain in the write-up.
 */
@Entity
@Table(name = "products")
public class Product {

    @Id
    @Column(name = "sku", nullable = false, length = 64)
    private String sku;

    @Column(name = "name", nullable = false, length = 200)
    private String name;

    @Column(name = "price", nullable = false, precision = 10, scale = 2)
    private BigDecimal price;

    protected Product() {
        // JPA
    }

    public Product(String sku, String name, BigDecimal price) {
        this.sku = sku;
        this.name = name;
        this.price = price;
    }

    public String getSku() {
        return sku;
    }

    public String getName() {
        return name;
    }

    public BigDecimal getPrice() {
        return price;
    }

    public void setPrice(BigDecimal price) {
        this.price = price;
    }
}

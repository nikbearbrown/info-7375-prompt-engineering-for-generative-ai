package store

import (
	"context"
	"strings"
	"testing"

	"github.com/jackc/pgx/v5/pgxpool"

	"github.com/revan1010/reminx/backend/internal/testdb"
)

func TestConfigurePoolIsReadOnly(t *testing.T) {
	ctx := context.Background()
	cfg := testdb.New(t).Config()
	ConfigurePool(cfg)
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()

	var ro, timeout string
	if err := pool.QueryRow(ctx, "SELECT current_setting('default_transaction_read_only'), current_setting('statement_timeout')").Scan(&ro, &timeout); err != nil {
		t.Fatal(err)
	}
	if ro != "on" || timeout != "5s" {
		t.Fatalf("read_only=%q statement_timeout=%q", ro, timeout)
	}

	_, err = pool.Exec(ctx, "INSERT INTO providers (slug, display_name, source_type) VALUES ('x', 'x', 'rpc')")
	if err == nil || !strings.Contains(err.Error(), "read-only") {
		t.Fatalf("write must fail in a read-only transaction, got %v", err)
	}

	// Reads still work.
	if _, err := New(pool).ListProviders(ctx); err != nil {
		t.Fatal(err)
	}
}

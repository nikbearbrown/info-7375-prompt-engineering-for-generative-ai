// Command api runs the Reminx read-only HTTP API.
package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"

	"github.com/revan1010/reminx/backend/internal/config"
	"github.com/revan1010/reminx/backend/internal/httpapi"
	"github.com/revan1010/reminx/backend/internal/store"
)

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{
		// All times in UTC.
		ReplaceAttr: func(_ []string, a slog.Attr) slog.Attr {
			if a.Key == slog.TimeKey {
				a.Value = slog.TimeValue(a.Value.Time().UTC())
			}
			return a
		},
	}))
	if err := run(log); err != nil {
		log.Error("api stopped", "error", err.Error())
		os.Exit(1)
	}
}

func run(log *slog.Logger) error {
	cfg, err := config.Load(os.Getenv)
	if err != nil {
		return err
	}

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	poolCfg, err := pgxpool.ParseConfig(cfg.DatabaseURL)
	if err != nil {
		// Do not wrap err: the parse error can contain parts of the URL.
		return errors.New("DATABASE_URL is not a valid PostgreSQL URL")
	}
	store.ConfigurePool(poolCfg)
	pool, err := pgxpool.NewWithConfig(ctx, poolCfg)
	if err != nil {
		return errors.New("cannot create the database pool")
	}
	defer pool.Close()

	srv := &http.Server{
		Addr: fmt.Sprintf(":%d", cfg.Port),
		Handler: httpapi.New(httpapi.Deps{
			DB: pool, Store: store.New(pool), Log: log,
			RateLimit:   httpapi.RateLimit{PerMinute: cfg.RatePerMinute, ClientIPHeader: cfg.ClientIPHeader},
			CORSOrigins: cfg.CORSOrigins,
			Agent:       httpapi.Agent{URL: cfg.AgentURL, Token: cfg.AgentToken, PerMinute: cfg.AgentRatePerMinute},
		}),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	errc := make(chan error, 1)
	go func() {
		log.Info("api listening", "port", cfg.Port, "rate_limit_per_minute", cfg.RatePerMinute,
			"client_ip_header", cfg.ClientIPHeader, "cors_origins", cfg.CORSOrigins,
			"agent_chat_on", cfg.AgentURL != "", "agent_token_set", cfg.AgentToken != "",
			"agent_rate_limit_per_minute", cfg.AgentRatePerMinute)
		errc <- srv.ListenAndServe()
	}()

	select {
	case err := <-errc:
		return err
	case <-ctx.Done():
	}

	log.Info("api shutting down")
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	return srv.Shutdown(shutdownCtx)
}

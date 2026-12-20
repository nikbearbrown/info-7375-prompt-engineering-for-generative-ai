package config

import (
	"strings"
	"testing"
)

func env(m map[string]string) func(string) string {
	return func(k string) string { return m[k] }
}

func TestLoadDefaults(t *testing.T) {
	cfg, err := Load(env(map[string]string{"DATABASE_URL": "postgres://x"}))
	if err != nil {
		t.Fatal(err)
	}
	if cfg.Port != 8080 {
		t.Fatalf("port = %d, want 8080", cfg.Port)
	}
}

func TestLoadNeedsDatabaseURL(t *testing.T) {
	if _, err := Load(env(nil)); err == nil {
		t.Fatal("want error when DATABASE_URL is missing")
	}
}

func TestLoadPort(t *testing.T) {
	cfg, err := Load(env(map[string]string{"DATABASE_URL": "postgres://x", "PORT": "9000"}))
	if err != nil || cfg.Port != 9000 {
		t.Fatalf("got %d, %v", cfg.Port, err)
	}
	for _, bad := range []string{"abc", "0", "70000", "-1"} {
		if _, err := Load(env(map[string]string{"DATABASE_URL": "postgres://x", "PORT": bad})); err == nil {
			t.Errorf("PORT=%q: want error", bad)
		}
	}
}

func TestLoadProtections(t *testing.T) {
	base := map[string]string{"DATABASE_URL": "postgres://x"}
	cfg, err := Load(env(base))
	if err != nil || cfg.RatePerMinute != 60 || len(cfg.CORSOrigins) != 0 || cfg.ClientIPHeader != "" {
		t.Fatalf("defaults: %+v %v", cfg, err)
	}

	cfg, err = Load(env(map[string]string{"DATABASE_URL": "postgres://x", "RATE_LIMIT_PER_MINUTE": "0",
		"CLIENT_IP_HEADER": "X-Forwarded-For", "CORS_ORIGINS": "https://app.example.com, http://localhost:3000"}))
	if err != nil || cfg.RatePerMinute != 0 || cfg.ClientIPHeader != "X-Forwarded-For" ||
		len(cfg.CORSOrigins) != 2 || cfg.CORSOrigins[1] != "http://localhost:3000" {
		t.Fatalf("set: %+v %v", cfg, err)
	}

	for _, bad := range []string{"*", "app.example.com", "https://app.example.com/", "ftp://x.com", "https://x.com/path"} {
		if _, err := Load(env(map[string]string{"DATABASE_URL": "postgres://x", "CORS_ORIGINS": bad})); err == nil {
			t.Errorf("CORS_ORIGINS=%q: want error", bad)
		}
	}
	for _, bad := range []string{"-1", "x", "100001"} {
		if _, err := Load(env(map[string]string{"DATABASE_URL": "postgres://x", "RATE_LIMIT_PER_MINUTE": bad})); err == nil {
			t.Errorf("RATE_LIMIT_PER_MINUTE=%q: want error", bad)
		}
	}
}

func TestLoadAgent(t *testing.T) {
	tok := "0123456789abcdef0123456789abcdef"
	cfg, err := Load(env(map[string]string{"DATABASE_URL": "postgres://x"}))
	if err != nil || cfg.AgentURL != "" || cfg.AgentToken != "" || cfg.AgentRatePerMinute != 6 {
		t.Fatalf("defaults: %+v %v", cfg, err)
	}
	cfg, err = Load(env(map[string]string{"DATABASE_URL": "postgres://x", "AGENT_URL": "http://agent.railway.internal:8000/",
		"AGENT_TOKEN": tok, "AGENT_RATE_LIMIT_PER_MINUTE": "0"}))
	if err != nil || cfg.AgentURL != "http://agent.railway.internal:8000" || cfg.AgentToken != tok || cfg.AgentRatePerMinute != 0 {
		t.Fatalf("set: %+v %v", cfg, err)
	}
	// A token without a URL is allowed: the agent's tool calls skip the per-IP limit before the chat is on.
	if _, err := Load(env(map[string]string{"DATABASE_URL": "postgres://x", "AGENT_TOKEN": tok})); err != nil {
		t.Fatal(err)
	}
	for _, bad := range []map[string]string{
		{"AGENT_URL": "http://agent:8000"},              // no token
		{"AGENT_URL": "agent:8000", "AGENT_TOKEN": tok}, // no scheme
		{"AGENT_URL": "http://agent:8000/chat", "AGENT_TOKEN": tok},
		{"AGENT_URL": "http://u:p@agent:8000", "AGENT_TOKEN": tok},
		{"AGENT_TOKEN": "short"},
		{"AGENT_RATE_LIMIT_PER_MINUTE": "-1"},
		{"AGENT_RATE_LIMIT_PER_MINUTE": "x"},
	} {
		bad["DATABASE_URL"] = "postgres://x"
		if _, err := Load(env(bad)); err == nil {
			t.Errorf("%v: want error", bad)
		}
	}
	if s := cfg.String(); strings.Contains(s, tok) || strings.Contains(s, "postgres://x") {
		t.Fatalf("String shows a secret: %s", s)
	}
}

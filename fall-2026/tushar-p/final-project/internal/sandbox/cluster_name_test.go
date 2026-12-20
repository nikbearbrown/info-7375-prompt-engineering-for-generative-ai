package sandbox

import (
	"os"
	"strings"
	"testing"
)

// TestClusterNameInSync keeps the cluster name the same in the three places
// that carry it (D39): ClusterName here, the name: line in
// sandbox/kind.yaml (used by "kind create cluster --config"), and the
// CLUSTER= line in demo.sh. If they drifted, demo.sh could create one
// cluster while apg talks to another. No cluster is needed.
func TestClusterNameInSync(t *testing.T) {
	if KubeContext != "kind-"+ClusterName {
		t.Errorf("KubeContext = %q, want %q (kind names the context kind-<cluster>)", KubeContext, "kind-"+ClusterName)
	}
	if ClusterName == "kind" {
		t.Error(`ClusterName is kind's default "kind"; D39 needs a dedicated name`)
	}

	// hasLine reports whether file has a line equal to want once leading
	// and trailing spaces are trimmed.
	hasLine := func(file, want string) {
		t.Helper()
		b, err := os.ReadFile(file)
		if err != nil {
			t.Fatal(err)
		}
		for _, l := range strings.Split(string(b), "\n") {
			if strings.TrimSpace(l) == want {
				return
			}
		}
		t.Errorf("%s has no line %q", file, want)
	}
	// Paths are relative to this package's directory, where go test runs.
	hasLine("../../sandbox/kind.yaml", "name: "+ClusterName)
	hasLine("../../demo.sh", "CLUSTER="+ClusterName)
}

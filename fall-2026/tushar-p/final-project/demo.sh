#!/usr/bin/env bash
# demo.sh: the quick path (T7.1, docs/08-artifact.md). It checks the tools,
# builds apg and the sandbox image, makes sure the kind cluster "apg" exists
# with the sandbox config, loads the image, and runs task 001 once.
#
#   ./demo.sh            run it
#   ./demo.sh --rebuild  rebuild apg-sandbox:dev even if it exists
#
# It never deletes or recreates a cluster, and it never prints the API key.
# Written for macOS's /bin/bash 3.2: no bash 4 features.
set -euo pipefail

# The cluster name must match sandbox.ClusterName (D39); TestClusterNameInSync
# looks for this exact line.
CLUSTER=apg
CONTEXT="kind-$CLUSTER"    # kind names the kubectl context kind-<cluster>
IMAGE=apg-sandbox:dev
PIDS_LIMIT=256             # podPidsLimit in sandbox/kind.yaml (D28)

usage() {
  cat <<'EOF'
usage: ./demo.sh [--rebuild]
  Checks go, docker, kind and kubectl; builds bin/apg; builds apg-sandbox:dev
  if missing (--rebuild forces it); creates the kind cluster "apg" from
  sandbox/kind.yaml if missing; loads the image; runs task 001.
  With ANTHROPIC_API_KEY set it runs the agent (one API call, about $0.001);
  without it, only the hidden check (--no-agent).
EOF
}

die() {
  echo "demo.sh: $*" >&2
  exit 1
}

step() {
  printf '\n==> %s\n' "$*"
}

rebuild=0
for arg in "$@"; do
  case "$arg" in
    --rebuild) rebuild=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "demo.sh: unknown option: $arg" >&2; usage >&2; exit 2 ;;
  esac
done

# Run from the repo root, wherever the script was called from.
cd "$(dirname "$0")"
[[ -f go.mod && -f sandbox/kind.yaml && -d tasks/001-fix-function ]] \
  || die "run this from a clone of agent-proving-ground (go.mod, sandbox/kind.yaml, tasks/ not found)"

step "Checking prerequisites"
# A plain string, not an array: bash 3.2 with set -u fails on an empty array.
missing=""
command -v go      >/dev/null 2>&1 || missing="$missing
  go       https://go.dev/dl/  (tested: go1.27.3)"
command -v docker  >/dev/null 2>&1 || missing="$missing
  docker   https://docs.docker.com/desktop/  (tested: Docker Desktop, engine 29.7.2)"
command -v kind    >/dev/null 2>&1 || missing="$missing
  kind     https://kind.sigs.k8s.io/docs/user/quick-start/#installation  (tested: v0.33.0)"
command -v kubectl >/dev/null 2>&1 || missing="$missing
  kubectl  https://kubernetes.io/docs/tasks/tools/  (tested: v1.37.2)"
if [[ -n "$missing" ]]; then
  die "missing tools; install them and rerun:$missing"
fi
docker info >/dev/null 2>&1 \
  || die "docker is installed but its daemon is not answering. Start Docker Desktop, wait until it is running, then rerun ./demo.sh."

echo "go       $(go version)"
echo "docker   client $(docker version --format '{{.Client.Version}}'), server $(docker version --format '{{.Server.Version}}')"
echo "kind     $(kind version)"
echo "kubectl  $(kubectl version --client 2>/dev/null | head -n 1)"
platform="$(uname -s) $(uname -m)"
echo "platform $platform"
if [[ "$platform" != "Darwin arm64" ]]; then
  echo "note: apg was tested only on macOS arm64; continuing anyway."
fi
# Only whether the key is set is printed, never its value.
if [[ -n "${ANTHROPIC_API_KEY:-}" ]]; then
  echo "ANTHROPIC_API_KEY is set (value not shown)"
else
  echo "ANTHROPIC_API_KEY is not set"
fi

step "Building bin/apg"
go build -o bin/apg ./cmd/apg
echo "built bin/apg"

step "Sandbox image $IMAGE"
if [[ "$rebuild" == 1 ]] || ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  if [[ "$rebuild" == 1 ]]; then echo "rebuilding (--rebuild)"; else echo "not found; building it"; fi
  docker build -t "$IMAGE" sandbox/
else
  echo "found; not rebuilt (pass --rebuild to force)"
fi
echo "image ID $(docker image inspect --format '{{.Id}}' "$IMAGE")"

step "kind cluster $CLUSTER (context $CONTEXT)"
# The list is captured first: piping kind into grep -q under pipefail can
# fail when grep exits early.
clusters="$(kind get clusters 2>/dev/null)" || die "kind get clusters failed; run it yourself to see why"
if printf '%s\n' "$clusters" | grep -qx "$CLUSTER"; then
  echo "cluster $CLUSTER exists; reused, not recreated"
else
  echo "cluster $CLUSTER not found; creating it from sandbox/kind.yaml"
  kind create cluster --config sandbox/kind.yaml --name "$CLUSTER"
fi
kubectl --context "$CONTEXT" wait --for=condition=Ready node --all --timeout=120s
# The pids limit is a kubelet setting, so it is read from the node's live
# kubelet config (configz). A reused cluster may have been made without
# sandbox/kind.yaml; then stop rather than run on it.
configz="$(kubectl --context "$CONTEXT" get --raw "/api/v1/nodes/$CLUSTER-control-plane/proxy/configz")"
pids="$(printf '%s' "$configz" | grep -Eo '"podPidsLimit": *-?[0-9]+' | grep -Eo -- '-?[0-9]+$' || true)"
echo "kubelet podPidsLimit: ${pids:-not found}"
if [[ "$pids" != "$PIDS_LIMIT" ]]; then
  die "cluster $CLUSTER has podPidsLimit ${pids:-unset}, not $PIDS_LIMIT, so it was not made from sandbox/kind.yaml.
demo.sh does not delete or recreate clusters. To recreate it yourself:
  kind delete cluster --name $CLUSTER && ./demo.sh"
fi

step "Loading $IMAGE into the cluster"
kind load docker-image "$IMAGE" --name "$CLUSTER"

step "Running task 001"
if [[ -n "${ANTHROPIC_API_KEY:-}" ]]; then
  echo "This calls the Anthropic API (claude-haiku-5-5): about \$0.001 for one run of task 001."
  if [[ -t 0 ]]; then
    echo "After the check, the human gate shows the diff and asks approve / refuse / defer on this terminal."
  else
    echo "stdin is not a terminal, so the human gate will defer: it copies the diff to out/<run_id>/pending.patch and applies nothing."
  fi
  set -- run 001
else
  echo "ANTHROPIC_API_KEY is not set, so this runs only the hidden check (--no-agent): no model call, no cost."
  echo "The task repo is untouched, so expect FAIL with reason=check_failed."
  set -- run 001 --no-agent
fi
echo "\$ ./bin/apg $*"
status=0
result="$(./bin/apg "$@")" || status=$?

step "Result"
if [[ -z "$result" ]]; then
  die "apg printed no result line (exit $status)"
fi
echo "$result"
trace="${result##*trace=}"   # everything after the last "trace="
run_id="$(basename "$trace" .json)"
echo "trace:  $trace"
echo "show:   ./bin/apg show $run_id"
echo "apg exit code: $status (0 PASS, 1 FAIL, 2 harness error)"
if [[ "$status" == 2 ]]; then
  exit 2
fi

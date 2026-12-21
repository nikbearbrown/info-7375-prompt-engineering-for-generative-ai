"""The patient on kind (week 5, item 5): our manifests against compose.yaml, and the module that drives the cluster.

Offline. The manifests are read as YAML (PyYAML, a dev tool: Aravind's choice, 2026-11-08) and compared with
compose.yaml setting by setting, so the two stacks never drift apart. The module's commands go to a made-up kind,
kubectl and docker that only record them: nothing here runs a cluster, and every run in these tests is made up.
"""

from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from klaxon import traffic
from klaxon.agent import tools
from klaxon.demo import under_traffic
from klaxon.patient import cluster, deploys, stack

COMPOSE = yaml.safe_load((cluster.REPO / "compose.yaml").read_text())
SERVICES = COMPOSE["services"]
FILES = sorted(path.name for path in cluster.DEPLOY.glob("[0-9]*.yaml"))
DOCS = {name: [doc for doc in yaml.safe_load_all((cluster.DEPLOY / name).read_text()) if doc] for name in FILES}
OBJECTS = [doc for docs in DOCS.values() for doc in docs]
KIND = yaml.safe_load(cluster.CONFIG.read_text())
SECRET = next(o for o in OBJECTS if o["kind"] == "Secret")
WORKLOADS = {o["metadata"]["name"]: o for o in OBJECTS if o["kind"] in ("Deployment", "StatefulSet", "Job")}
SERVICE_OBJECTS = {o["metadata"]["name"]: o for o in OBJECTS if o["kind"] == "Service"}
PATIENT, RECEIVER = "klaxon-patient:dev", "klaxon-receiver:dev"  # the receiver's, in Go, since week 8
OURS = (PATIENT, RECEIVER)


def resolved(value: object) -> str:
    """A compose.yaml value as Compose gives it when no variable is set: ${NAME:-default} is its default."""
    return re.sub(r"\$\{[A-Z_]+:-([^}]*)\}", r"\1", str(value))


def pod(name: str) -> dict:
    return WORKLOADS[name]["spec"]["template"]["spec"]


def container(name: str) -> dict:
    (only,) = pod(name)["containers"]
    return only


def environment(name: str) -> dict[str, str]:
    """A container's environment, each Secret reference read from the Secret's own manifest."""
    out = {}
    for item in container(name).get("env", []):
        if "value" in item:
            out[item["name"]] = item["value"]
        else:
            ref = item["valueFrom"]["secretKeyRef"]
            assert ref["name"] == SECRET["metadata"]["name"]
            out[item["name"]] = SECRET["stringData"][ref["key"]]
    return out


def seconds(text: str) -> int:
    return int(re.fullmatch(r"(\d+)s", text).group(1))


def probe_command(test: list[str]) -> list[str]:
    """A compose.yaml health check's test as a probe runs it: CMD as is, CMD-SHELL through sh -c."""
    form, *rest = test
    if form == "CMD":
        return rest
    assert form == "CMD-SHELL"
    (line,) = rest
    return ["sh", "-c", line]


# The manifests against compose.yaml


def test_each_compose_service_is_one_workload_of_the_same_name():
    assert sorted(WORKLOADS) == sorted(SERVICES)
    assert len([o for o in OBJECTS if o["kind"] in ("Deployment", "StatefulSet", "Job")]) == len(SERVICES)


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_each_runs_compose_yamls_image_command_and_environment(name):
    compose, ours = SERVICES[name], container(name)
    assert ours["image"] == compose["image"]
    # Compose's command replaces the image's CMD, as args does here; its entrypoint the ENTRYPOINT, as command does.
    assert ours.get("args") == compose.get("command")
    assert ours.get("command") == compose.get("entrypoint")
    assert environment(name) == {key: resolved(value) for key, value in (compose.get("environment") or {}).items()}


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_our_image_is_never_pulled_and_each_other_image_is_pinned(name):
    ours = container(name)
    if ours["image"] in OURS:
        assert ours["imagePullPolicy"] == "Never"
    else:
        assert "imagePullPolicy" not in ours  # a pinned tag's default: pulled once, when not present
        assert re.fullmatch(r"\d[\w.-]*", ours["image"].rsplit(":", 1)[1])  # a version, never "latest"


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_no_service_variables_and_init_as_compose_yaml_has_it(name):
    assert pod(name)["enableServiceLinks"] is False  # no SERVICE_HOST-style variables: the environment is compose's
    assert pod(name).get("shareProcessNamespace", False) == SERVICES[name].get("init", False)


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_each_declares_the_settings_a_deploy_changes_for_recent_deploys_and_kind_the_same(name):
    """Since 2026-12-03 (Aravind's call): which settings Klaxon's recent_deploys shows is each deploy's to say, a label
    here and the same annotation on kind's pod template. The four services a deploy changes declare exactly its
    behavior settings (klaxon.patient.deploys), in its order; no other service declares any, and no other label is
    set until a test compares it."""
    labels = SERVICES[name].get("labels") or {}
    annotations = (WORKLOADS[name]["spec"]["template"].get("metadata") or {}).get("annotations") or {}
    assert set(labels) <= {tools.SETTINGS_LABEL} and annotations.get(tools.SETTINGS_LABEL) == labels.get(
        tools.SETTINGS_LABEL
    )
    wanted = [inside for inside, _ in deploys.SERVICES[name].values()] if name in deploys.SERVICES else None
    declared = labels.get(tools.SETTINGS_LABEL)
    assert (declared.split(",") if declared is not None else None) == wanted


@pytest.mark.parametrize("name", sorted(n for n in SERVICES if "healthcheck" in SERVICES[n]))
def test_each_health_check_carries_over_and_never_restarts_a_started_container(name):
    check, ours = SERVICES[name]["healthcheck"], container(name)
    interval, timeout = seconds(check["interval"]), seconds(check["timeout"])
    start_period, start_interval = seconds(check["start_period"]), seconds(check["start_interval"])
    startup, readiness = ours["startupProbe"], ours["readinessProbe"]
    assert startup["exec"]["command"] == readiness["exec"]["command"] == probe_command(check["test"])
    assert (readiness["periodSeconds"], readiness["timeoutSeconds"]) == (interval, timeout)
    assert readiness["failureThreshold"] == check["retries"]
    # As often as Compose checks while a service starts, for as long as Compose waits before it calls it unhealthy.
    assert (startup["periodSeconds"], startup["timeoutSeconds"]) == (start_interval, timeout)
    assert startup["failureThreshold"] == math.ceil((start_period + interval * check["retries"]) / start_interval)
    assert "livenessProbe" not in ours  # once started, nothing restarts it for failing a check, as in Compose


def test_a_service_without_a_health_check_has_no_probe():
    for name in SERVICES:
        if "healthcheck" not in SERVICES[name]:
            assert not {"startupProbe", "readinessProbe", "livenessProbe"} & set(container(name))


@pytest.mark.parametrize("name", sorted(n for n in SERVICES if SERVICES[n].get("volumes")))
def test_each_volume_carries_over(name):
    mounts = {m["mountPath"]: m for m in container(name)["volumeMounts"]}
    claims = {c["metadata"]["name"] for c in WORKLOADS[name]["spec"].get("volumeClaimTemplates", [])}
    volumes = {v["name"]: v for v in pod(name).get("volumes", [])}
    assert len(mounts) == len(SERVICES[name]["volumes"])
    for entry in SERVICES[name]["volumes"]:
        source, target, *mode = entry.split(":")
        mount = mounts[target]
        assert mount.get("readOnly", False) == (mode == ["ro"])
        if source.startswith("./"):  # a file or folder of the repo: a ConfigMap of the same files
            path = cluster.REPO / source
            files = cluster.CONFIG_FILES[volumes[mount["name"]]["configMap"]["name"]]
            if path.is_dir():
                assert "subPath" not in mount
                inside = [p for p in path.iterdir() if p.is_file() and not p.name.startswith(".")]
                assert sorted(files) == sorted(p.relative_to(cluster.REPO).as_posix() for p in inside)
            else:
                assert mount["subPath"] == path.name and path.relative_to(cluster.REPO).as_posix() in files
        else:  # a named volume: a volume claim of the same name, in a StatefulSet
            assert WORKLOADS[name]["kind"] == "StatefulSet"
            assert mount["name"] == source and source in claims and source not in volumes


def test_each_init_script_is_executable_exactly_when_it_is_in_the_repo():
    # The image runs an executable script and sources the others: the difference matters.
    (volume,) = [v for v in pod("postgres")["volumes"] if v["name"] == "initdb"]
    items = {item["key"]: item for item in volume["configMap"]["items"]}
    assert sorted(items) == sorted(Path(file).name for file in cluster.CONFIG_FILES["postgres-initdb"])
    for file in cluster.CONFIG_FILES["postgres-initdb"]:
        item = items[Path(file).name]
        assert item["path"] == Path(file).name
        assert bool(item["mode"] & 0o111) == bool((cluster.REPO / file).stat().st_mode & 0o100)


def test_the_config_maps_hold_the_repo_files_exactly():
    made = cluster.configmaps()
    assert made["kind"] == "List"
    by_name = {item["metadata"]["name"]: item for item in made["items"]}
    assert sorted(by_name) == sorted(cluster.CONFIG_FILES)
    for name, files in cluster.CONFIG_FILES.items():
        assert by_name[name]["metadata"]["namespace"] == cluster.NAMESPACE
        assert by_name[name]["data"] == {Path(file).name: (cluster.REPO / file).read_bytes().decode() for file in files}


def test_this_macs_ports_are_compose_yamls_each_on_127_0_0_1_through_a_node_port():
    mappings = KIND["nodes"][0]["extraPortMappings"]
    assert all(m["listenAddress"] == "127.0.0.1" and m["protocol"] == "TCP" for m in mappings)
    assert KIND["networking"]["apiServerAddress"] == "127.0.0.1"
    expected = set()
    for name, compose in SERVICES.items():
        for entry in compose.get("ports", []):
            address, host, target = entry.split(":")
            assert address == "127.0.0.1"
            host_service = SERVICE_OBJECTS[f"{name}-host"]
            assert host_service["spec"]["type"] == "NodePort"
            assert host_service["spec"]["selector"] == WORKLOADS[name]["spec"]["selector"]["matchLabels"]
            (port,) = [p for p in host_service["spec"]["ports"] if p["targetPort"] == int(target)]
            expected.add((port["nodePort"], int(host)))
    assert {(m["containerPort"], m["hostPort"]) for m in mappings} == expected  # every compose port, and no other
    assert len(mappings) == len(expected)
    with_ports = {f"{n}-host" for n in SERVICES if SERVICES[n].get("ports")}
    assert {n for n in SERVICE_OBJECTS if n.endswith("-host")} == with_ports
    # The module reads the same mappings from the file (it has no YAML reader of its own).
    assert cluster.port_mappings() == sorted((node, host, "127.0.0.1") for node, host in expected)


NAMED = re.compile(r"\b(" + "|".join(map(re.escape, sorted(SERVICES, key=len, reverse=True))) + r"):(\d+)\b")


def test_each_name_and_port_a_service_dials_answers_inside_the_cluster():
    dialed = set()
    for name in SERVICES:
        for text in [*environment(name).values(), *(container(name).get("args") or [])]:
            dialed |= {(service, int(port)) for service, port in NAMED.findall(text)}
    assert {("kafka", 9093), ("otel-lgtm", 4318), ("postgres", 5432)} <= dialed  # the controller dials itself
    for service, port in dialed:
        found = SERVICE_OBJECTS[service]
        assert found["spec"]["selector"] == WORKLOADS[service]["spec"]["selector"]["matchLabels"]
        assert port in [p["port"] for p in found["spec"]["ports"]]
        assert port in [p["containerPort"] for p in container(service)["ports"]]


def test_kafka_resolves_to_its_own_pod_before_it_is_ready():
    spec = SERVICE_OBJECTS["kafka"]["spec"]
    assert spec["clusterIP"] == "None" and spec["publishNotReadyAddresses"] is True


def test_every_object_is_in_the_namespace_and_part_of_klaxon():
    for obj in OBJECTS:
        if obj["kind"] != "Namespace":
            assert obj["metadata"]["namespace"] == cluster.NAMESPACE
        assert obj["metadata"]["labels"]["app.kubernetes.io/part-of"] == "klaxon"
    for name, workload in WORKLOADS.items():
        assert workload["spec"]["template"]["metadata"]["labels"]["app.kubernetes.io/name"] == name
        if workload["kind"] != "Job":
            assert workload["spec"]["selector"]["matchLabels"] == {"app.kubernetes.io/name": name}


def test_what_compose_runs_once_runs_once_and_the_rest_keep_one_copy_running():
    for name, compose in SERVICES.items():
        workload = WORKLOADS[name]
        if compose.get("restart") == "no":
            assert workload["kind"] == "Job" and workload["spec"]["backoffLimit"] == 0
            assert pod(name)["restartPolicy"] == "Never"
        else:
            assert workload["kind"] in ("Deployment", "StatefulSet") and workload["spec"]["replicas"] == 1


def test_the_secret_holds_exactly_what_the_specs_read_and_no_spec_holds_one_itself():
    used = {
        item["valueFrom"]["secretKeyRef"]["key"]
        for name in SERVICES
        for item in container(name).get("env", [])
        if "valueFrom" in item
    }
    assert used == set(SECRET["stringData"])
    secrets = set(SECRET["stringData"].values())
    assert not [item for name in SERVICES for item in container(name).get("env", []) if item.get("value") in secrets]


def test_up_applies_each_manifest_once_in_compose_yamls_order_and_waits_for_each_workload():
    first = [cluster.NAMESPACE_FILE, cluster.ACCESS_FILE, cluster.ROLLBACK_FILE]  # week 6: the rollback's account too
    staged = first + [file for files, _ in cluster.STAGES for file in files]
    assert sorted(staged) == FILES and len(set(staged)) == len(staged)
    assert {o["kind"] for o in DOCS[cluster.NAMESPACE_FILE]} == {"Namespace", "Secret"}
    assert [o["kind"] for o in DOCS[cluster.ACCESS_FILE]] == ["ServiceAccount", "Role", "RoleBinding"]
    assert [o["kind"] for o in DOCS[cluster.ROLLBACK_FILE]] == ["ServiceAccount", "Role", "RoleBinding"]
    stage_of = {}
    for n, (files, waits) in enumerate(cluster.STAGES):
        inside = [
            f"{o['kind'].lower()}/{o['metadata']['name']}"
            for file in files
            for o in DOCS[file]
            if o["kind"] in ("Deployment", "StatefulSet", "Job")
        ]
        assert sorted(waits) == sorted(inside)
        stage_of |= {workload.split("/")[1]: n for workload in waits}
    for name, compose in SERVICES.items():
        for needed in compose.get("depends_on", {}):
            assert stage_of[needed] < stage_of[name], f"{name} needs {needed} first"


# The module, against a made-up kind, kubectl and docker

SERVER = "https://127.0.0.1:61234"


class Fake:
    """Made-up kind, kubectl and docker for these tests: each command recorded, each answer scripted. Not the real
    tools, and nothing here runs a cluster."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.calls: list[tuple[str, list[str], str | None]] = []
        self.clusters = ""  # what `kind get clusters` prints
        self.server = SERVER
        self.compose_up: list[dict] = []
        self.published = "".join(f"{node}/tcp -> 127.0.0.1:{host}\n" for node, host, _ in cluster.port_mappings())
        self.pods = [made_up_pod("payments-api-5d9c7-x2v4q", ready=True)]
        self.docker_local = True
        self.job_statuses = [{"conditions": [{"type": "Complete", "status": "True"}]}]  # one per look, the last kept
        self.token = "made-up-token-not-real"
        self.raw_server = None  # what the raw view of the kubeconfig says, when not the same as the check's
        self.kubeconfig = tmp_path / "kubeconfig"
        monkeypatch.setattr(cluster, "KUBECONFIG", self.kubeconfig)
        monkeypatch.setattr(cluster, "EVIDENCE", tmp_path / "evidence")
        monkeypatch.setattr(cluster, "_run", self.run)
        monkeypatch.setattr(cluster, "kind_binary", lambda: "/made-up/kind")
        monkeypatch.setattr(cluster, "kubectl_binary", lambda: "/made-up/kubectl")
        monkeypatch.setattr(stack, "ensure_local", self.ensure_local)
        monkeypatch.setattr(stack, "containers", lambda timeout=600: list(self.compose_up))
        monkeypatch.setattr(stack, "compose", self.compose)
        monkeypatch.setattr(stack, "_run", self.docker)

    def ensure_local(self, timeout: float = 600) -> None:
        self.calls.append(("docker", ["context", "inspect"], None))
        if not self.docker_local:
            raise stack.StackError("refusing: docker points at 'tcp://10.0.0.9:2376', not this machine")

    def compose(self, *args: str, env: dict | None = None, timeout: float = 600) -> str:
        self.calls.append(("compose", list(args), None))
        return ""

    def docker(self, args: list[str], env: dict | None = None, timeout: float = 600) -> str:
        self.calls.append(("docker", list(args), None))
        if args[0] == "port":
            return self.published
        if args[0] == "inspect":
            return "kindest/node:v0.0.0-made-up\n"
        if args[:1] == ["tag"]:
            TAGGED.append(args[2])
        return ""

    def run(self, binary: str, args: list[str], *, stdin: str | None = None, timeout: float = 600) -> str:
        tool = Path(binary).name
        self.calls.append((tool, list(args), stdin))
        if tool == "kind":
            if args[:2] == ["get", "clusters"]:
                return self.clusters
            if args[:2] in (["create", "cluster"], ["export", "kubeconfig"]):
                self.kubeconfig.write_text("made up")
                self.clusters = "klaxon\n"
            if args[0] == "version":
                return "kind v0.0.0-made-up\n"
            return ""
        assert tool == "kubectl"
        rest = args[8:]
        if rest[:3] == ["config", "view", "--minify"] and "--raw" in rest:
            server = {"server": self.raw_server or self.server, "certificate-authority-data": "bWFkZSB1cA=="}
            return json.dumps({"clusters": [{"name": cluster.CONTEXT, "cluster": server}]})
        if rest[:2] == ["config", "view"]:
            return self.server
        if rest[:2] == ["get", "pods"]:
            return json.dumps({"items": self.pods})
        if rest[:2] == ["get", "job/kafka-init"]:
            status = self.job_statuses.pop(0) if len(self.job_statuses) > 1 else self.job_statuses[0]
            return json.dumps({"status": status})
        if rest[:3] == ["create", "token", cluster.READER]:
            return self.token + "\n"
        if rest[:1] == ["version"]:
            return json.dumps(
                {"clientVersion": {"gitVersion": "v0.0-made-up"}, "serverVersion": {"gitVersion": "v0.1"}}
            )
        return ""

    def kubectl_calls(self) -> list[list[str]]:
        return [args for tool, args, _ in self.calls if tool == "kubectl"]

    def actions(self) -> list[str]:
        """What was done, in order, without the API server checks before each kubectl call."""
        out = []
        for tool, args, stdin in self.calls:
            if tool == "kubectl":
                rest = args[8:]
                if rest[:2] != ["config", "view"]:
                    out.append(" ".join(["kubectl", *rest]) + (" <stdin" if stdin else ""))
            else:
                out.append(" ".join([tool, *args]))
        return out


def made_up_pod(name: str, ready: bool, phase: str = "Running") -> dict:
    """A pod as `kubectl get pods --output json` describes one; made up, with a made-up password in its spec."""
    return {
        "metadata": {"name": name},
        "spec": {
            "containers": [{"name": "c", "env": [{"name": "DATABASE_URL", "value": "made-up-password-not-real"}]}]
        },
        "status": {
            "phase": phase,
            "containerStatuses": [
                {"ready": ready, "restartCount": 0, "image": PATIENT, "imageID": "sha256:made-up"},
            ],
        },
    }


@pytest.fixture
def fake(tmp_path, monkeypatch):
    for name in ("KUBECONFIG", "KIND_EXPERIMENTAL_PROVIDER"):
        monkeypatch.delenv(name, raising=False)
    return Fake(tmp_path, monkeypatch)


def test_kubectl_always_names_this_clusters_file_context_and_namespace(fake):
    fake.kubeconfig.write_text("made up")
    cluster.kubectl("get", "pods")
    calls = fake.kubectl_calls()
    assert len(calls) == 2  # the API server's check, then the command
    target = ["--kubeconfig", str(fake.kubeconfig), "--context", "kind-klaxon", "--namespace", "klaxon"]
    target += ["--cache-dir", str(fake.kubeconfig.parent / "cache")]  # nothing of the cluster goes to ~/.kube
    assert all(args[:8] == target for args in calls)
    assert calls[0][8:10] == ["config", "view"] and calls[1][8:] == ["get", "pods"]


@pytest.mark.parametrize(
    "server", ["https://10.1.2.3:6443", "https://localhost:6443", "https://127.0.0.1.example.com:6443", ""]
)
def test_kubectl_refuses_a_cluster_whose_api_server_is_not_on_this_mac(fake, server):
    fake.kubeconfig.write_text("made up")
    fake.server = server
    with pytest.raises(cluster.ClusterError, match="not on this Mac"):
        cluster.kubectl("delete", "namespace", "klaxon")
    assert [args[8:10] for args in fake.kubectl_calls()] == [["config", "view"]]  # nothing else ran


def test_kubectl_refuses_without_this_clusters_own_kubeconfig(fake):
    with pytest.raises(cluster.ClusterError, match="make kind-up"):
        cluster.kubectl("get", "pods")
    assert fake.calls == []


def test_the_tools_never_see_a_variable_that_points_elsewhere(monkeypatch):
    seen = {}

    def run(command, **kwargs):
        seen.update(command=command, env=kwargs["env"])
        return type("Done", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr(cluster.subprocess, "run", run)
    for name in cluster.FOREIGN_TARGETS:
        monkeypatch.setenv(name, "made-up-elsewhere")
    cluster._run("/made-up/kubectl", ["get", "pods"])
    assert not set(cluster.FOREIGN_TARGETS) & set(seen["env"])
    assert {"KUBECONFIG", "KIND_EXPERIMENTAL_PROVIDER", "DOCKER_HOST", "DOCKER_CONTEXT"} <= set(cluster.FOREIGN_TARGETS)
    assert seen["env"]["PATH"].startswith(str(Path.home() / ".docker" / "bin"))  # kind finds Docker Desktop's docker


def test_up_refuses_while_the_compose_stack_holds_the_ports_and_makes_nothing(fake):
    fake.compose_up = [{"Service": "payments-api", "State": "running"}, {"Service": "kafka-init", "State": "exited"}]
    with pytest.raises(cluster.ClusterError, match=r"Compose stack is up \(payments-api\).*make down first"):
        cluster.up()
    assert fake.actions() == ["docker context inspect"]


def test_up_refuses_a_docker_that_is_not_on_this_mac(fake):
    fake.docker_local = False
    with pytest.raises(stack.StackError, match="not this machine"):
        cluster.up()
    assert fake.actions() == ["docker context inspect"]


APPLY = "kubectl apply --server-side --force-conflicts --field-manager=klaxon-kind-up --filename - <stdin"


def expected_up(create: list[str]) -> list[str]:
    tag, receiver = TAGGED[-2:]  # our Python services' image, then the receiver's
    out = ["docker context inspect", "kind get clusters", *create, "compose build fake-provider webhook-receiver"]
    out += [f"docker tag klaxon-patient:dev {tag}", f"docker tag klaxon-receiver:dev {receiver}"]
    out += [f"kind load docker-image {tag} {receiver} --name klaxon", APPLY, APPLY]
    for _names, waits in cluster.STAGES:
        out += [f"kubectl delete {job} --ignore-not-found --wait=true" for job in waits if job in cluster.JOBS]
        out.append(APPLY)
        for workload in waits:
            if workload.startswith("job/"):
                out.append(f"kubectl get {workload} --output json")
            else:
                out.append(f"kubectl rollout status {workload} --timeout=300s")
    return out


TAGGED: list[str] = []  # each tag up() asked docker for, in order


def streams(fake) -> list[str]:
    return [stdin for tool, _, stdin in fake.calls if stdin]


def test_up_creates_the_cluster_builds_and_loads_our_image_then_applies_in_order_and_waits(fake):
    cluster.up()
    create = f"kind create cluster --name klaxon --config {cluster.CONFIG} --kubeconfig {fake.kubeconfig} --wait 120s"
    assert fake.actions() == expected_up([create])
    # Each kubectl command came after its own check that the API server is on this Mac.
    calls = fake.kubectl_calls()
    for i, args in enumerate(calls):
        if args[8:10] != ["config", "view"]:
            assert i > 0 and calls[i - 1][8:10] == ["config", "view"], args
    first, configmaps, *staged = streams(fake)
    assert first == cluster.manifests((cluster.NAMESPACE_FILE, cluster.ACCESS_FILE, cluster.ROLLBACK_FILE))
    assert json.loads(configmaps) == cluster.configmaps()
    assert staged == [cluster.manifests(files, *TAGGED[-2:]) for files, _ in cluster.STAGES]


def test_up_on_a_cluster_that_is_there_creates_nothing(fake):
    fake.clusters = "klaxon\n"
    fake.kubeconfig.write_text("made up")
    cluster.up()
    assert fake.actions() == expected_up([])


def test_up_writes_this_clusters_kubeconfig_again_when_the_cluster_is_there_without_it(fake):
    fake.clusters = "other\nklaxon\n"
    cluster.up()
    assert fake.actions() == expected_up([f"kind export kubeconfig --name klaxon --kubeconfig {fake.kubeconfig}"])


def test_down_deletes_this_cluster_only(fake, capsys):
    fake.clusters = "other\nklaxon\n"
    cluster.down()
    assert fake.actions() == [
        "docker context inspect",
        "kind get clusters",
        f"kind delete cluster --name klaxon --kubeconfig {fake.kubeconfig}",
    ]
    fake.calls.clear()
    fake.clusters = "other\n"
    cluster.down()
    assert fake.actions() == ["docker context inspect", "kind get clusters"]
    assert "nothing to delete" in capsys.readouterr().out


def test_pods_reads_each_pods_status_and_never_its_spec(fake):
    fake.kubeconfig.write_text("made up")
    fake.pods = [made_up_pod("b", ready=False), made_up_pod("a", ready=True), made_up_pod("job", False, "Succeeded")]
    read = cluster.pods()
    assert [(p["name"], p["ready"], p["phase"]) for p in read] == [
        ("a", True, "Running"),
        ("b", False, "Running"),
        ("job", False, "Succeeded"),
    ]
    assert "made-up-password-not-real" not in json.dumps(read)


# The check on the cluster: refused unless the ports are the cluster's, and labeled as a run on kind


def made_up_run() -> under_traffic.UnderTrafficRun:
    """A traffic run that never ran, made up for the test."""

    def checked(n: int) -> under_traffic.CheckRun:
        return under_traffic.CheckRun(n, "2026-11-08T22:00:00.000+00:00", 1.0, "passed", [], None, None)

    return under_traffic.UnderTrafficRun(
        settings=traffic.Settings(rate=5.0, seed=7, run_id="madeup01"),
        warmup_seconds=5.0,
        checks=[checked(1), checked(2)],
        quiet=checked(0),
        traffic={"counts": {}, "unexpected": []},
        behavior_note="made up for a test",
    )


@pytest.fixture
def no_traffic(monkeypatch):
    def refused(**kwargs):
        raise AssertionError("traffic started")

    monkeypatch.setattr(under_traffic, "run_live", refused)


def test_the_check_refuses_while_the_compose_stack_holds_the_ports(fake, no_traffic):
    fake.kubeconfig.write_text("made up")
    fake.compose_up = [{"Service": "payments-api", "State": "running"}]
    with pytest.raises(cluster.ClusterError, match="Compose stack is up"):
        cluster.check(5.0, 2, 7, "made up")


@pytest.mark.parametrize("published", ["", "30080/tcp -> 0.0.0.0:8080\n", "30081/tcp -> 127.0.0.1:8080\n"])
def test_the_check_refuses_unless_the_node_publishes_each_port_to_its_node_port(fake, no_traffic, published):
    fake.kubeconfig.write_text("made up")
    fake.published = "".join(line for line in fake.published.splitlines(keepends=True) if ":8080" not in line)
    fake.published += published
    with pytest.raises(cluster.ClusterError, match="does not publish 127.0.0.1:8080 to 30080"):
        cluster.check(5.0, 2, 7, "made up")


def test_the_check_refuses_when_the_node_is_not_running(fake, no_traffic, monkeypatch):
    def gone(args, env=None, timeout=600):
        raise stack.StackError("docker port failed", stderr="Error: No such container: klaxon-control-plane")

    fake.kubeconfig.write_text("made up")
    monkeypatch.setattr(stack, "_run", gone)
    with pytest.raises(cluster.ClusterError, match="node is not running.*No such container"):
        cluster.check(5.0, 2, 7, "made up")


def test_the_check_refuses_while_a_pod_is_not_ready_but_takes_a_finished_job(fake, no_traffic):
    fake.kubeconfig.write_text("made up")
    fake.pods = [made_up_pod("kafka-init-x", False, "Succeeded"), made_up_pod("payments-api-y", ready=False)]
    with pytest.raises(cluster.ClusterError, match=r"not ready: payments-api-y \(make kind-ps\)"):
        cluster.check(5.0, 2, 7, "made up")


class AtOneTime(datetime):
    """Every now() the same made-up time: two runs in one second."""

    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 8, 22, 0, 0, tzinfo=timezone.utc)


def test_the_check_saves_its_evidence_as_a_run_on_kind_never_over_another(fake, monkeypatch):
    fake.kubeconfig.write_text("made up")
    monkeypatch.setattr(cluster, "datetime", AtOneTime)
    monkeypatch.setattr(under_traffic, "run_live", lambda **kwargs: made_up_run())
    assert cluster.check(5.0, 2, 7, "python -m klaxon.patient.cluster check") == 0
    assert cluster.check(5.0, 2, 7, "python -m klaxon.patient.cluster check") == 0
    paths = sorted((fake.kubeconfig.parent / "evidence").iterdir())
    assert [p.name for p in paths] == [
        "2026-11-08T220000Z_kind-check-under-traffic_rate5_seed7-2.json",
        "2026-11-08T220000Z_kind-check-under-traffic_rate5_seed7.json",
    ]
    saved = json.loads(paths[0].read_text())
    assert saved["label"].startswith("Real run on this Mac's kind cluster") and "Compose stack," not in saved["label"]
    assert saved["printed_output"][1].startswith("REAL RUN on this Mac's kind cluster (Kubernetes in Docker")
    assert saved["scenario"] == "kind-check-under-traffic" and saved["every_check_passed"] is True
    assert saved["cluster"]["kind"] == "kind v0.0.0-made-up" and saved["cluster"]["node_image"].startswith("kindest")
    assert saved["pods_after"][0]["name"] == "payments-api-5d9c7-x2v4q"
    assert "made-up-password-not-real" not in paths[0].read_text()


def test_the_compose_runs_printout_is_as_it_was():
    printed = under_traffic.render(made_up_run()).splitlines()
    assert printed[0] == "Klaxon week 2: the money check, run while synthetic traffic flows"
    assert printed[1].startswith("REAL RUN on this Mac's Docker Compose stack. Traffic run madeup01, seed 7:")


def test_the_make_targets_drive_this_module():
    makefile = (cluster.REPO / "Makefile").read_text()
    for command in ("up", "down", "ps", "reader"):
        assert f"\t$(PY) -m klaxon.patient.cluster {command}\n" in makefile
    # Week 6, item 3: a token for Klaxon's tools, and a fault rehearsed on kind.
    assert "kind-reader:" in makefile and '--platform "$$PLATFORM"}' in makefile
    assert "\t$(PY) -m klaxon.patient.cluster check --checks $(or $(CHECKS),20) --rate $(or $(RATE),5)\n" in makefile
    assert ".kind/" in (cluster.REPO / ".gitignore").read_text().splitlines()


# What the drift tests compare: each key compose.yaml's services and health checks use. A key added there that no test
# compares (user, ulimits, stop_grace_period, a health check's disable) fails here until a test compares it. The image's
# build is Compose's own: make kind-up builds it with Compose.
COMPARED = {"image", "build", "command", "entrypoint", "environment", "ports", "volumes", "healthcheck", "depends_on"}
COMPARED |= {"restart", "init", "labels"}  # labels since 2026-12-03: the settings recent_deploys may show (below)
CHECKED = {"test", "interval", "timeout", "retries", "start_period", "start_interval"}


def test_the_drift_tests_compare_every_key_compose_yaml_uses():
    for name, service in SERVICES.items():
        assert set(service) <= COMPARED, (name, set(service) - COMPARED)
        assert set(service.get("healthcheck", {})) <= CHECKED, (name, set(service["healthcheck"]) - CHECKED)


@pytest.mark.parametrize("name", ["KLAXON_READONLY_DSN", "KLAXON_PROVIDER_URL", "KLAXON_KAFKA_BOOTSTRAP"])
def test_the_check_refuses_when_the_money_checks_address_is_set_elsewhere(fake, no_traffic, monkeypatch, name):
    fake.kubeconfig.write_text("made up")
    monkeypatch.setenv(name, "127.0.0.1:5433")  # another stack on this Mac, made up
    with pytest.raises(cluster.ClusterError, match=f"{name} is set"):
        cluster.check(5.0, 2, 7, "made up")
    assert fake.calls == [("docker", ["context", "inspect"], None)]  # nothing else ran


# Week 6, item 3: kind ready for faults (known gap 13), and what Klaxon's tools may read there.


def test_up_tags_our_images_by_their_build_files_so_only_our_workloads_name_the_new_tags(fake):
    cluster.up()
    tags = dict(zip(OURS, TAGGED[-2:], strict=True))  # week 8: the receiver's image has a tag of its own
    assert re.fullmatch(r"klaxon-patient:[0-9a-f]{12}", tags[PATIENT])
    assert re.fullmatch(r"klaxon-receiver:[0-9a-f]{12}", tags[RECEIVER])
    staged = streams(fake)[2:]
    for text in staged:
        for doc in yaml.safe_load_all(text):
            if doc and doc["kind"] in ("Deployment", "StatefulSet", "Job"):
                images = [c["image"] for c in doc["spec"]["template"]["spec"]["containers"]]
                named = container_list(doc["metadata"]["name"])[0]["image"]
                assert images == (
                    [tags[named]] if named in OURS else [c["image"] for c in container_list(doc["metadata"]["name"])]
                )
    assert [doc["metadata"]["name"] for doc in OBJECTS if container_image(doc) == RECEIVER] == ["webhook-receiver"]
    assert all(PATIENT not in text and RECEIVER not in text for text in staged)
    # The same files otherwise: only the image lines changed.
    unchanged = [t.replace(tags[PATIENT], PATIENT).replace(tags[RECEIVER], RECEIVER) for t in staged]
    assert unchanged == [cluster.manifests(f) for f, _ in cluster.STAGES]


def container_image(doc: dict) -> str | None:
    if doc["kind"] not in ("Deployment", "StatefulSet", "Job"):
        return None
    return doc["spec"]["template"]["spec"]["containers"][0]["image"]


def container_list(name: str) -> list[dict]:
    return WORKLOADS[name]["spec"]["template"]["spec"]["containers"]


def test_the_same_build_files_give_the_same_tag_and_a_change_a_new_one(fake, tmp_path, monkeypatch):
    # On this Mac, Docker's own image id changed at each build of the same files (2026-11-10): the tag is the files'.
    monkeypatch.setattr(cluster, "REPO", tmp_path)
    files = [tmp_path / "docker" / "patient.Dockerfile", tmp_path / "src" / "klaxon" / "x.py"]
    for path in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("made up\n")
    first = cluster.content_tag(files)
    assert cluster.content_tag(files) == first  # the same files, the same tag: nothing rolls
    files[1].write_text("made up, one byte more\n")
    changed = cluster.content_tag(files)
    assert changed != first  # a code change: a new tag, so the workloads roll
    moved = tmp_path / "src" / "klaxon" / "y.py"
    files[1].rename(moved)
    assert cluster.content_tag([files[0], moved]) not in (first, changed)  # the same text in another file


def test_the_tag_covers_every_file_the_dockerfile_copies_and_nothing_pip_writes():
    dockerfile = (cluster.REPO / "docker" / "patient.Dockerfile").read_text()
    copied = {line.split()[1] for line in dockerfile.splitlines() if line.startswith("COPY ")}
    assert copied == {"requirements/services.lock.txt", "pyproject.toml", "src"}
    inputs = [path.relative_to(cluster.REPO).as_posix() for path in cluster.build_inputs()]
    assert set(cluster.BUILD_FILES) == (copied - {"src"}) | {"docker/patient.Dockerfile"}
    assert {p for p in inputs if p.startswith("src/")} == {
        p.relative_to(cluster.REPO).as_posix()
        for p in (cluster.REPO / "src").rglob("*.py")
        if "__pycache__" not in p.parts
    }
    assert not [p for p in inputs if "egg-info" in p or "__pycache__" in p]


def test_the_receivers_tag_covers_its_dockerfile_and_its_whole_go_module():
    # Week 8: the receiver's image copies go/receiver only, so its tag is the hash of that folder and its Dockerfile.
    dockerfile = (cluster.REPO / "docker" / "receiver.Dockerfile").read_text()
    copies = [line.split()[1:-1] for line in dockerfile.splitlines() if line.startswith("COPY ")]
    sources = {source for sources in copies if not sources[0].startswith("--from=") for source in sources}
    assert sources == {"go/receiver/go.mod", "go/receiver/go.sum", "go/receiver/"}
    inputs = [path.relative_to(cluster.REPO).as_posix() for path in cluster.receiver_build_inputs()]
    assert inputs[0] == "docker/receiver.Dockerfile" and cluster.RECEIVER_BUILD_FILES == ("docker/receiver.Dockerfile",)
    module = cluster.REPO / "go" / "receiver"
    assert inputs[1:] == sorted(p.relative_to(cluster.REPO).as_posix() for p in module.rglob("*") if p.is_file())
    assert {"go/receiver/go.sum", "go/receiver/main.go", "go/receiver/testdata/shared_cases.json"} <= set(inputs)


def test_the_fingerprints_of_a_runs_stack_cover_the_go_receiver(tmp_path, monkeypatch):
    # Week 8: a run's evidence says it ran on the committed code only if the Go receiver's code is the committed one too.
    from klaxon.demo import live

    before = (cluster.fingerprint(), live.stack_fingerprint())
    copy = tmp_path / "repo"
    for name in ("Makefile", "pyproject.toml", "compose.yaml"):
        (copy / name).parent.mkdir(parents=True, exist_ok=True)
        (copy / name).write_bytes((cluster.REPO / name).read_bytes())
    for folder in ("deploy", "docker", "go", "requirements"):
        for path in (cluster.REPO / folder).rglob("*"):
            if path.is_file():
                (copy / path.relative_to(cluster.REPO)).parent.mkdir(parents=True, exist_ok=True)
                (copy / path.relative_to(cluster.REPO)).write_bytes(path.read_bytes())
    monkeypatch.setattr(cluster, "REPO", copy)
    monkeypatch.setattr(live.stack, "REPO", copy)
    assert (cluster.fingerprint(), live.stack_fingerprint()) == before
    (copy / "go" / "receiver" / "main.go").write_text("package main // changed\n")
    after = (cluster.fingerprint(), live.stack_fingerprint())
    assert after[0] != before[0] and after[1] != before[1]
    assert "go" in live.CODE_AND_STACK


def test_every_apply_is_server_side_and_takes_back_what_another_manager_set(fake):
    # kubectl set env, or a fault's patch, owns the fields it changed: kind-up forces the manifests' values back.
    cluster.up()
    applies = [args[8:] for args in fake.kubectl_calls() if args[8:9] == ["apply"]]
    assert len(applies) == 2 + len(cluster.STAGES)
    assert all(rest == list(cluster.SERVER_SIDE) + ["--filename", "-"] for rest in applies)


def test_up_makes_the_topics_job_again_right_before_its_stage():
    # Asserted in the order of expected_up: delete, then apply, then the wait. Here: what a Job is, and that it is one.
    assert cluster.JOBS == ("job/kafka-init",) and WORKLOADS["kafka-init"]["kind"] == "Job"
    assert [w for _, waits in cluster.STAGES for w in waits if w.startswith("job/")] == list(cluster.JOBS)


def test_a_topics_job_that_failed_stops_up_at_once_with_its_reason(fake):
    fake.kubeconfig.write_text("made up")
    fake.job_statuses = [
        {"failed": 1, "conditions": [{"type": "Failed", "status": "True", "message": "BackoffLimitExceeded"}]}
    ]
    slept = []
    with pytest.raises(cluster.ClusterError, match="job/kafka-init failed: BackoffLimitExceeded"):
        cluster.wait("job/kafka-init", clock=iter([0.0, 0.0, 1000.0]).__next__, sleep=slept.append)
    assert slept == []  # at the first look, not after the 300 s wait


def test_a_failed_pod_of_the_job_counts_before_kubernetes_marks_the_job_failed(fake):
    fake.kubeconfig.write_text("made up")
    fake.job_statuses = [{"failed": 1, "conditions": []}]
    with pytest.raises(cluster.ClusterError, match="1 pod"):
        cluster.wait("job/kafka-init", clock=iter([0.0, 0.0, 1000.0]).__next__, sleep=lambda s: None)


def test_a_running_job_is_looked_at_again_until_it_is_done(fake):
    fake.kubeconfig.write_text("made up")
    fake.job_statuses = [{"active": 1}, {"active": 1}, {"conditions": [{"type": "Complete", "status": "True"}]}]
    slept = []
    cluster.wait("job/kafka-init", clock=lambda: 0.0, sleep=slept.append)
    assert slept == [cluster.JOB_POLL_SECONDS, cluster.JOB_POLL_SECONDS]


def test_a_job_that_never_finishes_stops_at_the_end_of_the_wait(fake):
    fake.kubeconfig.write_text("made up")
    fake.job_statuses = [{"active": 1}]
    times = iter([0.0, 100.0, 299.0, 300.0])
    slept = []

    def sleep(seconds: float) -> None:  # a wait that never ends fails here at once, not after the runner's limit
        slept.append(seconds)
        assert len(slept) < 100, "the wait for a Job that never finishes never ended"

    with pytest.raises(cluster.ClusterError, match="did not finish within 300 s"):
        cluster.wait("job/kafka-init", clock=lambda: next(times), sleep=sleep)
    assert len(slept) == 2


def test_the_two_consumers_are_replaced_never_rolled_and_the_others_roll():
    # Week 5's review: a rolling update ran the old and the new consumer together. Compose recreates a container.
    for name in ("ledger-consumer", "payment-confirmer"):
        assert WORKLOADS[name]["spec"]["strategy"] == {"type": "Recreate"}
    for name in ("payments-api", "webhook-receiver"):
        assert "strategy" not in WORKLOADS[name]["spec"]  # Kubernetes' rolling update: old and new serve a moment


ACCESS = {doc["kind"]: doc for doc in DOCS["01-klaxon-access.yaml"]}


def test_klaxons_reader_may_only_get_list_and_watch_pods_events_and_workloads_in_the_namespace():
    role = ACCESS["Role"]
    assert role["rules"] == [
        {"apiGroups": [""], "resources": ["pods", "events"], "verbs": ["get", "list", "watch"]},
        {
            "apiGroups": ["apps"],
            "resources": ["deployments", "replicasets", "statefulsets"],
            "verbs": ["get", "list", "watch"],
        },
    ]
    allowed = {resource for rule in role["rules"] for resource in rule["resources"]}
    assert not allowed & {"secrets", "configmaps", "pods/log", "pods/exec", "serviceaccounts", "*"}
    assert {verb for rule in role["rules"] for verb in rule["verbs"]} == {"get", "list", "watch"}
    binding = ACCESS["RoleBinding"]
    assert binding["roleRef"] == {"apiGroup": "rbac.authorization.k8s.io", "kind": "Role", "name": cluster.READER}
    assert binding["subjects"] == [{"kind": "ServiceAccount", "name": cluster.READER, "namespace": cluster.NAMESPACE}]
    assert ACCESS["ServiceAccount"]["automountServiceAccountToken"] is False  # no pod ever runs with it
    assert not [o for o in OBJECTS if o["kind"] in ("ClusterRole", "ClusterRoleBinding")]  # nothing cluster-wide


def test_the_readers_kubeconfig_holds_a_token_of_its_own_readable_by_this_user_only(fake, monkeypatch, tmp_path):
    monkeypatch.setattr(cluster, "READER_KUBECONFIG", tmp_path / "reader.kubeconfig")
    fake.kubeconfig.write_text("made up")
    path = cluster.make_reader_kubeconfig()
    assert path.stat().st_mode & 0o777 == 0o600
    config = json.loads(path.read_text())
    assert config["users"] == [{"name": cluster.READER, "user": {"token": fake.token}}]
    assert config["clusters"][0]["cluster"]["server"] == SERVER and config["current-context"] == cluster.READER_CONTEXT
    assert config["contexts"][0]["context"]["namespace"] == cluster.NAMESPACE
    assert ["create", "token", cluster.READER, "--duration=3600s"] in [args[8:] for args in fake.kubectl_calls()]
    # Made again for the next run: never added to, never left as it was.
    fake.token = "another-made-up-token"
    cluster.make_reader_kubeconfig()
    assert json.loads(path.read_text())["users"][0]["user"]["token"] == "another-made-up-token"


def test_no_readers_kubeconfig_for_a_cluster_that_is_not_on_this_mac(fake, monkeypatch, tmp_path):
    monkeypatch.setattr(cluster, "READER_KUBECONFIG", tmp_path / "reader.kubeconfig")
    fake.kubeconfig.write_text("made up")
    fake.server = "https://10.0.0.9:6443"
    with pytest.raises(cluster.ClusterError, match="not on this Mac"):
        cluster.make_reader_kubeconfig()
    assert not (tmp_path / "reader.kubeconfig").exists()


def test_the_reader_kubectl_names_the_readers_own_file_and_context(fake, monkeypatch, tmp_path):
    reader = tmp_path / "reader.kubeconfig"
    monkeypatch.setattr(cluster, "READER_KUBECONFIG", reader)
    with pytest.raises(cluster.ClusterError, match="missing"):
        cluster.reader_kubectl("get", "pods")
    reader.write_text("made up")
    cluster.reader_kubectl("get", "pods", "--output", "json")
    *_, check, call = fake.kubectl_calls()
    for args in (check, call):
        assert args[:6] == ["--kubeconfig", str(reader), "--context", cluster.READER_CONTEXT, "--namespace", "klaxon"]
    assert call[8:] == ["get", "pods", "--output", "json"]


# kind's deployer, against a made-up cluster: a Deployment and its ReplicaSets, as kubectl gives them.

GOOD_API = {
    "PROVIDER_BREAKER": "on",
    "CHARGE_AMOUNT_UNIT": "cents",
    "REFUND_CONNECTION": "returned",
    "API_LOG_LEVEL": "info",
}


class MadeUpCluster:
    """The payments API's Deployment and its ReplicaSets, as `kubectl get ... --output json` describes them; each
    patch makes a new revision. Made up for the tests: not a cluster."""

    def __init__(self, ready: bool = True, rolling: bool = False) -> None:
        self.calls: list[list[str]] = []
        self.version, self.revision, self.ready, self.rolling = 100, 1, ready, rolling
        self.env = [{"name": "DATABASE_URL", "valueFrom": {"secretKeyRef": {"name": "s", "key": "k"}}}]
        inside = deploys.SERVICES[
            "payments-api"
        ]  # each setting by its name in the container: API_LOG_LEVEL is LOG_LEVEL
        self.env += [{"name": inside[name][0], "value": value} for name, value in GOOD_API.items()]
        self.sets = [self._set(1)]
        # None, or "moved" (another change got there first), "other", or "applied" (applied, its answer lost)
        self.refuse = None
        self.moves_after_read = False  # a change by hand lands right after the next read of the Deployment
        self.down = None  # None, or the kubectl call that fails: "get" or "rollout"

    def _set(self, revision: int) -> dict:
        template = {"spec": {"containers": [{"name": "payments-api", "env": json.loads(json.dumps(self.env))}]}}
        return {
            "metadata": {
                "uid": f"rs-uid-{revision}",
                "annotations": {cluster.REVISION: str(revision)},
                "ownerReferences": [{"uid": "deployment-uid"}],
            },
            "spec": {"template": template},
        }

    def deployment(self) -> dict:
        n = 1 if self.ready else 0
        return {
            "metadata": {
                "uid": "deployment-uid",
                "generation": self.revision,
                "resourceVersion": str(self.version),
                "annotations": {cluster.REVISION: str(self.revision)},
            },
            "spec": {"replicas": 1, "template": {"spec": {"containers": [{"name": "payments-api", "env": self.env}]}}},
            "status": {
                "observedGeneration": self.revision,
                "replicas": 2 if self.rolling else 1,  # rolling: the older revision's pod still counted
                "updatedReplicas": 1,
                "readyReplicas": n,
                "availableReplicas": n,
            },
        }

    def __call__(self, *args: str, timeout: float = 600) -> str:
        self.calls.append(list(args))
        if self.down == "get" and args[0] == "get":
            raise cluster.ClusterError("kubectl get failed (1): made up")
        if args[:2] == ("get", "deployment"):
            answer = json.dumps(self.deployment())
            if self.moves_after_read:  # REFUND_CONNECTION set by hand, just after this read
                self.moves_after_read, self.version = False, self.version + 1
                self.env[3] = dict(self.env[3], value="kept")
            return answer
        if args[:2] == ("get", "replicasets"):
            return json.dumps({"items": self.sets})
        if args[:2] == ("patch", "deployment"):
            steps = json.loads(args[args.index("--patch") + 1])
            tested = {"op": "test", "path": "/metadata/resourceVersion", "value": str(self.version)}
            if self.refuse in ("moved", "other") or steps[0] != tested:  # as Kubernetes refuses a failed test step
                if self.refuse == "moved":
                    self.version += 1
                raise cluster.ClusterError("kubectl patch failed (1): made up")
            for step in steps[1:]:
                index = int(step["path"].split("/")[-2])
                self.env[index] = dict(self.env[index], value=step["value"])
            self.version, self.revision = self.version + 1, self.revision + 1
            self.sets.append(self._set(self.revision))
            if self.refuse == "applied":
                raise cluster.ClusterError("kubectl patch failed: the connection was lost (made up)")
            return "deployment.apps/payments-api patched\n"
        if args[:2] == ("rollout", "status") and self.down == "rollout":
            raise cluster.ClusterError("kubectl rollout status failed (1): timed out (made up)")
        return ""


def deployer(tmp_path, made_up):
    log = cluster.deploys.DeployLog(tmp_path / "deploys-kind.jsonl")
    return cluster.ClusterDeployer(log, kubectl=made_up, ensure_local=lambda: None, clock=lambda: 1_800_000_000.0)


def test_kinds_deployer_names_the_running_revision_by_its_replica_sets_uid(tmp_path):
    made_up = MadeUpCluster()
    running = deployer(tmp_path, made_up).running("payments-api")
    assert running.container == cluster.hashlib.sha256(b"rs-uid-1").hexdigest() and running.settings == GOOD_API


def test_a_deployment_mid_rollout_is_not_one_running_revision(tmp_path):
    with pytest.raises(cluster.deploys.DeployError, match="not one revision: a rollout is going on"):
        deployer(tmp_path, MadeUpCluster(rolling=True)).running("payments-api")


def test_a_bad_revision_whose_pod_is_not_ready_is_still_the_one_running_and_can_be_rolled_back(tmp_path):
    # Week 6, item 5 (the review's finding 2): a fault's revision whose pod fails its readiness check (faults 2 and 6
    # can) is the revision running, as on Compose, so Klaxon can plan its rollback and run it.
    made_up = MadeUpCluster(ready=False)
    deploying = deployer(tmp_path, made_up)
    assert deploying.running("payments-api").settings == GOOD_API
    bad = GOOD_API | {"CHARGE_AMOUNT_UNIT": "dollars"}
    first = deploying.deploy("payments-api", bad, by="klaxon.faults")
    expect = cluster.deploys.Expect(first.container, bad, first.seq)
    back = deploying.deploy("payments-api", GOOD_API, by="Klaxon, approved request r-made-up", expect=expect)
    assert back is not None and back.settings == GOOD_API and back.replaced_settings == bad


def test_a_change_made_between_klaxons_check_and_its_patch_is_refused_not_overwritten(tmp_path):
    # Week 6, item 5 (finding 3): the patch tests the resourceVersion of the very read its expect was checked on, so a
    # change that lands just after that read makes Kubernetes refuse the patch: nothing is overwritten.
    made_up = MadeUpCluster()
    deploying = deployer(tmp_path, made_up)
    bad = GOOD_API | {"CHARGE_AMOUNT_UNIT": "dollars"}
    first = deploying.deploy("payments-api", bad, by="klaxon.faults")
    made_up.moves_after_read = True
    expect = cluster.deploys.Expect(first.container, bad, first.seq)
    with pytest.raises(cluster.deploys.DeployChanged, match="changed since it was read"):
        deploying.deploy("payments-api", GOOD_API, by="Klaxon, approved request r-made-up", expect=expect)
    assert made_up.env[3]["value"] == "kept" and made_up.env[2]["value"] == "dollars"  # the change by hand stands
    assert deploying.log.latest("payments-api").seq == first.seq  # and nothing more was logged


def test_a_patch_applied_whose_answer_was_lost_is_a_deploy_done_and_logged(tmp_path):
    # Week 6, item 5 (finding 5): kubectl failed, but the cluster had applied the patch: the rollout is waited on and
    # logged, never said to be "nothing was deployed".
    made_up = MadeUpCluster()
    made_up.refuse = "applied"
    bad = GOOD_API | {"CHARGE_AMOUNT_UNIT": "dollars"}
    record = deployer(tmp_path, made_up).deploy("payments-api", bad, by="klaxon.faults")
    assert record.settings == bad and record.replaced_settings == GOOD_API
    assert ["rollout", "status", "deployment/payments-api", "--timeout=300s"] in made_up.calls


@pytest.mark.parametrize(("down", "said"), [("get", "could not be read"), ("rollout", "rollout was not seen done")])
def test_a_kubectl_call_that_fails_is_a_deploy_error_the_gate_logs_not_a_crash(tmp_path, down, said):
    # Week 6, item 5 (finding 4): the gate and actions catch DeployError (and Compose's StackError), never ClusterError.
    made_up = MadeUpCluster()
    deploying = deployer(tmp_path, made_up)
    made_up.down = down
    with pytest.raises(cluster.deploys.DeployError, match=said) as caught:
        deploying.deploy("payments-api", GOOD_API | {"CHARGE_AMOUNT_UNIT": "dollars"}, by="klaxon.faults")
    assert not isinstance(caught.value, cluster.ClusterError) and deploying.log.latest("payments-api") is None
    if down == "get":
        with pytest.raises(cluster.deploys.DeployError, match="could not be read"):
            deploying.running("payments-api")


def test_verifications_read_of_the_cluster_stops_after_30_seconds(monkeypatch):
    # Week 6, item 5 (finding 10): as its docker reads on Compose, not kubectl's 600 s default, so a hung API server
    # cannot stretch one health round far past verification's 180 s.
    from klaxon.agent import verify

    seen = {}

    def reader(*args, timeout=600):
        seen["args"], seen["timeout"] = args, timeout
        return json.dumps({"items": []})

    monkeypatch.setattr(cluster, "reader_kubectl", reader)
    assert cluster.health_objects() == []
    assert seen["timeout"] == cluster.HEALTH_READ_SECONDS == verify.DOCKER_TIMEOUT
    assert seen["args"] == ("get", cluster.HEALTH_KINDS, "--output", "json")


def test_a_kind_deploy_is_one_patch_tested_on_the_resource_version_then_a_rollout_logged_as_on_compose(tmp_path):
    made_up = MadeUpCluster()
    bad = GOOD_API | {"CHARGE_AMOUNT_UNIT": "dollars"}
    record = deployer(tmp_path, made_up).deploy("payments-api", bad, by="klaxon.faults")
    (patch,) = [c for c in made_up.calls if c[0] == "patch"]
    steps = json.loads(patch[patch.index("--patch") + 1])
    assert steps == [
        {"op": "test", "path": "/metadata/resourceVersion", "value": "100"},
        {"op": "replace", "path": "/spec/template/spec/containers/0/env/1/value", "value": "on"},
        {"op": "replace", "path": "/spec/template/spec/containers/0/env/2/value", "value": "dollars"},
        {"op": "replace", "path": "/spec/template/spec/containers/0/env/3/value", "value": "returned"},
        {"op": "replace", "path": "/spec/template/spec/containers/0/env/4/value", "value": "info"},  # LOG_LEVEL
    ]
    assert ["rollout", "status", "deployment/payments-api", "--timeout=300s"] in made_up.calls
    assert record.settings == bad and record.replaced_settings == GOOD_API and record.by == "klaxon.faults"
    assert record.container == cluster.hashlib.sha256(b"rs-uid-2").hexdigest()
    assert record.replaced_container == cluster.hashlib.sha256(b"rs-uid-1").hexdigest()
    assert cluster.deploys.DeployLog(tmp_path / "deploys-kind.jsonl").records() == [record]


def test_a_kind_deploy_of_the_settings_it_runs_does_nothing(tmp_path):
    made_up = MadeUpCluster()
    assert deployer(tmp_path, made_up).deploy("payments-api", GOOD_API, by="x") is None
    assert not [c for c in made_up.calls if c[0] in ("patch", "rollout")]


def test_a_kind_deploy_that_expects_what_no_longer_runs_changes_nothing(tmp_path):
    made_up = MadeUpCluster()
    expect = cluster.deploys.Expect(container="0" * 64, settings=GOOD_API, seq=1)
    with pytest.raises(cluster.deploys.DeployChanged):
        deployer(tmp_path, made_up).deploy(
            "payments-api", GOOD_API | {"REFUND_CONNECTION": "kept"}, by="x", expect=expect
        )
    assert not [c for c in made_up.calls if c[0] == "patch"]


@pytest.mark.parametrize("refuse, error", [("moved", "DeployChanged"), ("other", "DeployError")])
def test_a_patch_the_cluster_refuses_deploys_nothing_and_says_whether_the_deployment_moved(tmp_path, refuse, error):
    made_up = MadeUpCluster()
    made_up.refuse = refuse
    with pytest.raises(cluster.deploys.DeployError) as raised:
        deployer(tmp_path, made_up).deploy("payments-api", GOOD_API | {"REFUND_CONNECTION": "kept"}, by="x")
    assert type(raised.value).__name__ == error
    assert cluster.deploys.DeployLog(tmp_path / "deploys-kind.jsonl").records() == []


def test_a_kind_deploy_needs_each_setting_in_the_manifest_already(tmp_path):
    made_up = MadeUpCluster()
    made_up.env = [item for item in made_up.env if item["name"] != "REFUND_CONNECTION"]
    with pytest.raises(cluster.deploys.DeployError, match="does not set REFUND_CONNECTION"):
        deployer(tmp_path, made_up).deploy("payments-api", GOOD_API | {"CHARGE_AMOUNT_UNIT": "dollars"}, by="x")
    assert not [c for c in made_up.calls if c[0] == "patch"]


def test_kinds_deploy_log_is_its_own(monkeypatch, tmp_path):
    monkeypatch.delenv("KLAXON_KIND_DEPLOY_LOG", raising=False)
    assert cluster.kind_log_path() == Path.home() / ".klaxon" / "deploys-kind.jsonl"
    assert cluster.kind_log_path() != cluster.deploys.default_log_path() or "KLAXON_DEPLOY_LOG" in cluster.os.environ
    monkeypatch.setenv("KLAXON_KIND_DEPLOY_LOG", str(tmp_path / "x.jsonl"))
    assert cluster.kind_log_path() == tmp_path / "x.jsonl"
    assert cluster.ClusterDeployer(kubectl=MadeUpCluster()).log.path == tmp_path / "x.jsonl"


def test_the_reader_command_makes_the_readers_kubeconfig_and_never_prints_its_token(
    fake, monkeypatch, tmp_path, capsys
):
    monkeypatch.setattr(cluster, "READER_KUBECONFIG", tmp_path / "reader.kubeconfig")
    fake.kubeconfig.write_text("made up")
    assert cluster.main(["reader"]) == 0
    out = capsys.readouterr().out
    assert "for 60 minutes" in out and fake.token not in out
    assert json.loads((tmp_path / "reader.kubeconfig").read_text())["users"][0]["user"]["token"] == fake.token


@pytest.mark.parametrize("token", ["", "two words"])
def test_no_readers_kubeconfig_without_one_whole_token(fake, monkeypatch, tmp_path, token):
    monkeypatch.setattr(cluster, "READER_KUBECONFIG", tmp_path / "reader.kubeconfig")
    fake.kubeconfig.write_text("made up")
    fake.token = token
    with pytest.raises(cluster.ClusterError, match="gave no token"):
        cluster.make_reader_kubeconfig()
    assert not (tmp_path / "reader.kubeconfig").exists()


def test_kinds_deployer_takes_only_a_replica_set_its_own_deployment_owns(tmp_path):
    made_up = MadeUpCluster()
    foreign = made_up._set(1)  # the same revision number, but another Deployment's
    foreign["metadata"] |= {"uid": "someone-elses", "ownerReferences": [{"uid": "another-deployment"}]}
    made_up.sets.append(foreign)
    running = deployer(tmp_path, made_up).running("payments-api")
    assert running.container == cluster.hashlib.sha256(b"rs-uid-1").hexdigest()


def test_the_readers_kubeconfig_is_never_written_for_a_server_off_this_mac_even_if_the_two_reads_differ(
    fake, monkeypatch, tmp_path
):
    # The file is written from a second read of the cluster's kubeconfig: it is checked again, on its own.
    monkeypatch.setattr(cluster, "READER_KUBECONFIG", tmp_path / "reader.kubeconfig")
    fake.kubeconfig.write_text("made up")
    fake.raw_server = "https://10.0.0.9:6443"
    with pytest.raises(cluster.ClusterError, match="not on this Mac"):
        cluster.make_reader_kubeconfig()
    assert not (tmp_path / "reader.kubeconfig").exists()

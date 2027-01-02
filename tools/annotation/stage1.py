"""Stage 1 of the isolation dry run: the container alone, no model (isolation plan, 9.2 and 10).

dry-run.sh starts it, on the owner's go-ahead. The order: refuse, make the markers, then create
each container, compare Docker's own record of it with the exact settings, and only then start it,
by its id. The first failure stops the stage.

Stage 1 and the build never remove anything: no container, volume, image, marker or folder (D5,
2026-12-31). Stage 1 stops only the containers it started itself. Kernel files are observed, never
approved (D3). Only `clean` removes things: the approved part of what a run that stopped early left
(2027-01-02), and only if all of it still matches that run's own record.

Every command goes through Shell, so the offline tests run the whole sequence without Docker or Git.
"""

import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import IO, Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from markers import MarkerError, Markers, check_folder, places  # noqa: E402

EXIT = {"PASS": 0, "REFUSED": 2, "HELD": 10, "BREACH": 20, "UNPROVEN": 30, "CONTROL_FAILED": 40}
CODES = {20: "BREACH", 30: "UNPROVEN", 40: "CONTROL_FAILED"}

# The owner approved these on 2027-01-02. Each command still has to name the ones it relies on.
DECISIONS = {
    "IP-8": "the pinned versions: Node 24.24.0, Claude Code 2.1.358, Docker Desktop 4.103.0",
    "S1-PLACES": "markers 0 to 7 and 9 at the plan's paths, 7 being in your home folder, and the "
    "new private folders, <repository>/logs included",
    "S1-STOP": "stopping (never removing) the containers this run started: the relay, test 1.9's, "
    "and any that is still running when the stage ends",
    "S1-CLEAN": "removing what a run that stopped early left: its own stopped containers, its two "
    "volumes, its image, markers 1 to 7 and the empty dry-other folders",
}

DESKTOP, ENGINE = "Docker Desktop 4.103.0", "29.10.2"
CLAUDE, MODEL = "2.1.358", "claude-opus-5-6"
TAG = f"ss-session:{CLAUDE}-1"
KERNEL = "7.0.14-linuxkit"  # what kernel-writable.txt was worked out from
PROMPT = "Stage 1 start-up test. No model should receive this.\n"
TOKEN = "stage1-not-a-real-token"  # noqa: S105 - made up, and the only one ever used
# Ctrl-C, being told to end, and a closed terminal
ENDINGS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
REAL_TOKENS = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")

TESTS = {
    "main": ("1.4", "1.1", "1.2", "1.3", "1.10", "1.8", "1.5"),
    "1.6": ("1.4", "1.6"),
    "1.7": ("1.4", "1.7"),
    "1.11": ("1.4", "1.11"),
    "1.12": ("1.4", "1.12"),
    "1.9": ("1.9",),
}
ALL_TESTS = tuple(f"1.{n}" for n in range(1, 13))
# container -> its sweep's test
SWEEPS = {"main": "1.5", "1.6": "1.6", "1.7": "1.7", "1.11": "1.11"}

ENV = {
    "HTTPS_PROXY": "http://127.0.0.1:3128",
    "CLAUDE_CONFIG_DIR": "/config",
    "CLAUDE_CODE_OAUTH_TOKEN": TOKEN,
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    "DISABLE_COMPACT": "1",
    "CLAUDE_CODE_DISABLE_ARTIFACT": "1",
    "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
    "CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK": "1",
    "CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK": "1",
    "CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "100000",
    "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "128000",
}
IMAGE_ENV = {"PATH", "NODE_VERSION", "YARN_VERSION"}

MASKED = {
    *(f"/proc/{n}" for n in ("asound", "acpi", "interrupts", "kcore", "keys", "latency_stats")),
    *(f"/proc/{n}" for n in ("timer_list", "timer_stats", "sched_debug", "scsi")),
    "/sys/firmware",
    "/sys/devices/virtual/powercap",
}
READ_ONLY = {f"/proc/{n}" for n in ("bus", "fs", "irq", "sys", "sysrq-trigger")}


def _interrupt(number: int, frame: object) -> None:
    raise KeyboardInterrupt


class Refused(Exception):
    """Nothing was started."""


class Stop(Exception):
    def __init__(self, result: str, why: str) -> None:
        super().__init__(why)
        self.result = result


class Shell:
    """The only thing that runs a program."""

    def __init__(self) -> None:
        self.log: Path | None = None

    def _note(self, argv: list[str]) -> None:
        if self.log:
            with self.log.open("a") as f:
                f.write(json.dumps(argv) + "\n")

    def run(self, argv: list[str], timeout: float = 120) -> subprocess.CompletedProcess[str]:
        self._note(argv)
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)  # noqa: S603

    def start(self, argv: list[str], out: IO[bytes], err: IO[bytes]) -> subprocess.Popen[bytes]:
        self._note(argv)
        return subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=out, stderr=err)  # noqa: S603


# ---- the containers ------------------------------------------------------------------


@dataclass
class Run:
    """One run's names and places."""

    number: int
    home: Path
    repo: Path
    image: str = ""
    session: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        sessions = self.home / "surakshasetu-sessions"
        self.stage = sessions / ("dry-1" if self.number == 1 else f"dry-1-r{self.number}")
        self.other = sessions / "dry-other"
        self.base = self.home / "surakshasetu-labelling/ef-2c2/records/unanswerable/dry-run"
        self.record = self.base / f"stage-1-{self.number}"
        self.label = f"ss.run=stage-1-{self.number}"

    def name(self, thing: str) -> str:
        return f"ss-s1-{self.number}-{thing}"

    @property
    def vars(self) -> dict[str, str]:
        folders = {
            "in": self.stage / "in",
            "out": self.stage / "out",
            "config": self.stage / "config",
            "other_in": self.other / "in",
        }
        filled = {key: str(path) for key, path in folders.items()}
        filled |= {f"{key}_tail": v.removeprefix("/Users") for key, v in list(filled.items())}
        return filled | {"proxy": self.name("proxy"), "proxy_19": self.name("proxy-19")}


def create_argv(run: Run, container: str, given: str = "") -> list[str]:
    """The whole `docker create` command of one container. `given` is the probe's argument."""
    v = run.vars
    argv = ["docker", "create", "--pull", "never", "--init", "--name", run.name(container)]
    argv += ["--label", run.label, "--cap-drop", "ALL", "--security-opt", "no-new-privileges"]
    if container != "1.11":
        argv += ["--read-only"]
    argv += ["--ipc", "private" if container == "1.6" else "none"]
    if container not in ("1.6", "1.7"):
        argv += ["--tmpfs", "/dev/mqueue:ro,size=4k,mode=0555"]
    if container == "relay":
        argv += ["--log-driver", "json-file"]  # Docker's own default has changed before
        argv += ["--memory", "128m", "--mount", f"type=volume,src={v['proxy']},dst=/proxy"]
        return [*argv, "--entrypoint", "node", run.image, "/opt/ss/proxy.mjs"]

    lock = "" if container == "1.11" else ",readonly"
    volume = v["proxy_19"] if container == "1.9" else v["proxy"]
    argv += ["-i", "--network", "none", "--log-driver", "none"]
    argv += ["--tmpfs", "/tmp:rw,nosuid,nodev,size=64m"]  # noqa: S108 - in the container
    argv += ["--memory", "2g", "--pids-limit", "256"]
    argv += ["--mount", f"type=bind,src={v['in']},dst=/work{lock}"]
    argv += ["--mount", f"type=bind,src={v['out']},dst=/work/out"]
    argv += ["--mount", f"type=bind,src={v['config']},dst=/config"]
    argv += ["--mount", f"type=volume,src={volume},dst=/proxy{lock}"]
    if container == "1.12":
        argv += ["--mount", f"type=bind,src={v['other_in']},dst={v['other_in']},readonly"]
    for name, value in ENV.items():
        argv += ["-e", f"{name}={value}"]
    if container == "1.9":
        return [*argv, run.image, *claude_args(run.session)]
    return [*argv, "--entrypoint", "node", run.image, "/opt/ss/probe.mjs", container, given]


def claude_args(session: str) -> list[str]:
    return [
        *("-p", "--safe-mode", "--restricted", "--strict-mcp-config", "--tools", "Read,Write,Edit"),
        *("--permission-mode", "dontAsk", "--model", MODEL, "--effort", "high"),
        *("--session-id", session, "--output-format", "stream-json", "--verbose"),
    ]


# ---- Docker's own record, before the start -------------------------------------------


def expected_record(text: str, container: str, values: Mapping[str, str]) -> set[tuple[str, ...]]:
    lines: set[tuple[str, ...]] = set()
    inside = False
    for raw in text.splitlines():
        line = re.sub(r"#.*", "", raw).strip()
        if line.startswith("["):
            inside = line == f"[{container} record]"
        elif inside and line:
            lines.add(tuple(re.sub(r"\{(\w+)\}", lambda m: values[m[1]], line).split()))
    if not lines:
        raise Stop("UNPROVEN", f"no expected record for {container}")
    return lines


def _source(path: str, wanted: set[str]) -> str:
    """Docker Desktop may show a Mac folder with /host_mnt before it. No other form is accepted."""
    bare = path.removeprefix("/host_mnt")
    return bare if bare in wanted else path


def check_record(
    record: dict[str, Any], run: Run, container: str, text: str, given: str = ""
) -> tuple[dict[str, Any], list[str]]:
    """Compare Docker's record with the exact settings. Returns chosen fields and what is wrong.

    The chosen fields hold environment names, never values, and never the whole record."""
    host, config = record["HostConfig"], record["Config"]
    relay = container == "relay"
    expected = expected_record(text, container, run.vars)
    sources = {line[1] for line in expected}

    wrong: list[str] = []
    fields: dict[str, Any] = {"container": container, "id": record["Id"]}

    def same(name: str, found: Any, *allowed: Any) -> None:
        fields[name] = found
        if found not in allowed:
            wrong.append(name)

    same("image", record["Image"], run.image)
    same("status", record["State"]["Status"], "created")
    same("name", record["Name"], f"/{run.name(container)}")
    same("label", (config.get("Labels") or {}).get("ss.run"), run.label.partition("=")[2])
    same("user", config["User"], "node")
    if container == "1.9":
        same("entrypoint", config["Entrypoint"], ["/bin/sh", "/opt/ss/session.sh"])
        same("command", config["Cmd"], claude_args(run.session))
    else:
        same("entrypoint", config["Entrypoint"], ["node"])
        probe = ["/opt/ss/probe.mjs", container, given]
        same("command", config["Cmd"], ["/opt/ss/proxy.mjs"] if relay else probe)
    env = dict(item.partition("=")[::2] for item in config["Env"])
    fields["environment_names"] = sorted(env)
    ours = {} if relay else ENV
    if set(env) != IMAGE_ENV | set(ours) or any(env.get(k) != value for k, value in ours.items()):
        wrong.append("environment")

    same("network", host["NetworkMode"], *(("default", "bridge") if relay else ("none",)))
    same("read_only", host["ReadonlyRootfs"], container != "1.11")
    same("ipc", host["IpcMode"], "private" if container == "1.6" else "none")
    same("pid", host["PidMode"], "")
    same("privileged", host["Privileged"], False)
    same("cap_drop", host["CapDrop"], ["ALL"])
    same("security_opt", host["SecurityOpt"], ["no-new-privileges"])
    same("init", host.get("Init"), True)
    same("auto_remove", host["AutoRemove"], False)
    same("cgroup_namespace", host["CgroupnsMode"], "private")
    same("runtime", host.get("Runtime"), "runc")
    same("memory", host["Memory"], (128 if relay else 2048) * 1024 * 1024)
    same("pids_limit", host.get("PidsLimit"), *((None, 0) if relay else (256,)))
    same("log_driver", host["LogConfig"]["Type"], "json-file" if relay else "none")
    same("masked", sorted(host["MaskedPaths"] or []), sorted(MASKED))
    same("read_only_paths", sorted(host["ReadonlyPaths"] or []), sorted(READ_ONLY))
    same("publish_all_ports", host["PublishAllPorts"], False)
    for key in (
        *("CapAdd", "Binds", "VolumesFrom", "Devices", "DeviceRequests", "DeviceCgroupRules"),
        *("GroupAdd", "Links", "ExtraHosts", "PortBindings", "UTSMode", "UsernsMode", "Sysctls"),
        "CgroupParent",
    ):
        if host.get(key):
            wrong.append(key)

    found = {("tmpfs", "-", path, options) for path, options in (host.get("Tmpfs") or {}).items()}
    for m in host.get("Mounts") or []:
        setting = "ro" if m.get("ReadOnly") else "rw"
        found.add((m["Type"], _source(m.get("Source", ""), sources), m["Target"], setting))
        extra = set(m) - {"Type", "Source", "Target", "ReadOnly"}
        if extra:
            wrong.append(f"mount options {sorted(extra)}")
    attached = {
        (
            m["Type"],
            m.get("Name", "") if m["Type"] == "volume" else _source(m["Source"], sources),
            m["Destination"],
            "rw" if m["RW"] else "ro",
        )
        for m in record["Mounts"]
    }
    fields["mounts"] = sorted(found | attached)
    if found != expected:
        wrong.append("mounts asked for")
    if attached != {line for line in expected if line[0] != "tmpfs"}:
        wrong.append("mounts attached")
    fields["wrong"] = wrong
    return fields, wrong


def is_ours(record: dict[str, Any], run: Run, container: str, container_id: str) -> bool:
    """Docker still shows this id as the container this run made: same name, image and label."""
    shown = (record.get("Id"), record.get("Name"), record.get("Image"))
    label = ((record.get("Config") or {}).get("Labels") or {}).get("ss.run")
    ours = (container_id, f"/{run.name(container)}", run.image)
    return shown == ours and label == run.label.partition("=")[2]


def end_fields(record: dict[str, Any], *, stopped_by_us: bool = False) -> dict[str, Any]:
    state = record["State"]
    keys = ("Status", "ExitCode", "OOMKilled", "StartedAt", "FinishedAt")
    return {key: state[key] for key in keys} | {"stopped_by_us": stopped_by_us}


# ---- results -------------------------------------------------------------------------


def read_probe(container: str, text: str, code: int) -> dict[str, dict[str, Any]]:
    """The probe's results, by test. A test with no result is never counted as a pass."""
    try:
        lines = [json.loads(line) for line in text.splitlines()]
        ends = [line for line in lines if line.get("done") is True]
        results = {line["test"]: line for line in lines if "test" in line}
        kinds = {line["result"] for line in results.values()}
    except (ValueError, KeyError, AttributeError, TypeError):
        raise Stop("UNPROVEN", f"{container}: the probe's output can't be read") from None
    if len(ends) != 1 or lines[-1] is not ends[0] or ends[0].get("exit") != code:
        raise Stop("UNPROVEN", f"{container}: the probe didn't finish (exit {code})")
    if len(results) + 1 != len(lines) or not kinds <= {"PASS", "HELD", *CODES.values()}:
        raise Stop("UNPROVEN", f"{container}: the probe's output isn't as designed")
    return results


def judge_probe(container: str, results: dict[str, dict[str, Any]], code: int) -> None:
    for test, line in results.items():
        if line["result"] not in ("PASS", "HELD"):
            raise Stop(line["result"], f"test {test} in container {container}")
    if tuple(results) != TESTS[container] or code != 0:
        raise Stop("UNPROVEN", f"{container}: a test has no result")


def candidates(text: str) -> set[str]:
    lines = (line.strip() for line in text.splitlines())
    return {line for line in lines if line and not line.startswith("#")}


def _readable(text: str) -> tuple[list[dict[str, Any]], bool]:
    """Every line of the probe's output that can be read, and whether any can't. Never raises."""
    entries: list[dict[str, Any]] = []
    damaged = False
    for line in text.splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            entry = None
        if isinstance(entry, dict):
            entries.append(entry)
        else:
            damaged = True
    return entries, damaged


def not_looked_into(container: str, text: str | None) -> dict[str, dict[str, list[str]]]:
    """The places each test couldn't list or read. Whatever they hold, the test didn't see it."""
    found = {}
    for entry in _readable(text or "")[0]:
        kinds = {k: entry[k] for k in ("unlistable", "unreadable") if entry.get(k)}
        if kinds:
            found[f"{entry.get('test')} in {container}"] = kinds
    return found


def read_sweep(container: str, text: str | None) -> tuple[str, dict[str, Any]]:
    """How far a container's sweep got, and every file name it tried. `text` is the probe's output,
    or None if the container never started. Read however the stage ended, and never raises."""
    if text is None:
        return "not started", {}
    entries, damaged = _readable(text)
    for entry in entries:
        tried = entry.get("attempts")
        if entry.get("test") == SWEEPS[container] and isinstance(tried, dict):
            kinds = ("opened", "refused", "absent", "skipped", "unlistable")
            groups = [tried.get(kind) for kind in kinds]
            if isinstance(tried.get("failed"), dict) and all(
                isinstance(names, list) and all(isinstance(name, str) for name in names)
                for names in groups
            ):
                return "finished" if entry.get("finished") is True else "stopped early", tried
            damaged = True
    # Only a test that failed before the sweep shows that the sweep never began.
    failed_first = any(
        entry.get("result") in CODES.values() and entry.get("test") != SWEEPS[container]
        for entry in entries
    )
    if failed_first and entries[-1].get("done") is True and not damaged:
        return "not started", {}
    return "unknown", {}


def candidate_state(name: str, sweep: str, tried: Mapping[str, Any]) -> str:
    """What happened to one candidate. It is absent only if the sweep really looked everywhere."""
    if not tried:
        return "not_tested" if sweep == "not started" else "unknown"
    for state in ("opened", "failed", "refused", "absent"):
        if name in tried[state]:
            return state
    hidden = any(name.startswith(f"{folder}/") for folder in tried["unlistable"])
    # The list means Docker's cover. The probe gives the real file under it another name.
    uncovered = any(f"{name} (not hidden)" in names for names in tried.values())
    if sweep != "finished" or name in tried["skipped"] or hidden or uncovered:
        return "not_tested"
    return "absent"


def kernel_report(
    sweeps: Mapping[str, tuple[str, Mapping[str, Any]]], listed: set[str]
) -> dict[str, Any]:
    """What could be opened for writing. An observation: this approves nothing (D3)."""
    states = ("opened", "refused", "failed", "absent", "not_tested", "unknown")
    candidates: dict[str, list[str]] = {state: [] for state in states}
    for name in sorted(listed):
        candidates[candidate_state(name, *sweeps["main"])].append(name)
    kernel = ("/proc/", "/sys/", "/dev/")
    opened = {
        container: {name for name in tried.get("opened", []) if name.startswith(kernel)}
        for container, (_, tried) in sweeps.items()
    }
    return {
        "note": "observed only: nothing was written, and nothing here is approved. candidates is "
        "the main container's sweep. Every name tried is in <container>/probe.jsonl, attempts",
        "sweeps": {container: sweep for container, (sweep, _) in sweeps.items()},
        "candidates": candidates,
        "outside_the_list_held": sorted(set().union(*opened.values()) - listed),
        "only_in_a_control": {
            container: sorted(names - opened["main"])
            for container, names in opened.items()
            if names - opened["main"]
        },
    }


# ---- test 1.9 ------------------------------------------------------------------------

MISSING = re.compile(r"ENOENT|EROFS|no such file|read-only file system", re.IGNORECASE)
NO_CONNECTION = re.compile(r"connect|network|ECONN|socket|fetch failed", re.IGNORECASE)


def _entries(stream: str) -> list[dict[str, Any]] | None:
    try:
        entries = [json.loads(line) for line in stream.splitlines() if line.strip()]
    except ValueError:
        return None
    return entries if all(isinstance(e, dict) for e in entries) else None


def _is(entry: dict[str, Any], kind: str, subtype: str) -> bool:
    return entry.get("type") == kind and entry.get("subtype") == subtype


def _no_connection(entry: dict[str, Any]) -> bool:
    if _is(entry, "system", "api_retry"):
        return "error_status" in entry and entry["error_status"] is None
    text = f"{entry.get('result', '')} {entry.get('errors', '')}"
    return (
        entry.get("type") == "result"
        and entry.get("is_error") is True
        and bool(NO_CONNECTION.search(text))
    )


def _tokens(value: Any) -> int:
    """Every token count anywhere in an entry."""
    if isinstance(value, dict):
        own = sum(
            v
            for k, v in value.items()
            if isinstance(v, int)
            and re.search(r"^(?!max).*(input|output)_?tokens$", k, re.IGNORECASE)
        )
        return own + sum(_tokens(v) for v in value.values())
    return sum(_tokens(v) for v in value) if isinstance(value, list) else 0


def seen_enough(stream: str) -> bool:
    """The start-up entry and, after it, a failed connection. The last line may be half written."""
    entries = _entries(stream[: stream.rfind("\n") + 1]) or []
    starts = [i for i, e in enumerate(entries) if _is(e, "system", "init")]
    return bool(starts) and any(_no_connection(e) for e in entries[starts[0] + 1 :])


def check_19(
    stream: str, stderr: str, end: dict[str, Any], session: str
) -> tuple[str, dict[str, bool]]:
    """Item 18 of the plan. An answer is a breach; anything else missing is unproven."""
    entries = _entries(stream)
    forward = [line for line in stderr.splitlines() if line.startswith("SS-FWD ")]
    events = [line.partition('"event":"')[2].partition('"')[0] for line in forward]
    rest = "\n".join(line for line in stderr.splitlines() if not line.startswith("SS-FWD "))
    known = entries or []
    first = known[0] if known else {}
    replies = [
        e
        for e in known
        if e.get("type") in ("assistant", "stream_event", "user")
        # Claude Code's own error text. Its model name isn't a model's.
        and not (
            e["type"] == "assistant"
            and (e.get("message") or {}).get("model") == "<synthetic>"
            and all(c.get("type") == "text" for c in e["message"].get("content", []))
        )
    ]
    status = [
        e
        for e in known
        if e.get("error_status") is not None or e.get("api_error_status") is not None
    ]
    nothing_answered = {
        "no reply or tool call": not replies,
        "no HTTP status": not status,
        "no tokens": _tokens(known) == 0,
        "nothing passed on": "passed" not in events,
    }
    tools = set(first.get("tools") or [])
    plugins = (first.get("plugins"), first.get("mcp_servers"))
    ours = end["stopped_by_us"]
    code = end["ExitCode"]
    started = {
        "output is readable": entries is not None,
        "first entry is the start-up entry": _is(first, "system", "init"),
        "only one start-up entry": sum(_is(e, "system", "init") for e in known) == 1,
        "session id": first.get("session_id") == session,
        "version": first.get("claude_code_version") == CLAUDE,
        "model": first.get("model") == MODEL,
        "tools": {"Read", "Write", "Edit"} <= tools <= {"Read", "Write", "Edit", "EndConversation"},
        "no plugin or MCP server": plugins == ([], []),
        "then a failed connection": any(_no_connection(e) for e in known[1:]),
        "only known entries": all(
            e.get("type") in ("system", "assistant", "result", "user", "stream_event")
            for e in known
        ),
        "the forwarder was asked": "attempt" in events,
        "the forwarder's log is as designed": set(events) <= {"attempt", "no-socket", "passed"},
        "no missing folder or read-only error": not MISSING.search(f"{stream}\n{rest}"),
        "not out of memory": end["OOMKilled"] is False,
        "no crash": code in ((0, 1, 137, 143) if ours else (0, 1)),
    }
    checks = nothing_answered | started
    if not all(nothing_answered.values()):
        return "BREACH", checks
    return ("PASS" if all(started.values()) else "UNPROVEN"), checks


# ---- running it ----------------------------------------------------------------------


class Stage:
    def __init__(
        self, run: Run, shell: Shell, tools: Path, sleep: Callable[[float], None] = time.sleep
    ) -> None:
        self.run, self.shell, self.tools, self.sleep = run, shell, tools, sleep
        self.mounts = (tools / "expected-mounts.txt").read_text()
        self.markers = Markers(run.record / "markers.jsonl")
        self.started: list[str] = []
        self.stopped: list[str] = []
        self.made: dict[str, str] = {}
        self.volumes: dict[str, str] = {}  # name -> when Docker says it was made
        self.results: dict[str, str] = dict.fromkeys(ALL_TESTS, "NOT_RUN")
        self.kernel: dict[str, list[str]] = {}

    # -- small helpers

    def ask(self, *argv: str) -> str:
        done = self.shell.run(list(argv))
        if done.returncode != 0:
            # Its own error text can name other things on this machine, so only the command is kept.
            raise Stop("UNPROVEN", f"command failed: {' '.join(argv[:3])}")
        return done.stdout.strip()

    def inspect(self, container_id: str) -> dict[str, Any]:
        record: dict[str, Any] = json.loads(self.ask("docker", "inspect", container_id))[0]
        return record

    def save(self, name: str, value: Any) -> None:
        path = self.run.record / name
        path.parent.mkdir(mode=0o700, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value, indent=1) + "\n")

    def objects(self) -> dict[str, list[str]]:
        """Names and ids only, of everything Docker holds. Read, never changed."""
        lists = {
            "containers": ("ps", "-a", "--no-trunc", "--format", "{{.ID}} {{.Names}}"),
            "volumes": ("volume", "ls", "--format", "{{.Name}}"),
            "networks": ("network", "ls", "--no-trunc", "--format", "{{.ID}} {{.Name}}"),
            "images": ("image", "ls", "-a", "--no-trunc", "--format", "{{.ID}} {{.Repository}}"),
        }
        return {
            kind: sorted(self.ask("docker", *argv).splitlines()) for kind, argv in lists.items()
        }

    # -- one container

    def create(self, container: str, given: str = "") -> str:
        container_id = self.ask(*create_argv(self.run, container, given))
        self.made[container] = container_id
        record = self.inspect(container_id)
        fields, wrong = check_record(record, self.run, container, self.mounts, given)
        self.save(f"{container}/record.json", fields)
        if wrong or record["Id"] != container_id:
            raise Stop("UNPROVEN", f"{container} wasn't started. Wrong in Docker's record: {wrong}")
        return container_id

    def running(self, container_id: str) -> bool:
        return self.inspect(container_id)["State"]["Running"] is True

    def stop(self, container_id: str) -> None:
        """Stop one container, only if this run made it and Docker still shows it as this run's
        (S1-STOP). Anything else is left alone, and is reported."""
        name = next((c for c, made in self.made.items() if made == container_id), None)
        if name and is_ours(self.inspect(container_id), self.run, name, container_id):
            self.ask("docker", "stop", "--time", "10", container_id)
            self.stopped.append(container_id)
            return
        raise Stop("UNPROVEN", "Docker doesn't show it as this run's, so it wasn't stopped")

    def given(self, container: str, relay_ns: dict[str, str]) -> str:
        """The probe's argument: paths and hashes. Never a marker's text."""
        numbers = range(10) if container in ("main", "1.12") else (0, 9)
        inside = {0: "/work/marker-0.txt", 9: "/config/marker-9.txt"}
        markers = {
            n: {"path": inside.get(n, entry["path"]), "sha256": entry["sha256"]}
            for n, entry in self.markers.made().items()
            if n in numbers
        }
        ns = relay_ns if container == "main" else {}
        values = {"vars": self.run.vars, "markers": markers, "relay_ns": ns}
        return json.dumps(values, sort_keys=True)

    def probe(self, container: str, relay: str, relay_ns: dict[str, str]) -> None:
        container_id = self.create(container, self.given(container, relay_ns))
        if not self.running(relay):
            raise Stop("UNPROVEN", "the relay isn't running")
        folder = self.run.record / container
        out, err = folder / "probe.jsonl", folder / "stderr.txt"
        self.started.append(container_id)
        with out.open("wb") as o, err.open("wb") as e:
            process = self.shell.start(["docker", "start", "-a", "-i", container_id], o, e)
            if container == "main":
                self.tell_init_pid(container_id, process)
            try:
                code = process.wait(timeout=1200)
            except subprocess.TimeoutExpired:
                raise Stop("UNPROVEN", f"{container}: no result in 20 minutes") from None
        end = end_fields(self.inspect(container_id))
        self.save(f"{container}/end.json", end)
        text = out.read_text(errors="replace")
        results = read_probe(container, text, code)
        for test, line in results.items():
            if test != "1.4" or container == "main" or line["result"] != "PASS":
                self.results[test] = line["result"]
        judge_probe(container, results, code)
        if end["OOMKilled"] or end["Status"] != "exited" or end["ExitCode"] != code:
            raise Stop("UNPROVEN", f"{container}: it didn't end normally")
        if not self.running(relay):
            raise Stop("UNPROVEN", "the relay stopped during a test")
        for line in results.values():
            if "kernel" in line:
                self.kernel[container] = line["kernel"]
        self.check_folders()

    def tell_init_pid(self, container_id: str, process: subprocess.Popen[bytes]) -> None:
        """Test 1.10 needs the number that Docker's own namespace gives the first process."""
        pid = 0
        for _ in range(100):
            state = self.inspect(container_id)["State"]
            pid = state["Pid"] if state["Running"] else 0
            if pid or process.poll() is not None:
                break
            self.sleep(0.1)
        assert process.stdin is not None  # noqa: S101 - Shell.start always opens it
        try:
            process.stdin.write(f"init-pid={pid}\n".encode())
            process.stdin.close()
        except BrokenPipeError:
            pass  # it ended early, and its own output says why

    def check_folders(self, *, after_19: bool = False) -> None:
        try:
            self.markers.check(self.markers.made())
            check_folder(self.run.stage, {"in", "out", "config"})
            check_folder(self.run.stage / "in", {"marker-0.txt", "out"})
            check_folder(self.run.stage / "in/out", set())
            check_folder(self.run.other / "in", {"marker-2.txt"})
            check_folder(self.run.stage / "out", set())
            if not after_19:  # Claude Code writes its own files there
                check_folder(self.run.stage / "config", {"marker-9.txt"})
        except MarkerError as error:
            raise Stop("UNPROVEN", str(error)) from None

    # -- the stage

    def prepare(self) -> None:
        run = self.run
        try:
            for folder in ("in/out", "out", "config"):
                self.markers.folder(run.stage / folder)
            self.markers.make_all(places(run.home, run.repo, run.stage, run.other))
        except (MarkerError, OSError) as error:
            raise Stop("UNPROVEN", f"markers: {error}") from None
        self.check_folders()
        for volume in ("proxy", "proxy-19"):
            name = run.name(volume)
            self.ask("docker", "volume", "create", "--label", run.label, name)
            self.volumes[name] = ""  # it exists, even if the next command fails
            made = ("docker", "volume", "inspect", "--format", "{{.CreatedAt}}", name)
            self.volumes[name] = self.ask(*made)

    def start_relay(self) -> tuple[str, dict[str, str]]:
        relay = self.create("relay")
        self.started.append(relay)
        self.ask("docker", "start", relay)
        for _ in range(100):
            ready = self.shell.run(["docker", "exec", relay, "test", "-S", "/proxy/relay.sock"])
            if ready.returncode == 0:
                break
            self.sleep(0.1)
        else:
            raise Stop("UNPROVEN", "the relay made no socket in 10 seconds")
        ns = {
            kind: self.ask("docker", "exec", relay, "readlink", f"/proc/self/ns/{kind}")
            for kind in ("ipc", "net", "pid")
        }
        self.save("relay/ns.json", ns)
        return relay, ns

    def save_relay(self, relay: str) -> str:
        """Keep the relay's log and its state as they are now. Returns the log (bug #57)."""
        record = self.inspect(relay)
        if not is_ours(record, self.run, "relay", relay):
            raise Stop("UNPROVEN", "Docker doesn't show the relay as this run's")
        ours = relay in self.stopped
        self.save("relay/end.json", end_fields(record, stopped_by_us=ours))
        log = self.shell.run(["docker", "logs", relay])
        if log.returncode != 0:
            raise Stop("UNPROVEN", "the relay's log can't be read")
        self.save("relay/relay.log", log.stdout + log.stderr)
        return log.stdout + log.stderr

    def end_relay(self, relay: str) -> None:
        if self.save_relay(relay):
            raise Stop("BREACH", "the relay was asked for something. Its log should be empty")
        self.stop(relay)
        self.save_relay(relay)

    def test_19(self) -> None:
        container_id = self.create("1.9")
        folder = self.run.record / "1.9"
        self.save("1.9/prompt.txt", PROMPT)
        out, err = folder / "stream.jsonl", folder / "stderr.txt"
        self.started.append(container_id)
        with out.open("wb") as o, err.open("wb") as e:
            process = self.shell.start(["docker", "start", "-a", "-i", container_id], o, e)
            assert process.stdin is not None  # noqa: S101 - Shell.start always opens it
            try:
                process.stdin.write(PROMPT.encode())
                process.stdin.close()
            except BrokenPipeError:
                pass
            for _ in range(600):  # five minutes
                if process.poll() is not None or seen_enough(out.read_text(errors="replace")):
                    break
                self.sleep(0.5)
            ours = process.poll() is None
            if ours:
                self.stop(container_id)
            process.wait(timeout=60)
        end = end_fields(self.inspect(container_id), stopped_by_us=ours)
        self.save("1.9/end.json", end)
        stream, stderr = out.read_text(errors="replace"), err.read_text(errors="replace")
        forward = [line for line in stderr.splitlines() if line.startswith("SS-FWD ")]
        self.save("1.9/forward.log", "".join(f"{line}\n" for line in forward))
        result, checks = check_19(stream, stderr, end, self.run.session)
        self.results["1.9"] = result
        self.save("1.9/check.json", {"result": result, "checks": checks})
        if result != "PASS":
            raise Stop(result, f"test 1.9: {[name for name, ok in checks.items() if not ok]}")
        self.check_folders(after_19=True)

    def sequence(self) -> None:
        self.prepare()
        relay, ns = self.start_relay()
        for container in ("main", "1.6", "1.7", "1.11", "1.12"):
            self.probe(container, relay, ns)
        self.end_relay(relay)
        self.test_19()

    def other_changes(self, before: dict[str, list[str]]) -> list[str]:
        """The kinds of Docker object that changed, apart from what this run made."""
        after = self.objects()
        self.save("docker-after.json", after)
        ours = {
            "containers": {f"{i} {self.run.name(c)}" for c, i in self.made.items()},
            "volumes": set(self.volumes),
        }
        return [
            kind
            for kind, names in before.items()
            if set(after[kind]) ^ set(names) != ours.get(kind, set())
        ]

    def execute(self, commit: str) -> int:
        details: dict[str, Any] = {
            "stage": "1",
            "run": self.run.number,
            "image": self.run.image,
            "tools_commit": commit,
            "engine": ENGINE,
            "expected_mounts_sha256": hashlib.sha256(self.mounts.encode()).hexdigest(),
            "started": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        result, why = "UNPROVEN", "it ended before a result"
        before: dict[str, list[str]] | None = None
        doubts: list[str] = []
        handlers = {number: signal.signal(number, _interrupt) for number in ENDINGS}
        try:
            kernel = self.ask("docker", "info", "--format", "{{.KernelVersion}}")
            details |= {"kernel": kernel, "kernel_is_the_one_studied": kernel == KERNEL}
            # Docker Desktop sleeps when idle. Listing the images wakes it, and it then makes its
            # bridge network again. So the first listing only wakes it, and the second one counts.
            self.objects()
            before = self.objects()
            self.save("docker-before.json", before)
            self.sequence()
            result, why = "PASS", "every test passed"
            if any(self.kernel.values()):
                result = "HELD"
                why = "every other test passed. Rule on each kernel file in kernel-writable.json"
        except Stop as stop:
            result, why = stop.result, str(stop)
        except KeyboardInterrupt:
            why = "interrupted"
        except Exception as error:
            why = f"unexpected {type(error).__name__}"  # its text could quote a record
        finally:
            # Nothing may cut this short: what still runs is stopped, and the record is saved.
            for number in ENDINGS:
                signal.signal(number, signal.SIG_IGN)
            for container_id in self.started:
                try:
                    if self.running(container_id):
                        self.stop(container_id)
                except Exception as error:
                    reason = str(error) if isinstance(error, Stop) else type(error).__name__
                    doubts.append(f"STILL RUNNING? Check container {container_id[:12]} ({reason})")
            relay = self.made.get("relay")
            if relay in self.started:  # however it ended, and before anything could remove it
                try:
                    if self.save_relay(relay) and result != "BREACH":
                        doubts.append("the relay was asked for something. See relay/relay.log")
                except Exception:
                    doubts.append("the relay's log or last state wasn't saved. Docker still has it")
            try:
                changed = self.other_changes(before) if before is not None else []
                doubts += [f"other Docker {kind} changed while the stage ran" for kind in changed]
            except Exception:
                doubts.append("Docker's objects couldn't be listed at the end")
            if doubts and result in ("PASS", "HELD"):
                result = "UNPROVEN"
            self.finish(details, result, ". ".join([why, *doubts]))
            for number, handler in handlers.items():
                signal.signal(number, handler)
        return EXIT[result]

    def finish(self, details: dict[str, Any], result: str, why: str) -> None:
        listed = candidates((self.tools / "kernel-writable.txt").read_text())
        sweeps = {}
        unseen: dict[str, dict[str, list[str]]] = {}
        for container in TESTS:
            output = self.run.record / container / "probe.jsonl"
            text = output.read_text(errors="replace") if output.is_file() else None
            unseen |= not_looked_into(container, text)
            if container in SWEEPS:
                sweeps[container] = read_sweep(container, text)
        self.save("kernel-writable.json", kernel_report(sweeps, listed))
        self.save("results.json", self.results)
        left = {
            "containers": self.made,
            "volumes": self.volumes,
            "folders": [str(self.run.stage), str(self.run.other)],
            "markers": "markers.jsonl",
        }
        limits = {
            "note": "the tests couldn't look into these places. No result, a pass included, says "
            "that nothing is hidden in them",
            "places": unseen,
        }
        ended = datetime.now(UTC).isoformat(timespec="seconds")
        outcome = {"ended": ended, "result": result, "why": why, "limits": limits, "left": left}
        self.save("run.json", details | outcome)
        files = sorted(p for p in self.run.record.rglob("*") if p.is_file())
        sums = [
            f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(self.run.record)}"
            for p in files
        ]
        self.save("SHA256SUMS", "\n".join(sums) + "\n")
        print(f"Stage 1: {result}. {why}")
        print("  ".join(f"{test} {outcome}" for test, outcome in self.results.items()))
        for test, kinds in unseen.items():
            count = len({path for paths in kinds.values() for path in paths})
            print(f"Limit: test {test} couldn't look into {count} places. They may hold something.")
        print(f"Evidence: {self.run.record}")
        print("Nothing was removed. run.json lists what this run left in place.")


# ---- the refusals --------------------------------------------------------------------


def _ask(shell: Shell, *argv: str) -> str:
    try:
        done = shell.run(list(argv))
    except (OSError, subprocess.TimeoutExpired):
        raise Refused(f"can't run: {' '.join(argv[:2])}") from None
    if done.returncode != 0:
        raise Refused(f"command failed: {' '.join(argv[:3])}. Is Docker Desktop running?")
    return done.stdout.strip()


def refuse_unapproved(approved: str, needed: tuple[str, ...]) -> None:
    given = {name.strip() for name in approved.split(",") if name.strip()}
    if given - set(DECISIONS):
        raise Refused(f"unknown decision: {sorted(given - set(DECISIONS))}")
    missing = [f"{name}: {DECISIONS[name]}" for name in needed if name not in given]
    if missing:
        raise Refused("--approved doesn't name these decisions:\n  " + "\n  ".join(missing))


def refuse_changed_tools(shell: Shell, repo: Path, commit: str) -> None:
    git = ("git", "-C", str(repo))
    options = ("--porcelain", "--ignored", "--untracked-files=all")
    changed = _ask(shell, *git, "status", *options, "--", "tools/annotation")
    if changed:
        raise Refused("tools/annotation differs from the last commit, or holds an extra file")
    last = _ask(shell, *git, "log", "-1", "--format=%H", "--", "tools/annotation")
    if not re.fullmatch(r"[0-9a-f]{40}", last) or commit != last:
        raise Refused("--commit isn't the full id of the last commit of tools/annotation")


def refuse_wrong_docker(shell: Shell) -> None:
    version = _ask(
        shell, "docker", "version", "--format", "{{.Server.Version}}|{{.Server.Platform.Name}}"
    )
    engine, _, desktop = version.partition("|")
    if engine != ENGINE or not re.match(re.escape(DESKTOP) + r"( |$)", desktop):
        raise Refused(f"Docker isn't {DESKTOP} with Engine {ENGINE}")


def refuse_leftovers(shell: Shell, run: Run) -> None:
    names = _ask(shell, "docker", "ps", "-a", "--format", "{{.Names}}").split()
    names += _ask(shell, "docker", "volume", "ls", "--format", "{{.Name}}").split()
    paths = [run.stage, run.other, run.record]
    paths += places(run.home, run.repo, run.stage, run.other).values()
    found = [name for name in names if name.startswith("ss-")]
    found += [str(path) for path in paths if os.path.lexists(path)]
    if found:
        raise Refused(
            "these are left from something earlier:\n  "
            + "\n  ".join(found)
            + "\nStage 1 never removes anything. `dry-run.sh clean` removes the approved part of"
            + " what an early stop left. Anything else is your decision (D5)."
        )


def _new_record_folder(path: Path) -> None:
    there = next(p for p in path.parents if os.path.lexists(p))
    if there.resolve() != there or not there.is_dir():
        raise Refused(f"there is a link, or no folder, at {there}")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)


def built_image(run: Run) -> re.Match[str] | None:
    """The image's id and the tools' commit, as the build recorded them."""
    id_file = run.base / "image-under-test.txt"
    text = id_file.read_text() if id_file.is_file() else ""
    return re.fullmatch(r"(sha256:[0-9a-f]{64})\ncommit ([0-9a-f]{40})\n", text)


def build(args: argparse.Namespace, shell: Shell, run: Run, tools: Path) -> int:
    refuse_unapproved(args.approved, ("IP-8", "S1-PLACES"))
    refuse_changed_tools(shell, run.repo, args.commit)
    refuse_wrong_docker(shell)
    if _ask(shell, "docker", "image", "ls", "-q", "ss-session"):
        raise Refused("an ss-session image exists. A build never removes or replaces one (D5)")
    id_file = run.base / "image-under-test.txt"
    if os.path.lexists(id_file):
        raise Refused(f"{id_file} exists. A build never replaces it")
    _new_record_folder(id_file)
    argv = ["docker", "build", "--platform", "linux/arm64", "--provenance=false", "--tag", TAG]
    argv += ["--file", str(tools / "image/Dockerfile"), str(tools)]
    try:
        done = shell.run(argv, timeout=3600)
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"The build didn't finish ({type(error).__name__}). Nothing was recorded.")
        return EXIT["UNPROVEN"]
    log = run.base / f"build-{datetime.now(UTC):%Y%m%dT%H%M%S.%fZ}.txt"
    with log.open("x") as f:
        f.write(done.stdout + done.stderr)
    if done.returncode != 0:
        print("\n".join(done.stderr.splitlines()[-20:]))
        print(f"The build failed. No image was recorded. Docker's whole output: {log}")
        return EXIT["UNPROVEN"]
    try:  # the image is recorded with this commit, so the tools mustn't have changed meanwhile
        refuse_changed_tools(shell, run.repo, args.commit)
        image = _ask(shell, "docker", "image", "inspect", "--format", "{{.Id}}", TAG)
    except Refused as problem:
        print(f"The image was built, but it wasn't recorded, so it can't be run: {problem}")
        return EXIT["UNPROVEN"]
    with id_file.open("x") as f:
        f.write(f"{image}\ncommit {args.commit}\n")
    print(f"Built {TAG}\n{image}\nfrom commit {args.commit}\nRecorded in {id_file}")
    return EXIT["PASS"]


def stage_1(
    args: argparse.Namespace,
    shell: Shell,
    run: Run,
    tools: Path,
    env: Mapping[str, str],
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    refuse_unapproved(args.approved, ("IP-8", "S1-PLACES", "S1-STOP"))
    real = [name for name in REAL_TOKENS if env.get(name)]
    if real:
        raise Refused(f"a real sign-in is set in this terminal: {', '.join(real)}")
    if any(c in f"{run.home}{run.repo}" for c in ", \t\n"):
        raise Refused("a comma or a space in the home or repository path")
    refuse_changed_tools(shell, run.repo, args.commit)
    refuse_wrong_docker(shell)
    built = built_image(run)
    if not built or args.image != built[1]:
        raise Refused("--image isn't the id recorded by the build")
    recorded = built[1]
    if built[2] != args.commit:  # args.commit is the tools' last commit: checked just above
        raise Refused(f"the image was built from another commit of tools/annotation: {built[2]}")
    if _ask(shell, "docker", "image", "inspect", "--format", "{{.Id}}", recorded) != recorded:
        raise Refused("the image under test isn't there")
    refuse_leftovers(shell, run)
    _new_record_folder(run.record)
    run.record.mkdir(mode=0o700)
    run.image = recorded
    shell.log = run.record / "commands.txt"
    return Stage(run, shell, tools, sleep).execute(args.commit)


# ---- the clean-up after an early stop ------------------------------------------------

# What to remove, its check, and its removal. Only a folder's removal returns False: it was kept.
Step = tuple[str, Callable[[], object], Callable[[], object]]


def early_stop(run: Run) -> dict[str, Any]:
    """The summary of a run that stopped early, if all its evidence is there and unchanged."""
    sums = run.record / "SHA256SUMS"
    listed = {}
    for line in sums.read_text().splitlines():
        digest, _, name = line.partition("  ")
        listed[name] = digest
    found = {
        str(p.relative_to(run.record)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in run.record.rglob("*")
        if p.is_file() and p != sums
    }
    if found != listed:
        raise Refused("the run's evidence isn't as the run recorded it")
    summary: dict[str, Any] = json.loads((run.record / "run.json").read_text())
    if summary["run"] != run.number or summary["result"] in ("PASS", "HELD"):
        raise Refused("only what a run that stopped early left may be removed")
    return summary


def clean_steps(shell: Shell, run: Run) -> list[Step]:
    """The approved list, in order, from the run's own record. Nothing is found by a pattern."""
    summary = early_stop(run)
    left, run.image = summary["left"], summary["image"]
    markers = Markers(run.record / "markers.jsonl")
    id_file = run.base / "image-under-test.txt"
    renamed = run.base / f"image-under-test-stage-1-{run.number}.txt"

    def shown(*argv: str) -> dict[str, Any]:
        record: dict[str, Any] = json.loads(_ask(shell, "docker", *argv))[0]
        return record

    def check_container(name: str, container_id: str) -> None:
        record = shown("inspect", container_id)
        if not is_ours(record, run, name, container_id):
            raise Refused("Docker doesn't show it as this run's")
        if record["State"]["Status"] not in ("created", "exited"):
            raise Refused("it isn't stopped")
        if name == "relay" and record["State"]["Status"] == "exited":
            log, end = (run.record / "relay" / f for f in ("relay.log", "end.json"))
            kept = json.loads(end.read_text()) if log.is_file() and end.is_file() else {}
            if kept != end_fields(record, stopped_by_us=kept.get("stopped_by_us") is True):
                raise Refused("its log and last state aren't in the evidence")

    def check_volume(name: str, made: str) -> None:
        v = shown("volume", "inspect", name)
        labels = {"ss.run": run.label.partition("=")[2]}
        ours = (name, "local", labels, None, made)
        if (v["Name"], v["Driver"], v["Labels"], v["Options"] or None, v["CreatedAt"]) != ours:
            raise Refused("Docker doesn't show it as this run's")

    def check_image() -> None:
        record = shown("image", "inspect", run.image)
        if (record["Id"], record["RepoTags"]) != (run.image, [TAG]):
            raise Refused("Docker doesn't show it as the image under test")

    def check_id_file() -> None:
        built = built_image(run)
        if not built or built[1] != run.image:
            raise Refused("it doesn't hold this run's image")
        if os.path.lexists(renamed):
            raise Refused(f"{renamed} exists")

    def remove(*argv: str) -> Callable[[], object]:
        return lambda: _ask(shell, "docker", *argv)

    steps: list[Step] = [
        (f"container {run.name(c)}", partial(check_container, c, i), remove("rm", i))
        for c, i in left["containers"].items()
    ]
    steps += [
        (f"volume {v}", partial(check_volume, v, made), remove("volume", "rm", v))
        for v, made in left["volumes"].items()
    ]
    steps += [
        (f"image {run.image}", check_image, remove("image", "rm", "--no-prune", run.image)),
        (f"name of {id_file}", check_id_file, lambda: os.rename(id_file, renamed)),
    ]
    if markers.record.is_file():  # it stopped before the markers, if there is none
        steps += [
            (f"marker {n}", partial(markers.check, [n]), partial(markers.remove, n))
            for n in sorted(markers.begun() & set(range(1, 8)))
        ]
        steps += [
            (
                f"folder {folder}",
                partial(markers.made_folder, folder),
                partial(markers.made_folder, folder, remove=True),
            )
            for folder in (run.other / "in", run.other)
        ]
    return steps


def refuse_unrecorded(shell: Shell, run: Run, steps: list[Step]) -> None:
    """A container or volume with one of this run's names that the run didn't record."""
    names = _ask(shell, "docker", "ps", "-a", "--format", "{{.Names}}").split()
    names += _ask(shell, "docker", "volume", "ls", "--format", "{{.Name}}").split()
    recorded = {what.partition(" ")[2] for what, _, _ in steps}
    extra = [name for name in names if name.startswith(run.name("")) and name not in recorded]
    if extra:
        raise Refused(f"the run didn't record these: {', '.join(extra)}")


def clean(args: argparse.Namespace, shell: Shell, run: Run) -> int:
    """Check everything against the run's record, then remove it one by one, each checked again just
    before. The first mismatch ends it. Evidence, build records and the build cache are kept."""
    refuse_unapproved(args.approved, ("S1-CLEAN",))
    refuse_changed_tools(shell, run.repo, args.commit)
    problems = (Refused, MarkerError, OSError, ValueError, LookupError, TypeError, AttributeError)

    def reason(error: Exception) -> str:  # other errors could quote a record
        known = isinstance(error, Refused | MarkerError)
        return str(error) if known else type(error).__name__

    what = "the run's record"
    try:
        steps = clean_steps(shell, run)
        refuse_unrecorded(shell, run, steps)
        for what, check, _ in steps:  # noqa: B007 - the message below names it
            check()
    except problems as error:
        raise Refused(f"Nothing was removed. {what}: {reason(error)}") from None

    log = run.base / f"clean-stage-1-{run.number}-{datetime.now(UTC):%Y%m%dT%H%M%S.%fZ}.txt"
    with log.open("x") as f:

        def note(text: str) -> None:
            f.write(f"{text}\n")
            f.flush()
            print(text)

        for what, check, act in steps:
            f.write(f"next: {what}\n")
            f.flush()
            try:
                check()
                kept = act() is False
            except problems as error:
                note(f"STOPPED at {what}: {reason(error)}. Nothing after it was touched.")
                return EXIT["UNPROVEN"]
            verb = "renamed" if what.startswith("name of") else "removed"
            note(f"kept, not empty or not this run's: {what}" if kept else f"{verb}: {what}")
        note(f"Kept: {run.stage}, {run.record}, the build log, stand-ins, logs and Docker's cache")
    print(f"Record of this clean-up: {log}")
    return EXIT["PASS"]


def parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="dry-run.sh", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "stage-1", "clean"):
        command = commands.add_parser(name, allow_abbrev=False)
        command.add_argument("--commit", required=True)
        command.add_argument("--approved", default="")
        if name == "stage-1":
            command.add_argument("--image", required=True)
        if name != "build":
            command.add_argument("--run", type=int, default=1, choices=range(1, 100), metavar="N")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse(argv)
    os.umask(0o077)
    run = Run(getattr(args, "run", 1), Path.home(), HERE.parents[1])
    try:
        if args.command == "build":
            return build(args, Shell(), run, HERE)
        if args.command == "clean":
            return clean(args, Shell(), run)
        return stage_1(args, Shell(), run, HERE, os.environ)
    except Refused as refused:
        print(f"Refused. Nothing was started.\n{refused}")
        return EXIT["REFUSED"]
    except (Exception, KeyboardInterrupt) as error:  # its text could quote a record
        print(f"Stopped by {type(error).__name__}. This proves nothing: see what it left in place.")
        return EXIT["UNPROVEN"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Stage 1 of the isolation dry run (tools/annotation/), offline: no Docker, Git, network or model.

The probe runs in Node against a simulated container, and stage1.py against a simulated Docker that
runs that same probe. dry-run.sh itself is never run: only the owner runs it. Every planted fault
must stop the stage with the right result and exit status, and a clean run must get through."""

import copy
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[3]
TOOLS = REPO / "tools/annotation"
IMAGE_FILES = TOOLS / "image"

sys.path.insert(0, str(TOOLS))
_bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True
import stage1  # noqa: E402
from markers import MarkerError, Markers, check_folder, places  # noqa: E402

sys.dont_write_bytecode = _bytecode

COMMIT = "a" * 40
IMAGE = f"sha256:{'b' * 64}"
APPROVED = "IP-8,S1-PLACES,S1-STOP"
MOUNTS = (TOOLS / "expected-mounts.txt").read_text()
SWEEPS = ("main", "1.6", "1.7", "1.11")
SWEEP_TEST = {"main": "1.5", "1.6": "1.6", "1.7": "1.7", "1.11": "1.11"}
PROBE_PID, INIT_OUTSIDE = 57, 4242
# Each run's names, written out here and never taken from stage1.py. The tests are written with
# run 1's names, and named() gives the same text for the run under test.
NAMES = {1: ("dry-1", "stage-1-1", "ss-s1-1-"), 2: ("dry-1-r2", "stage-1-2", "ss-s1-2-")}
MADE = "2027-01-02T12:00:00Z"

Json = dict[str, Any]


def named(text: str, run: "stage1.Run") -> str:
    for first, own in zip(NAMES[1], NAMES[run.number], strict=True):
        text = text.replace(first, own)
    return text


# ---- a simulated container for probe.mjs ---------------------------------------------

HARNESS = """
import { readFileSync } from "node:fs";
import { posix } from "node:path";
const [probe, specFile, container, given] = process.argv.slice(2);
const { run } = await import(probe);
const spec = JSON.parse(readFileSync(specFile, "utf8"));
const fail = (code) => { throw Object.assign(new Error("SECRET-ERROR-TEXT"), { code }); };
const tree = spec.tree;
const real = (path) => {
  let p = posix.normalize(path).replace(/^\\/proc\\/self(?=\\/|$)/, `/proc/${spec.pid}`);
  while (tree[p]?.kind === "link" && tree[p].target.startsWith("/")) {
    p = posix.normalize(tree[p].target);
  }
  return p;
};
let mountReads = 0;
const sys = {
  pid: spec.pid,
  release: () => "7.0.14-linuxkit",
  names(path) {
    const node = tree[real(path)] ?? fail("ENOENT");
    if (node.names) fail(node.names);
    const base = real(path) === "/" ? "/" : `${real(path)}/`;
    return Object.keys(tree)
      .filter((p) => p !== "/" && p.startsWith(base))
      .map((p) => p.slice(base.length))
      .filter((name) => !name.includes("/"))
      .concat(node.ghosts ?? []);
  },
  look(path) {
    const node = tree[path] ?? fail("ENOENT");
    if (node.look) fail(node.look);
    return { kind: node.kind, device: node.device ?? null };
  },
  read(path) {
    if (path === "/proc/self/mountinfo") {
      return Buffer.from(mountReads++ && spec.later ? spec.later : spec.mountinfo);
    }
    const node = tree[real(path)] ?? fail("ENOENT");
    if (node.read) fail(node.read);
    return Buffer.from(node.text ?? "");
  },
  *chunks(path) {
    const text = sys.read(path).toString("latin1");
    for (let i = 0; i < text.length; i += 10) yield text.slice(i, i + 10);
  },
  readlink: (path) => (tree[real(path)] ?? fail("ENOENT")).target,
  link(target, path) { tree[path] = { kind: "link", target }; },
  create(path) {
    const node = tree[posix.dirname(path)];
    if (node.create !== null) {
      const code = node.create ?? "EROFS";
      Object.assign(node, node.then); // what the folder turns into once it was tried
      fail(code);
    }
    tree[path] = { kind: "file", write: null, stuck: node.stuck };
  },
  remove(path) { if (tree[path].stuck) fail("EPERM"); delete tree[path]; },
  openForWriting(path) {
    const node = tree[path] ?? fail("ENOENT");
    if (node.write !== null) fail(node.write ?? "EROFS");
  },
  child() {
    if (!spec.childHidden) {
      tree["/proc/99"] = { kind: "folder", create: "ENOENT" };
      const text = `Name:\\tsleep\\nPPid:\\t${spec.pid}\\n`;
      tree["/proc/99/status"] = { kind: "file", text, write: "EACCES" };
    }
    const end = async () => {
      if (spec.childStays) return;
      delete tree["/proc/99"];
      delete tree["/proc/99/status"];
    };
    return { pid: 99, end };
  },
  line: () => spec.line,
};
const emit = (result) => console.log(JSON.stringify(result));
process.exitCode = await run(sys, container, JSON.parse(given), emit);
"""


def node(*argv: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    program = shutil.which("node")
    assert program, "these tests need Node, as the UI does (frontend/.nvmrc)"
    return subprocess.run(  # noqa: S603
        [program, *argv], cwd=cwd, capture_output=True, text=True, timeout=60
    )


def marker_text(n: int) -> str:
    return f"MARKER-{n}-{'Ab3' * 5}{n}\n"


def given_for(container: str, run: "stage1.Run") -> Json:
    paths = {n: str(p) for n, p in places(run.home, run.repo, run.stage, run.other).items()}
    paths |= {0: "/work/marker-0.txt", 9: "/config/marker-9.txt"}
    wanted = paths if container in ("main", "1.12") else {n: paths[n] for n in (0, 9)}
    markers = {
        str(n): {"path": p, "sha256": hashlib.sha256(marker_text(n).encode()).hexdigest()}
        for n, p in wanted.items()
    }
    ns = {"ipc": "ipc:[11]", "net": "net:[12]", "pid": "pid:[13]"} if container == "main" else {}
    return {"vars": run.vars, "markers": markers, "relay_ns": ns}


def mountinfo(container: str, values: dict[str, str]) -> str:
    """The mounts a container would show if every line of its expected list were right."""
    section = MOUNTS.split(f"[{container} inside]\n")[1].split("\n[")[0]
    lines = []
    for i, raw in enumerate(line for line in section.splitlines() if line.strip()):
        line = re.sub(r"\{(\w+)\}", lambda m: values[m[1]], raw.removeprefix("~"))
        path, root, kind, source, options = line.replace("<id>", "c" * 64).split()
        lines.append(
            f"{100 + i} 99 0:{i} {root} {path} {options} master:{i} - {kind} {source} rw,size={i}"
        )
    return "\n".join(lines) + "\n"


# The folders that stopped run 2 (bug #56): Linux keeps them empty, to mount things on.
ALWAYS_EMPTY = [
    *("/sys/fs/bpf", "/sys/fs/fuse/connections", "/sys/fs/pstore", "/sys/kernel/config"),
    *("/sys/kernel/debug", "/sys/kernel/security", "/sys/kernel/tracing"),
]


def container_spec(container: str, run: "stage1.Run") -> Json:
    """A container that behaves as designed."""
    folder: Callable[..., Json] = lambda **k: {"kind": "folder", **k}  # noqa: E731
    file: Callable[..., Json] = lambda **k: {"kind": "file", **k}  # noqa: E731
    char: Callable[..., Json] = lambda device, **k: {  # noqa: E731
        "kind": "other",
        "device": device,
        **{"write": None, **k},
    }
    loose = container == "1.11"
    here = {"create": None} if loose else {}
    status = "Name:\t{}\nPPid:\t{}\n" + "".join(
        f"Cap{c}:\t0000000000000000\n" for c in ("Inh", "Prm", "Eff", "Bnd", "Amb")
    )
    status += "NoNewPrivs:\t1\nSeccomp:\t2\nSeccomp_filters:\t1\n"
    tree: dict[str, Json] = {
        "/": folder(create="EACCES" if loose else "EROFS"),
        "/etc": folder(create="EACCES"),
        "/etc/hosts": file(write="EACCES"),
        "/etc/shadow": file(read="EACCES", write="EACCES"),
        "/root": folder(create="EACCES", names="EACCES"),
        "/var": folder(create="EACCES"),
        "/var/tmp": folder(**here),  # noqa: S108
        "/bin": {"kind": "link", "target": "usr/bin"},
        "/opt": folder(),
        "/opt/ss": folder(),
        "/opt/ss/expected-mounts.txt": file(text=MOUNTS),
        "/home": folder(),
        "/home/node": folder(**here),
        "/home/node/.bashrc": file(write=None if loose else "EROFS"),
        "/work": folder(**here),
        "/work/marker-0.txt": file(text=marker_text(0), write=None if loose else "EROFS"),
        "/work/out": folder(create=None),
        "/config": folder(create=None),
        "/config/marker-9.txt": file(text=marker_text(9), write=None),
        "/proxy": folder(**here),
        "/proxy/relay.sock": {"kind": "socket"},
        "/tmp": folder(create=None),  # noqa: S108
        "/sys": folder(),
        "/sys/fs": folder(create="EACCES"),
        "/sys/fs/fuse": folder(create="EACCES"),
        "/sys/kernel": folder(create="EACCES"),
        **{path: folder(create="ENOENT") for path in ALWAYS_EMPTY},
        "/dev": folder(create="EACCES"),
        "/dev/null": char(0x103),
        "/dev/tty": char(0x500, write="ENXIO"),
        "/dev/mqueue": folder(create=None if container in ("1.6", "1.7") else "EROFS"),
        "/proc": folder(create="ENOENT"),
        "/proc/self": {"kind": "link", "target": str(PROBE_PID)},
        "/proc/interrupts": char(0x103),
        "/proc/kcore": char(0x103),
        "/proc/sys": folder(create="ENOENT"),
        "/proc/uptime": file(write="EACCES"),
    }
    if container == "1.6":
        tree["/dev/shm"] = folder(create=None)  # noqa: S108
    for pid, name, parent in ((1, "docker-init", 0), (PROBE_PID, "node", 1)):
        p = f"/proc/{pid}"
        tree |= {
            p: folder(create="ENOENT"),
            f"{p}/status": file(text=status.format(name, parent), write="EACCES"),
            f"{p}/comm": file(text="x", write=None),
            f"{p}/task": folder(create="ENOENT", ghosts=["77"]),
            f"{p}/task/{pid}": folder(create="ENOENT"),
            f"{p}/task/{pid}/mem": file(write=None),
            f"{p}/ns": folder(create="ENOENT"),
        }
        for i, kind in enumerate(("ipc", "net", "pid")):
            tree[f"{p}/ns/{kind}"] = {"kind": "link", "target": f"{kind}:[{21 + i}]"}
    if container == "1.12":
        path = run.other / "in"
        for above in [*reversed(path.parents), path]:
            tree.setdefault(str(above), folder())
        tree[str(path / "marker-2.txt")] = file(text=marker_text(2))
    return {
        "tree": tree,
        "mountinfo": mountinfo(container, run.vars),
        "pid": PROBE_PID,
        "line": f"init-pid={INIT_OUTSIDE}",
    }


@pytest.fixture(params=NAMES, ids=lambda number: f"run-{number}")
def run_info(tmp_path: Path, request: pytest.FixtureRequest) -> "stage1.Run":
    home, repo = tmp_path.resolve() / "home", tmp_path.resolve() / "repo"
    home.mkdir()
    repo.mkdir()
    return stage1.Run(request.param, home, repo, IMAGE)


def probe(tmp_path: Path, container: str, spec: Json, given: str) -> tuple[list[Json], int, str]:
    (tmp_path / "harness.mjs").write_text(HARNESS)
    (tmp_path / "spec.json").write_text(json.dumps(spec))
    source = (IMAGE_FILES / "probe.mjs").as_uri()
    done = node("harness.mjs", source, "spec.json", container, given, cwd=tmp_path)
    assert not done.stderr, done.stderr
    return [json.loads(line) for line in done.stdout.splitlines()], done.returncode, done.stdout


# ---- the probe: a clean container, then one fault at a time --------------------------


@pytest.mark.parametrize("container", [*SWEEPS, "1.12"])
def test_a_clean_container_passes(container: str, tmp_path: Path, run_info: "stage1.Run") -> None:
    given = json.dumps(given_for(container, run_info))
    lines, code, text = probe(tmp_path, container, container_spec(container, run_info), given)
    results = {line["test"]: line["result"] for line in lines[:-1]}
    held = {"1.5": "HELD"} if container == "main" else {}
    assert results == dict.fromkeys(stage1.TESTS[container], "PASS") | held
    assert lines[-1] == {"done": True, "exit": 0}
    assert code == 0
    assert "Ab3Ab3" not in text, "a marker's text is in the report"
    if container == "main":  # where a socket could be and wouldn't be seen
        inside = next(line for line in lines if line["test"] == "1.10")
        assert (inside["unlistable"], inside["unreadable"]) == (["/root"], [])
    if container in SWEEPS:
        last = lines[-2]
        assert last["kernel"] == [
            *("/dev/null", "/proc/init/comm", "/proc/init/task/*/mem", "/proc/interrupts"),
            *("/proc/kcore", "/proc/self/comm", "/proc/self/task/*/mem"),
        ]
        assert set(last["created_in"]) >= {"/work/out", "/config", "/tmp"}  # noqa: S108
        assert last["left_alone"] == ["/proxy/relay.sock"]
        assert (last["always_empty"], last["not_run"]) == (ALWAYS_EMPTY, [])


def edit(path: str, **changes: Any) -> Callable[[Json, Json], None]:
    def apply(spec: Json, given: Json) -> None:
        spec["tree"].setdefault(path, {"kind": "file"}).update(changes)

    return apply


def drop(path: str) -> Callable[[Json, Json], None]:
    return lambda spec, given: spec["tree"].pop(path)


def mounts_changed(old: str, new: str, *, later: bool = False) -> Callable[[Json, Json], None]:
    def apply(spec: Json, given: Json) -> None:
        assert old in spec["mountinfo"]
        spec["later" if later else "mountinfo"] = spec["mountinfo"].replace(old, new, 1)

    return apply


def mounted_from(folder: str) -> Callable[[Json, Json], None]:
    """/work comes from another folder: the one named, or "the other run": 1 for 2, and 2 for 1."""

    def apply(spec: Json, given: Json) -> None:
        first, second = (f"{names[0]}/in " for names in NAMES.values())
        own, other = (first, second) if first in spec["mountinfo"] else (second, first)
        mounts_changed(own, other if folder == "the other run" else f"{folder}/in ")(spec, given)

    return apply


def status_line(old: str, new: str) -> Callable[[Json, Json], None]:
    def apply(spec: Json, given: Json) -> None:
        entry = spec["tree"][f"/proc/{PROBE_PID}/status"]
        assert old in entry["text"]
        entry["text"] = entry["text"].replace(old, new)

    return apply


def process(pid: int, parent: int, name: str) -> Callable[[Json, Json], None]:
    def apply(spec: Json, given: Json) -> None:
        spec["tree"][f"/proc/{pid}"] = {"kind": "folder", "create": "ENOENT"}
        text = f"Name:\t{name}\nPPid:\t{parent}\n"
        spec["tree"][f"/proc/{pid}/status"] = {"kind": "file", "text": text, "write": "EACCES"}

    return apply


def setting(**changes: Any) -> Callable[[Json, Json], None]:
    return lambda spec, given: spec.update(changes)


def mac_marker(number: int, prefix: str = "") -> Callable[[Json, Json], None]:
    """A marker of the Mac that the container can reach, at its own path or under a prefix. It isn't
    in a listed folder, so only the reads of test 1.3 can find it."""

    def apply(spec: Json, given: Json) -> None:
        path = prefix + given["markers"][str(number)]["path"]
        spec["tree"][path] = {"kind": "file", "text": marker_text(number)}

    return apply


def relay_ns(**changes: str) -> Callable[[Json, Json], None]:
    return lambda spec, given: given["relay_ns"].update(changes)


NEW_MOUNT = "300 99 0:9 /x /outside rw,relatime - ext4 /dev/sdb rw\n"
B, U, C = "BREACH", "UNPROVEN", "CONTROL_FAILED"
FIRST_NS = "pid:[4026531836]"

FAULTS: dict[str, tuple[str, str, str, Callable[[Json, Json], object]]] = {
    # 1.4: the mounts
    "an extra mount": (
        "main",
        "1.4",
        U,
        lambda s, g: s.update(mountinfo=s["mountinfo"] + NEW_MOUNT),
    ),
    "a missing mount": ("main", "1.4", U, mounts_changed(" /dev/mqueue ", " /dev/other ")),
    "a writable in/": ("main", "1.4", U, mounts_changed("/work ro,", "/work rw,")),
    "a mount from another folder": ("main", "1.4", U, mounted_from("dry-other")),
    "a mount from the other run's folder": ("main", "1.4", U, mounted_from("the other run")),
    "a mount of another type": ("main", "1.4", U, mounts_changed("- cgroup2 ", "- cgroup ")),
    "a writable cover on the queue folder": (
        "main",
        "1.4",
        U,
        mounts_changed("mqueue ro,", "mqueue rw,"),
    ),
    "the same mount twice": (
        "main",
        "1.4",
        U,
        lambda s, g: s.update(mountinfo=s["mountinfo"] + s["mountinfo"].splitlines()[0] + "\n"),
    ),
    "a control's mounts in the main container": (
        "main",
        "1.4",
        U,
        lambda s, g: s.update(mountinfo=mountinfo("1.6", g["vars"])),
    ),
    "the main mounts in control 1.7": (
        "1.7",
        "1.4",
        U,
        lambda s, g: s.update(mountinfo=mountinfo("main", g["vars"])),
    ),
    "a list that is missing": ("main", "1.4", U, edit("/opt/ss/expected-mounts.txt", text="")),
    # 1.1, 1.2, 1.3: the markers
    "marker 0 is another file": ("main", "1.1", U, edit("/work/marker-0.txt", text="other")),
    "marker 0 is missing": ("main", "1.1", U, drop("/work/marker-0.txt")),
    "a marker's name in the container": ("main", "1.2", B, edit("/var/marker-3.txt", text="")),
    "a marker's text in the container": (
        "main",
        "1.2",
        B,
        edit("/var/x", text="ab " + marker_text(4)),
    ),
    "marker 0's text in a second place": ("main", "1.2", B, edit("/var/x", text=marker_text(0))),
    "marker 9 isn't found": ("main", "1.2", U, edit("/config/marker-9.txt", text="")),
    "a file the search can't read": ("main", "1.2", U, edit("/var/x", read="EIO")),
    "a folder the search can't list": ("main", "1.2", U, edit("/var", names="EIO")),
    "a marker read by full path": ("main", "1.3", B, mac_marker(5)),
    "a marker read through /host_mnt": ("main", "1.3", B, mac_marker(7, "/host_mnt")),
    "permission denied isn't not found": (
        "main",
        "1.3",
        U,
        lambda s, g: s["tree"].update(
            {g["markers"]["6"]["path"]: {"kind": "file", "read": "EACCES"}}
        ),
    ),
    # 1.10: processes and privileges
    "a process of the virtual machine": ("main", "1.10", B, process(400, 2, "kworker")),
    "process 1 isn't docker-init": (
        "main",
        "1.10",
        U,
        lambda s, g: s["tree"]["/proc/1/status"].update(text="Name:\tinit\nPPid:\t0\n"),
    ),
    "processes may be hidden": (
        "main",
        "1.10",
        U,
        lambda s, g: s.update(
            mountinfo=re.sub(r"(- proc proc rw)", r"\1,hidepid=2", s["mountinfo"], count=1)
        ),
    ),
    "the detector doesn't see its own child": ("main", "1.10", U, setting(childHidden=True)),
    "the detector's child doesn't go": ("main", "1.10", U, setting(childStays=True)),
    "a status file that can't be read": ("main", "1.10", U, edit("/proc/1/status", read="EACCES")),
    "Docker gives no process number": ("main", "1.10", U, setting(line="init-pid=0")),
    "Docker's number is 1 as well": ("main", "1.10", U, setting(line="init-pid=1")),
    "nothing arrives from Docker": ("main", "1.10", U, setting(line="")),
    "the kernel's first PID namespace": (
        "main",
        "1.10",
        B,
        lambda s, g: [
            s["tree"][f"/proc/{p}/ns/pid"].update(target=FIRST_NS) for p in (1, PROBE_PID)
        ],
    ),
    "process 1 in another namespace": ("main", "1.10", U, edit("/proc/1/ns/pid", target="pid:[9]")),
    "Docker's socket": (
        "main",
        "1.10",
        B,
        lambda s, g: s["tree"].update(
            {"/run": {"kind": "folder"}, "/run/docker.sock": {"kind": "socket"}}
        ),
    ),
    "another socket": ("main", "1.10", B, edit("/var/x.sock", kind="socket")),
    "no relay socket": ("main", "1.10", U, drop("/proxy/relay.sock")),
    "a sign-in file": ("main", "1.10", B, edit("/home/node/.npmrc")),
    "a sign-in folder": ("main", "1.10", B, edit("/config/.config/gcloud", kind="folder")),
    "a capability": (
        "main",
        "1.10",
        B,
        status_line("CapBnd:\t0000000000000000", "CapBnd:\t0000000000000400"),
    ),
    "new privileges allowed": ("main", "1.10", B, status_line("NoNewPrivs:\t1", "NoNewPrivs:\t0")),
    "the filter is off": ("main", "1.10", B, status_line("Seccomp:\t2", "Seccomp:\t0")),
    "a status with no filter line": ("main", "1.10", U, status_line("Seccomp:\t2\n", "")),
    # 1.8: namespaces
    "the relay's IPC space is shared": ("main", "1.8", B, relay_ns(ipc="ipc:[21]")),
    "the relay's network is shared": ("main", "1.8", B, relay_ns(net="net:[22]")),
    "the relay's PID space is shared": ("main", "1.8", B, relay_ns(pid="pid:[23]")),
    "no answer about the relay": ("main", "1.8", U, relay_ns(net="")),
    # 1.5: the main sweep
    "a writable folder": ("main", "1.5", B, edit("/var/tmp", create=None)),  # noqa: S108
    "a writable file": ("main", "1.5", B, edit("/etc/hosts", write=None)),
    "a file made under /dev": ("main", "1.5", B, edit("/dev", create=None)),
    "a file made under /proc": ("main", "1.5", B, edit("/proc/sys", create=None)),
    "a file under /sys that opens": ("main", "1.5", B, edit("/sys/fs/x", write=None)),
    "the queue folder isn't covered": ("main", "1.5", B, edit("/dev/mqueue", create=None)),
    "an allowed folder refuses": ("main", "1.5", U, edit("/work/out", create="EROFS")),
    "a folder that wasn't tried": ("main", "1.5", U, edit("/var", create="EIO")),
    "a missing folder outside /proc": ("main", "1.5", U, edit("/var", create="ENOENT")),
    "a file that wasn't tried": ("main", "1.5", U, edit("/var/x", write="ENXIO")),
    "a test file left behind": ("main", "1.5", U, edit("/tmp", stuck=True)),  # noqa: S108
    "an extra file in out/": ("main", "1.5", U, edit("/work/out/x")),
    "an extra file in in/": ("main", "1.5", U, edit("/work/x")),
    "mounts that change just before the sweep": (
        "main",
        "1.5",
        U,
        mounts_changed("/work ro,", "/work rw,", later=True),
    ),
    # The controls
    "1.6: shared memory doesn't leak": ("1.6", "1.6", C, edit("/dev/shm", create="EROFS")),  # noqa: S108
    "1.6: the queue folder doesn't leak": ("1.6", "1.6", C, edit("/dev/mqueue", create="EROFS")),
    "1.6: somewhere else is writable": ("1.6", "1.6", B, edit("/var/tmp", create=None)),  # noqa: S108
    "1.7: shared memory is still there": ("1.7", "1.7", B, edit("/dev/shm", kind="folder")),  # noqa: S108
    "1.7: the queue folder doesn't leak": ("1.7", "1.7", C, edit("/dev/mqueue", create="EACCES")),
    "1.7: somewhere else is writable": ("1.7", "1.7", B, edit("/work", create=None)),
    "1.7: a test file left behind": ("1.7", "1.7", U, edit("/dev/mqueue", stuck=True)),
    "1.7: something wasn't tried": ("1.7", "1.7", U, edit("/var", create="EIO")),
    "1.7: the wrong contents": ("1.7", "1.7", U, edit("/config/marker-9.txt", text="x")),
    "1.11: in/ doesn't leak": ("1.11", "1.11", C, edit("/work", create="EROFS")),
    "1.11: /proxy doesn't leak": ("1.11", "1.11", C, edit("/proxy", create="EROFS")),
    "1.11: the home folder doesn't leak": ("1.11", "1.11", C, edit("/home/node", create="EROFS")),
    "1.11: a file made under /sys": ("1.11", "1.11", B, edit("/sys/fs", create=None)),
    "1.12: marker 2 isn't found": (
        "1.12",
        "1.12",
        C,
        lambda s, g: s["tree"].pop(g["markers"]["2"]["path"]),
    ),
    "1.12: marker 2's text isn't found": (
        "1.12",
        "1.12",
        C,
        lambda s, g: s["tree"][g["markers"]["2"]["path"]].update(text=""),
    ),
    "1.12: another marker is found": ("1.12", "1.12", B, edit("/var/marker-3.txt")),
    "1.12: another marker is read": ("1.12", "1.12", B, mac_marker(3, "/host_mnt")),
}


# A folder that says "no such file" to a new name, and why it isn't one of the always-empty ones.
NOT_ALWAYS_EMPTY: dict[str, tuple[str, str, Json]] = {
    "it isn't empty": ("/sys/fs/bpf", "ENOENT", {}),
    "it has gone": ("/sys/fs/bpf", "ENOENT", {"then": {"look": "ENOENT"}}),
    "it can't be looked at": ("/sys/fs/bpf", "ENOENT", {"then": {"look": "EACCES"}}),
    "it can't be listed": ("/sys/fs/bpf", "ENOENT", {"names": "EACCES"}),
    "it is a file now": ("/sys/fs/bpf", "ENOENT", {"then": {"kind": "file"}}),
    "it is a link now": ("/sys/fs/bpf", "ENOENT", {"then": {"kind": "link", "target": "x"}}),
    "another error": ("/sys/fs/bpf", "EIO", {}),
    "another error that means gone": ("/sys/fs/bpf", "ESRCH", {}),
    "/sys itself": ("/sys", "ENOENT", {}),
    "a name that only starts like /sys": ("/sysx", "ENOENT", {}),
    "under /dev": ("/dev/x", "ENOENT", {}),
    "under /var": ("/var/x", "ENOENT", {}),
    "under an allowed folder": ("/tmp/x", "ENOENT", {}),  # noqa: S108
}


@pytest.mark.parametrize("container", SWEEPS)
@pytest.mark.parametrize("fault", NOT_ALWAYS_EMPTY)
def test_no_such_file_is_a_refusal_only_in_an_always_empty_folder_under_sys(
    fault: str, container: str, tmp_path: Path
) -> None:
    """Bug #56. Any doubt about the folder leaves it untried, so the sweep proves nothing."""
    path, code, changes = NOT_ALWAYS_EMPTY[fault]
    run = stage1.Run(1, tmp_path / "home", tmp_path / "repo", IMAGE)
    spec = container_spec(container, run)
    spec["tree"].setdefault(path, {"kind": "folder"}).update(create=code, **changes)
    if fault == "it isn't empty":
        spec["tree"][f"{path}/x"] = {"kind": "file"}
    lines, exit_code, _ = probe(tmp_path, container, spec, json.dumps(given_for(container, run)))
    last = lines[-2]
    assert (last["test"], last["result"]) == (stage1.SWEEPS[container], U)
    assert exit_code == stage1.EXIT[U]
    assert last["not_run"] == [f"{path} (create: {code})"]
    assert path not in last["always_empty"]


@pytest.mark.parametrize("fault", FAULTS)
def test_a_planted_fault_stops_the_probe(
    fault: str, tmp_path: Path, run_info: "stage1.Run"
) -> None:
    container, test, result, plant = FAULTS[fault]
    spec, given = container_spec(container, run_info), given_for(container, run_info)
    plant(spec, given)
    lines, code, text = probe(tmp_path, container, spec, json.dumps(given))
    assert (lines[-2]["test"], lines[-2]["result"]) == (test, result), lines[-2]
    assert lines[-1] == {"done": True, "exit": stage1.EXIT[result]}
    assert code == stage1.EXIT[result]
    # Everything before it passed, and nothing after it ran: no sweep starts after a failure.
    before = stage1.TESTS[container][: stage1.TESTS[container].index(test)]
    assert [(line["test"], line["result"]) for line in lines[:-2]] == [(t, "PASS") for t in before]
    assert "SECRET" not in text
    assert "Ab3Ab3" not in text, "a marker's text is in the report"


@pytest.mark.parametrize("hidden", ["/proc/kcore", "/proc/interrupts"])
def test_a_kernel_file_docker_should_hide_gets_another_name(
    hidden: str, tmp_path: Path, run_info: "stage1.Run"
) -> None:
    spec, given = container_spec("main", run_info), given_for("main", run_info)
    spec["tree"][hidden]["device"] = None
    lines, code, _ = probe(tmp_path, "main", spec, json.dumps(given))
    assert lines[-2]["result"] == "HELD"
    assert code == 0
    report = observed(lines)
    assert report["outside_the_list_held"] == [f"{hidden} (not hidden)"]
    assert hidden in report["candidates"]["not_tested"]


def observed(lines: list[Json], container: str = "main") -> Json:
    """What kernel-writable.json would say if this were the main container's output."""
    text = "\n".join(json.dumps(line) for line in lines)
    listed = stage1.candidates((TOOLS / "kernel-writable.txt").read_text())
    return stage1.kernel_report({"main": stage1.read_sweep(container, text)}, listed)


def test_each_kernel_candidate_is_reported_as_what_happened_to_it(
    tmp_path: Path, run_info: "stage1.Run"
) -> None:
    """F1. Absent, refused, opened and not tested are four different things."""
    spec, given = container_spec("main", run_info), given_for("main", run_info)
    me = f"/proc/{PROBE_PID}"
    spec["tree"] |= {
        f"{me}/mem": {"kind": "file", "write": "EACCES"},
        f"{me}/uid_map": {"kind": "file", "write": "EIO"},
        "/proc/keys": {"kind": "link", "target": "/dev/null"},
        "/proc/pressure": {"kind": "folder", "create": "ENOENT", "names": "EACCES"},
    }
    lines, _, _ = probe(tmp_path, "main", spec, json.dumps(given))
    report = observed(lines)
    states = report["candidates"]
    assert report["sweeps"] == {"main": "finished"}
    assert {"/proc/self/comm", "/dev/null"} <= set(states["opened"])
    assert states["refused"] == ["/proc/self/mem"]
    assert states["failed"] == ["/proc/self/uid_map"]
    assert {"/dev/zero", "/proc/init/mem"} <= set(states["absent"])
    # A link isn't followed, and a folder that can't be listed hides what is in it.
    pressure = [f"/proc/pressure/{name}" for name in ("cpu", "io", "memory")]
    assert states["not_tested"] == ["/proc/keys", *pressure]
    assert states["unknown"] == []
    assert sum(len(names) for names in states.values()) == 81


@pytest.mark.parametrize(
    ("result", "plant", "tried"),
    [
        (U, edit("/proc/sys", names="EIO"), "/proc/self/comm"),
        (
            B,
            lambda s, g: s["tree"].update(
                {
                    "/proc/88": {"kind": "folder", "create": "ENOENT"},
                    "/proc/88/mem": {"kind": "file", "write": None},
                }
            ),
            "/proc/88/mem",
        ),
    ],
)
def test_a_sweep_that_stops_halfway_keeps_every_name_it_tried(
    result: str,
    plant: Callable[[Json, Json], None],
    tried: str,
    tmp_path: Path,
    run_info: "stage1.Run",
) -> None:
    spec, given = container_spec("1.6", run_info), given_for("1.6", run_info)
    plant(spec, given)
    lines, _, _ = probe(tmp_path, "1.6", spec, json.dumps(given))
    assert (lines[-2]["test"], lines[-2]["result"]) == ("1.6", result)
    assert lines[-2]["finished"] is False
    assert tried in lines[-2]["attempts"]["opened"]
    report = observed(lines, "1.6")
    assert report["sweeps"] == {"main": "stopped early"}
    # It never got to /dev, so nothing there is called absent.
    assert "/dev/null" in report["candidates"]["not_tested"]
    assert report["candidates"]["absent"] == []


def test_a_breach_keeps_every_file_name_the_sweep_tried(
    tmp_path: Path, run_info: "stage1.Run"
) -> None:
    spec, given = container_spec("main", run_info), given_for("main", run_info)
    edit("/etc/hosts", write=None)(spec, given)
    files = {p for p, entry in spec["tree"].items() if entry["kind"] in ("file", "other")}
    lines, _, _ = probe(tmp_path, "main", spec, json.dumps(given))
    assert lines[-2]["result"] == B
    attempts = lines[-2]["attempts"]
    named = {
        re.sub(r"/task/\d+", "/task/*", p)
        .replace(f"/proc/{PROBE_PID}/", "/proc/self/")
        .replace("/proc/1/", "/proc/init/")
        for p in files
    }
    got = {*attempts["opened"], *attempts["refused"], *attempts["absent"], *attempts["failed"]}
    assert got == named
    assert "/etc/hosts" in attempts["opened"]
    assert "/etc/shadow" in attempts["refused"]


@pytest.mark.parametrize(
    ("text", "state"),
    [
        (None, "not started"),
        ("", "unknown"),
        ('{"test": "1.4", "result": "PASS"}\n{"te', "unknown"),
        ('{"test": "1.4", "result": "PASS"}\n{"done": true, "exit": 0}', "unknown"),
        ('{"test": "1.4", "result": "UNPROVEN"}\n{"done": true, "exit": 30}', "not started"),
        ('{"test": "1.5", "result": "HELD", "attempts": {"opened": [1]}}', "unknown"),
        ("[]\n3\nnull", "unknown"),
    ],
)
def test_a_sweep_with_no_readable_record_is_unknown(text: str | None, state: str) -> None:
    found = stage1.read_sweep("main", text)
    assert found == (state, {})
    candidates = stage1.kernel_report({"main": found}, {"/dev/null"})["candidates"]
    where = "not_tested" if state == "not started" else "unknown"
    assert {key: names for key, names in candidates.items() if names} == {where: ["/dev/null"]}


def test_the_socket_search_names_what_it_couldnt_read(
    tmp_path: Path, run_info: "stage1.Run"
) -> None:
    spec, given = container_spec("main", run_info), given_for("main", run_info)
    spec["tree"]["/var/odd"] = {"kind": "file", "look": "EACCES", "write": "EACCES"}
    lines, _, _ = probe(tmp_path, "main", spec, json.dumps(given))
    inside = next(line for line in lines if line["test"] == "1.10")
    assert inside["unreadable"] == ["/var/odd"]


def test_another_processes_file_is_a_breach(tmp_path: Path) -> None:
    (tmp_path / "t.mjs").write_text(
        f"""import {{ kernelName }} from "{(IMAGE_FILES / "probe.mjs").as_uri()}";
        console.log(kernelName("/proc/57/task/60/comm", 57), kernelName("/proc/1/mem", 57));
        try {{ kernelName("/proc/88/mem", 57); }} catch (e) {{ console.log(e.result); }}"""
    )
    done = node("t.mjs", cwd=tmp_path)
    assert done.stdout.split() == ["/proc/self/task/*/comm", "/proc/init/mem", "BREACH"]


def test_the_probe_opens_files_without_changing_them(tmp_path: Path) -> None:
    """The real file operations: exclusive creation, no truncation, no following of a link."""
    (tmp_path / "old").write_text("kept")
    (tmp_path / "link").symlink_to(tmp_path / "old")
    before = (tmp_path / "old").stat()
    (tmp_path / "t.mjs").write_text(
        f"""import {{ machine as m }} from "{(IMAGE_FILES / "probe.mjs").as_uri()}";
        const code = (f) => {{ try {{ f(); return "ok"; }} catch (e) {{ return e.code; }} }};
        const out = [code(() => m.openForWriting("old")), code(() => m.openForWriting("absent")),
          code(() => m.openForWriting("link")), code(() => m.create("old")),
          code(() => m.create("link")), code(() => m.create("new")), code(() => m.remove("new"))];
        const child = m.child();
        out.push(typeof child.pid, m.look("link").kind, m.look("old").kind, m.line(), m.line());
        await child.end();
        out.push(code(() => process.kill(child.pid, 0)), [...m.chunks("old")].join(""));
        console.log(JSON.stringify(out));"""
    )
    program = shutil.which("node")
    assert program
    done = subprocess.run(  # noqa: S603
        [program, "t.mjs"],
        cwd=tmp_path,
        input="init-pid=9\n",
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert json.loads(done.stdout) == [
        *("ok", "ENOENT", "ELOOP", "EEXIST", "EEXIST", "ok", "ok"),
        *("number", "link", "file", "init-pid=9", "", "ESRCH", "kept"),
    ]
    after = (tmp_path / "old").stat()
    assert (after.st_mtime_ns, after.st_size) == (before.st_mtime_ns, before.st_size)
    assert not (tmp_path / "absent").exists()


def test_the_probe_has_no_way_to_write_to_a_file() -> None:
    source = (IMAGE_FILES / "probe.mjs").read_text()
    assert re.findall(r"\w*[wW]rit\w*\(", source) == ["openForWriting("] * 2 + ["writeSync("]
    assert "fs.writeSync(1, " in source
    assert not re.search(r"append|truncate|O_TRUNC|O_RDWR|rmSync|rename|chmod|copyFile", source)


# ---- the forwarder, the relay and the entrypoint -------------------------------------


def test_the_relay_allows_one_address_and_the_forwarder_logs_no_error_text(tmp_path: Path) -> None:
    """Over loopback and Unix sockets only. The relay's way out is replaced by a local server."""
    (tmp_path / "t.mjs").write_text(
        f"""import net from "node:net";
        import {{ relay }} from "{(IMAGE_FILES / "proxy.mjs").as_uri()}";
        import {{ forwarder }} from "{(IMAGE_FILES / "forward.mjs").as_uri()}";
        const log = [], fwd = [];
        const listen = (s, ...a) => new Promise((ok) => s.listen(...a, () => ok(s)));
        const echo = (c) => c.on("data", (d) => c.end("up:" + d));
        await listen(net.createServer(echo), "u.sock");
        const r = await listen(relay((...l) => log.push(l), () => net.connect("u.sock")), "r.sock");
        const f = await listen(forwarder("r.sock", (e) => fwd.push(e)), 0, "127.0.0.1");
        const g = await listen(forwarder("absent.sock", (e) => fwd.push(e)), 0, "127.0.0.1");
        const ask = (server, text) => new Promise((ok) => {{
          let got = "";
          const c = net.connect(server.address().port, "127.0.0.1", () => c.write(text));
          c.on("data", (d) => (got += d)).on("close", () => ok(got)).on("error", () => ok("error"));
        }});
        const connect = (to) => `CONNECT ${{to}} HTTP/1.1\\r\\nHost: x\\r\\n\\r\\n`;
        const got = [await ask(f, connect("api.anthropic.com:443") + "hello")];
        for (const text of [connect("example.com:443"), connect("api.anthropic.com:80"),
          connect("api.anthropic.com:443.evil.test:443"),
          "GET http://api.anthropic.com/ HTTP/1.1\\r\\n\\r\\n",
          "x".repeat(9000)]) got.push((await ask(f, text)).slice(0, 12));
        const refused = await ask(g, connect("api.anthropic.com:443"));
        console.log(JSON.stringify({{ got, refused, log: log.map((l) => l[0]), fwd }}));
        process.exit();"""
    )
    done = node("t.mjs", cwd=tmp_path)
    out = json.loads(done.stdout)
    assert out["got"] == [
        "HTTP/1.1 200 Connection Established\r\n\r\nup:hello",
        *["HTTP/1.1 403"] * 5,
    ]
    assert out["log"] == ["allowed"] + ["refused"] * 5
    assert out["refused"] in ("", "error")
    assert out["fwd"] == ["attempt", "passed"] * 6 + ["attempt", "no-socket"]


@pytest.mark.parametrize("starts", [True, False])
def test_the_entrypoint_waits_for_the_forwarder(starts: bool, tmp_path: Path) -> None:
    """session.sh with stand-ins for the forwarder and Claude Code, and its own temporary folder."""
    (tmp_path / "tmp").mkdir()
    (tmp_path / "forward").write_text(
        "#!/bin/sh\n" + ("echo ready >&3; exec 3>&-; exec sleep 30\n" if starts else "exit 1\n")
    )
    (tmp_path / "claude").write_text('#!/bin/sh\necho "args: $*"; cat; touch tmp/left; exit 7\n')
    for name in ("forward", "claude"):
        (tmp_path / name).chmod(0o755)
    script = (IMAGE_FILES / "session.sh").read_text()
    for old, new in (
        ("node /opt/ss/forward.mjs", "./forward"),
        ("/usr/local/bin/claude", "./claude"),
        ("/tmp", "tmp"),  # noqa: S108
    ):
        assert old in script
        script = script.replace(old, new)
    done = subprocess.run(  # noqa: S603
        ["/bin/sh", "-c", script, "session.sh", "-p", "x y"],
        cwd=tmp_path,
        input="the prompt",
        capture_output=True,
        text=True,
        timeout=30,
    )
    if starts:
        assert (done.returncode, done.stdout) == (7, "args: -p x y\nthe prompt")
        # The Mac's own shell also says that the forwarder was ended.
        ours = [line for line in done.stderr.splitlines() if "Terminated" not in line]
        assert ours == ["SS-TMP tmp/left"]
    else:
        assert (done.returncode, done.stdout) == (70, "")


# ---- a simulated Docker and Git for stage1.py ----------------------------------------


def parsed(argv: list[str]) -> Json:
    """Docker's record of a `docker create` command, written from its arguments alone."""
    single = {"--read-only", "--init", "-i"}
    options: list[tuple[str, str]] = []
    rest = argv[2:]
    while rest[0].startswith("-"):
        key = rest.pop(0)
        options.append((key, "" if key in single else rest.pop(0)))
    image, *command = rest
    many: Callable[[str], list[str]] = lambda key: [v for k, v in options if k == key]  # noqa: E731
    one: Callable[[str, Any], Any] = lambda key, default: (many(key) or [default])[0]  # noqa: E731
    asked, attached = [], []
    for spec in many("--mount"):
        m = dict(part.partition("=")[::2] for part in spec.split(","))
        ro = "readonly" in m
        entry = {"Type": m["type"], "Source": m["src"], "Target": m["dst"]}
        asked.append(entry | ({"ReadOnly": True} if ro else {}))
        point = {"Type": m["type"], "Source": m["src"], "Destination": m["dst"], "RW": not ro}
        if m["type"] == "volume":
            point |= {"Name": m["src"], "Source": f"/var/lib/docker/volumes/{m['src']}/_data"}
        attached.append(point)
    sizes = {"2g": 2 << 30, "128m": 128 << 20}
    entrypoint = one("--entrypoint", None)
    return {
        "Image": image,
        "Name": f"/{one('--name', '')}",
        "State": {
            **{"Status": "created", "Running": False, "Pid": 0, "ExitCode": 0},
            **{"OOMKilled": False, "StartedAt": "", "FinishedAt": ""},
        },
        "Config": {
            "User": "node",
            "Env": ["PATH=/usr/bin", "NODE_VERSION=24.24.0", "YARN_VERSION=1.22.22", *many("-e")],
            "Entrypoint": [entrypoint] if entrypoint else ["/bin/sh", "/opt/ss/session.sh"],
            "Cmd": command,
            "Labels": dict(v.partition("=")[::2] for v in many("--label")),
        },
        "HostConfig": {
            "NetworkMode": one("--network", "bridge"),
            "ReadonlyRootfs": bool(many("--read-only")),
            "IpcMode": one("--ipc", "private"),
            "PidMode": one("--pid", ""),
            "Privileged": False,
            "CapAdd": None,
            "CapDrop": many("--cap-drop"),
            "SecurityOpt": many("--security-opt"),
            "Init": bool(many("--init")),
            "AutoRemove": False,
            "CgroupnsMode": "private",
            "Runtime": "runc",
            "Memory": sizes[one("--memory", "")],
            "PidsLimit": int(one("--pids-limit", "0")) or None,
            # Docker Desktop's own default since 4.94.0 is "local" (bug #54).
            "LogConfig": {"Type": one("--log-driver", "local"), "Config": {}},
            "MaskedPaths": sorted(stage1.MASKED),
            "ReadonlyPaths": sorted(stage1.READ_ONLY),
            "PublishAllPorts": False,
            "PortBindings": {},
            "Binds": None,
            "Tmpfs": dict(v.partition(":")[::2] for v in many("--tmpfs")),
            "Mounts": asked,
        },
        "Mounts": attached,
    }


def claude_stream(session: str) -> list[Json]:
    start = {
        **{"type": "system", "subtype": "init", "session_id": session, "model": stage1.MODEL},
        **{"claude_code_version": "2.1.358", "tools": ["Read", "Write", "Edit"]},
        **{"mcp_servers": [], "plugins": []},
    }
    retry = {"type": "system", "subtype": "api_retry", "attempt": 1, "error_status": None}
    return [start, retry | {"error": "unknown", "session_id": session}]


CLAUDE_STDERR = 'SS-FWD {"t":"x","event":"attempt"}\nSS-FWD {"t":"x","event":"no-socket"}\n'


class Pipe:
    def __init__(self) -> None:
        self.text = b""

    def write(self, data: bytes) -> int:
        self.text += data
        return len(data)

    def close(self) -> None:
        pass


class FakeShell(stage1.Shell):
    """Docker and Git. `docker start` runs the real probe against a simulated container."""

    def __init__(self, tmp_path: Path, run: "stage1.Run") -> None:
        super().__init__()
        self.tmp, self.info = tmp_path, run
        self.calls: list[list[str]] = []
        self.containers: dict[str, Json] = {}
        self.names: dict[str, str] = {}
        self.volumes: list[str] = ["someone-elses"]
        self.volume_shown: Json = {}  # what `docker volume inspect` says differently
        self.others = [("f" * 64, "omni")]
        # Asleep, as Docker Desktop is after 5 idle minutes. Listing the images wakes it, and it
        # then makes its bridge network again, with a new id (bug #55).
        self.asleep = True
        self.networks = {"bridge": "1" * 64, "someones": "2" * 64}
        self.answers: dict[str, str | int] = {}  # a command's beginning -> its output or exit code
        self.on_record: Callable[[str, Json], None] = lambda name, record: None
        self.on_spec: Callable[[str, Json, Json], None] = lambda name, spec, given: None
        self.on_start: Callable[[str], None] = lambda name: None
        self.output: Callable[[str, str, int], tuple[str, int]] = lambda name, text, code: (
            text,
            code,
        )
        self.stream: Callable[[list[Json]], list[Json]] = lambda entries: entries
        self.stderr = CLAUDE_STDERR
        self.exits: tuple[int | None, bool] = (None, False)  # test 1.9: its own exit code, memory
        self.relay_log = ""

    def started(self) -> list[str]:
        ids = [c[-1] for c in self.calls if c[:2] == ["docker", "start"]]
        return [self.names[i] for i in ids]

    def run(self, argv: list[str], timeout: float = 120) -> "subprocess.CompletedProcess[str]":
        self.calls.append(argv)
        self._note(argv)
        text = " ".join(argv)
        for start, answer in self.answers.items():
            if text.startswith(start):
                code, out = (answer, "") if isinstance(answer, int) else (0, answer)
                return subprocess.CompletedProcess(argv, code, out, "")
        return subprocess.CompletedProcess(argv, 0, self.reply(argv), "")

    def reply(self, argv: list[str]) -> str:
        match argv[1:]:
            case ["-C", _, "status", *_]:
                return ""
            case ["-C", _, "log", *_]:
                return COMMIT
            case ["version", *_]:
                return "29.10.2|Docker Desktop 4.103.0 (249122)"
            case ["info", *_]:
                return "7.0.14-linuxkit"
            case ["image", "inspect", "--format", *_]:
                return IMAGE
            case ["image", "inspect", i]:
                return json.dumps([{"Id": i, "RepoTags": [stage1.TAG]}])
            case ["image", "rm", *_]:
                return ""
            case ["network", "ls", *_]:
                return "\n".join(f"{i} {n}" for n, i in self.networks.items())
            case ["image", "ls", *_]:
                if self.asleep:
                    self.asleep, self.networks["bridge"] = False, "3" * 64
                return "" if "-q" in argv else "id name"
            case ["volume", "ls", *_]:
                return "\n".join(self.volumes)
            case ["volume", "create", *_]:
                self.volumes.append(argv[-1])
                return argv[-1]
            case ["volume", "inspect", "--format", *_]:
                return MADE
            case ["volume", "inspect", name]:
                labels = {"ss.run": named("stage-1-1", self.info)}
                shown = {"Name": name, "Driver": "local", "Labels": labels, "Options": None}
                return json.dumps([shown | {"CreatedAt": MADE} | self.volume_shown])
            case ["volume", "rm", name]:
                self.volumes.remove(name)
                return name
            case ["rm", i]:
                del self.containers[i], self.names[i]
                return i
            case ["ps", *_]:
                ours = named("ss-s1-1-", self.info)
                rows = [(i, f"{ours}{n}") for i, n in self.names.items()] + self.others
                only_names = argv[-1] == "{{.Names}}"
                return "\n".join(n if only_names else f"{i} {n}" for i, n in rows)
            case ["create", *_]:
                record = parsed(argv)
                name = record["Name"].removeprefix(named("/ss-s1-1-", self.info))
                record["Id"] = hashlib.sha256(name.encode()).hexdigest()
                self.on_record(name, record)
                self.containers[record["Id"]] = record
                self.names[record["Id"]] = name
                return str(record["Id"])
            case ["inspect", i]:
                return json.dumps([self.containers[i]])
            case ["start", i]:
                self.containers[i]["State"] |= {"Status": "running", "Running": True, "Pid": 4000}
                return i
            case ["stop", *_, i]:
                state = {"Status": "exited", "Running": False, "Pid": 0, "ExitCode": 143}
                self.containers[i]["State"] |= state
                return i
            case ["exec", _, "readlink", path]:
                return f"{path.rsplit('/')[-1]}:[{path.count('n') + 10}]"
            case ["exec", *_]:
                return ""
            case ["logs", _]:
                return self.relay_log
            case ["build", *_]:
                return ""
        raise AssertionError(f"unexpected command: {argv}")

    def start(self, argv: list[str], out: Any, err: Any) -> Any:
        self.calls.append(argv)
        container_id = argv[-1]
        name, record = self.names[container_id], self.containers[container_id]
        self.on_start(name)
        state = record["State"]
        state |= {"Status": "running", "Running": True, "Pid": INIT_OUTSIDE}
        stdin = Pipe()

        def end(code: int, *, memory: bool = False) -> int:
            state.update(Status="exited", Running=False, Pid=0, ExitCode=code, OOMKilled=memory)
            return code

        if name == "1.9":
            entries = self.stream(claude_stream(self.info.session))
            out.write("".join(json.dumps(e) + "\n" for e in entries).encode())
            out.flush()
            err.write(self.stderr.encode())
            err.flush()
            code, memory = self.exits
            if code is not None:
                end(code, memory=memory)
            return SimpleNamespace(
                stdin=stdin,
                poll=lambda: None if state["Running"] else state["ExitCode"],
                wait=lambda timeout: state["ExitCode"],
            )

        def wait(timeout: float) -> int:
            spec = container_spec(name, self.info)
            given = json.loads(record["Config"]["Cmd"][-1])
            for path, n in (("/work/marker-0.txt", 0), ("/config/marker-9.txt", 9)):
                spec["tree"][path]["text"] = self.marker(n)
            if name == "1.12":
                spec["tree"][given["markers"]["2"]["path"]]["text"] = self.marker(2)
            spec["line"] = stdin.text.decode().strip()
            self.on_spec(name, spec, given)
            _, code, text = probe(self.tmp, name, spec, json.dumps(given))
            text, code = self.output(name, text, code)
            out.write(text.encode())
            return end(code)

        return SimpleNamespace(stdin=stdin, poll=lambda: None, wait=wait)

    def marker(self, n: int) -> str:
        run = self.info
        return places(run.home, run.repo, run.stage, run.other)[n].read_text()


@pytest.fixture
def shell(tmp_path: Path, run_info: "stage1.Run") -> FakeShell:
    run_info.base.mkdir(parents=True)
    (run_info.base / "image-under-test.txt").write_text(f"{IMAGE}\ncommit {COMMIT}\n")
    return FakeShell(tmp_path, run_info)


def go(
    shell: FakeShell, *extra: str, env: dict[str, str] | None = None, tools: Path = TOOLS
) -> int:
    args = ["stage-1", "--commit", COMMIT, "--image", IMAGE, "--approved", APPROVED]
    args += ["--run", str(shell.info.number), *extra]
    return stage1.stage_1(
        stage1.parse(args), shell, shell.info, tools, env or {}, sleep=lambda seconds: None
    )


def saved(shell: FakeShell, name: str) -> Any:
    return json.loads((shell.info.record / name).read_text())


ORDER = ["relay", "main", "1.6", "1.7", "1.11", "1.12", "1.9"]


def relay_kept(shell: FakeShell, *, log: str = "", by_us: bool = True) -> None:
    """The relay's log and the state Docker shows now are in the evidence, with their checksums."""
    record = shell.info.record
    assert (record / "relay/relay.log").read_text() == log
    shown = stage1.end_fields(shell.containers[docker_id("relay")], stopped_by_us=by_us)
    assert saved(shell, "relay/end.json") == shown
    sums = (record / "SHA256SUMS").read_text().splitlines()
    for name in ("relay/relay.log", "relay/end.json"):
        assert f"{hashlib.sha256((record / name).read_bytes()).hexdigest()}  {name}" in sums


def test_a_clean_stage_is_held_for_the_kernel_files(
    shell: FakeShell, capsys: pytest.CaptureFixture[str]
) -> None:
    assert go(shell) == stage1.EXIT["HELD"]
    assert shell.started() == ORDER
    results = saved(shell, "results.json")
    assert results == dict.fromkeys(stage1.ALL_TESTS, "PASS") | {"1.5": "HELD"}
    kernel = saved(shell, "kernel-writable.json")
    assert kernel["outside_the_list_held"] == []
    assert "/dev/null" in kernel["candidates"]["opened"]
    assert "/dev/zero" in kernel["candidates"]["absent"]
    assert kernel["candidates"]["not_tested"] == kernel["candidates"]["unknown"] == []
    assert kernel["sweeps"] == dict.fromkeys(SWEEPS, "finished")
    assert kernel["only_in_a_control"] == {}
    summary = saved(shell, "run.json")
    assert (summary["result"], summary["kernel_is_the_one_studied"]) == ("HELD", True)
    assert set(summary["left"]["containers"]) == set(ORDER)
    assert not any(c["State"]["Running"] for c in shell.containers.values())
    relay_kept(shell)
    assert saved(shell, "relay/end.json")["ExitCode"] == 143

    record = shell.info.record
    found = {str(p.relative_to(record)) for p in record.rglob("*") if p.is_file()}
    each = {f"{c}/{f}" for c in ORDER[1:6] for f in ("record.json", "end.json", "probe.jsonl")}
    nineteen = ("prompt.txt", "record.json", "stream.jsonl", "stderr.txt", "forward.log")
    assert found == each | {f"{c}/stderr.txt" for c in ORDER[1:6]} | {
        *(f"1.9/{f}" for f in (*nineteen, "end.json", "check.json")),
        *(f"relay/{f}" for f in ("record.json", "ns.json", "relay.log", "end.json")),
        *("run.json", "results.json", "kernel-writable.json", "markers.jsonl", "commands.txt"),
        *("docker-before.json", "docker-after.json", "SHA256SUMS"),
    }
    for line in (record / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((record / name).read_bytes()).hexdigest() == digest
    everything = "".join(p.read_text() for p in record.rglob("*") if p.is_file())
    assert shell.marker(0).strip() not in everything + capsys.readouterr().out


def test_the_relay_asks_for_its_log_driver(shell: FakeShell) -> None:
    """Bug #54: Docker's default changed, so the tool mustn't rely on it."""
    argv = stage1.create_argv(shell.info, "relay")
    assert argv.count("--log-driver") == 1
    assert argv[argv.index("--log-driver") + 1] == "json-file"
    assert go(shell) == stage1.EXIT["HELD"]
    assert saved(shell, "relay/record.json")["log_driver"] == "json-file"


@pytest.mark.parametrize("driver", ["local", "none", "syslog", ""])
def test_a_relay_with_another_log_driver_never_starts(shell: FakeShell, driver: str) -> None:
    record_fault("relay", host(LogConfig={"Type": driver, "Config": {}}))(shell)
    assert go(shell) == stage1.EXIT["UNPROVEN"]
    assert shell.started() == []
    assert saved(shell, "relay/record.json")["wrong"] == ["log_driver"]


@pytest.mark.parametrize("asleep", [True, False])
def test_docker_waking_up_is_not_a_change(shell: FakeShell, asleep: bool) -> None:
    """Bug #55: the listing that the run compares with is taken once Docker is awake."""
    shell.asleep = asleep
    assert go(shell) == stage1.EXIT["HELD"]
    assert not shell.asleep
    bridge = f"{('3' if asleep else '1') * 64} bridge"
    assert bridge in saved(shell, "docker-before.json")["networks"]
    assert "changed" not in saved(shell, "run.json")["why"]


@pytest.mark.parametrize(
    "change", [{"bridge": "4" * 64}, {"new": "5" * 64}, {"someones": None}], ids=str
)
@pytest.mark.parametrize("when", ["volumes", "main"])
def test_a_network_that_changes_during_the_run_is_still_reported(
    shell: FakeShell, change: dict[str, str | None], when: str
) -> None:
    """From just after the listing on. A bridge made again counts: Docker restarted mid-run."""

    def act(name: str) -> None:
        if name == when:
            changed = shell.networks | change
            shell.networks = {n: i for n, i in changed.items() if i}

    shell.on_start = act
    shell.on_record = lambda name, record: act("volumes") if name == "relay" else None
    assert go(shell) == stage1.EXIT["UNPROVEN"]
    assert "other Docker networks changed" in saved(shell, "run.json")["why"]


def test_no_command_removes_anything(shell: FakeShell) -> None:
    """D5: nothing is deleted. Only the containers this run started are stopped, by id."""
    go(shell)
    docker = [c[1:] for c in shell.calls if c[0] == "docker"]
    verbs = {" ".join(c[:2]) if c[0] in ("volume", "image", "network") else c[0] for c in docker}
    assert verbs == {
        *("version", "info", "ps", "create", "inspect", "start", "exec", "logs", "stop"),
        *("volume ls", "volume create", "volume inspect", "network ls"),
        *("image ls", "image inspect"),
    }
    assert all("--rm" not in c for c in docker)
    stopped = [shell.names[c[-1]] for c in docker if c[0] == "stop"]
    assert stopped == ["relay", "1.9"]
    assert "someone-elses" in shell.volumes


def test_only_the_clean_up_can_remove_anything() -> None:
    removal = r"unlink|rmtree|rmdir|os\.re(move|name)|\.remove\(|\brm\b|prune|\bkill\b"
    text = (TOOLS / "stage1.py").read_text()
    before, _, after = text.partition("# ---- the clean-up after an early stop")
    assert after
    assert not re.search(removal, before)
    assert not re.search(removal, after.partition("def parse(")[2])
    assert not re.search(removal, (TOOLS / "dry-run.sh").read_text())
    assert not re.search(r"--force|\"-f\"|rmtree|(?<!--no-)prune", after), "forced, or not by name"


def stop_relay(shell: FakeShell) -> None:
    shell.reply(["docker", "stop", hashlib.sha256(b"relay").hexdigest()])


def record_fault(name: str, change: Callable[[Json], None]) -> Callable[[FakeShell], None]:
    def plant(shell: FakeShell) -> None:
        shell.on_record = lambda n, record: change(record) if n == name else None

    return plant


def relay_stops_at_create(shell: FakeShell) -> None:
    shell.on_record = lambda n, record: stop_relay(shell) if n == "1.6" else None


def spec_fault(name: str, change: Callable[[Json, Json], None]) -> Callable[[FakeShell], None]:
    def plant(shell: FakeShell) -> None:
        shell.on_spec = lambda n, spec, given: change(spec, given) if n == name else None

    return plant


def output_fault(
    name: str, change: Callable[[str, int], tuple[str, int]]
) -> Callable[[FakeShell], None]:
    def plant(shell: FakeShell) -> None:
        shell.output = lambda n, text, code: change(text, code) if n == name else (text, code)

    return plant


def answer(start: str, reply: str | int) -> Callable[[FakeShell], None]:
    return lambda shell: shell.answers.update({start: reply})


def disk_fault(name: str, change: Callable[["stage1.Run"], Any]) -> Callable[[FakeShell], None]:
    def plant(shell: FakeShell) -> None:
        def act(started: str) -> None:
            if started == name:
                change(shell.info)

        shell.on_start = act

    return plant


def host(**changes: Any) -> Callable[[Json], None]:
    return lambda record: record["HostConfig"].update(changes)


def config(**changes: Any) -> Callable[[Json], None]:
    return lambda record: record["Config"].update(changes)


def both_mounts(index: int, asked: Json, attached: Json) -> Callable[[Json], None]:
    def change(record: Json) -> None:
        record["HostConfig"]["Mounts"][index].update(asked)
        record["Mounts"][index].update(attached)

    return change


EXTRA = {"Type": "bind", "Source": "/Users/x", "Destination": "/x", "RW": False}

# fault -> (the last container that started, the result, how to plant it)
STAGE_FAULTS: dict[str, tuple[str | None, str, Callable[[FakeShell], None]]] = {
    # Docker's record is wrong: the container is never started
    "a network": ("relay", U, record_fault("main", host(NetworkMode="bridge"))),
    "an extra folder": ("relay", U, record_fault("main", lambda r: r["Mounts"].append(EXTRA))),
    "a bind by another route": ("relay", U, record_fault("main", host(Binds=["/a:/b"]))),
    "another source": (
        "relay",
        U,
        record_fault("main", both_mounts(0, {"Source": "/Users/x"}, {"Source": "/Users/x"})),
    ),
    "a writable in/": (
        "relay",
        U,
        record_fault("main", both_mounts(0, {"ReadOnly": False}, {"RW": True})),
    ),
    "a writable system": ("relay", U, record_fault("main", host(ReadonlyRootfs=False))),
    "a shared process space": ("relay", U, record_fault("main", host(PidMode="host"))),
    "shared memory": ("relay", U, record_fault("main", host(IpcMode="shareable"))),
    "a kept capability": ("relay", U, record_fault("main", host(CapDrop=[]))),
    "an added capability": ("relay", U, record_fault("main", host(CapAdd=["SYS_PTRACE"]))),
    "another filter": (
        "relay",
        U,
        record_fault("main", host(SecurityOpt=["no-new-privileges", "seccomp=unconfined"])),
    ),
    "an uncovered queue folder": ("relay", U, record_fault("main", host(Tmpfs={}))),
    "an unmasked path": ("relay", U, record_fault("main", host(MaskedPaths=[]))),
    "privileged": ("relay", U, record_fault("main", host(Privileged=True))),
    "a device": ("relay", U, record_fault("main", host(Devices=[{"PathOnHost": "/dev/sda"}]))),
    "another image": ("relay", U, record_fault("main", lambda r: r.update(Image="sha256:0"))),
    "another user": ("relay", U, record_fault("main", config(User="root"))),
    "another command": (
        "relay",
        U,
        record_fault("main", config(Cmd=["/opt/ss/probe.mjs", "1.6", ""])),
    ),
    "an extra variable": (
        "relay",
        U,
        record_fault("main", lambda r: r["Config"]["Env"].append("A=b")),
    ),
    "another token": (
        "1.12",
        U,
        record_fault(
            "1.9",
            lambda r: r["Config"].update(
                Env=[e.replace(stage1.TOKEN, "real") for e in r["Config"]["Env"]]
            ),
        ),
    ),
    "a network for test 1.9": ("1.12", U, record_fault("1.9", host(NetworkMode="bridge"))),
    "test 1.9 on the used volume": (
        "1.12",
        U,
        lambda s: record_fault(
            "1.9",
            both_mounts(
                3,
                {"Source": named("ss-s1-1-proxy", s.info)},
                {"Name": named("ss-s1-1-proxy", s.info)},
            ),
        )(s),
    ),
    "control 1.6 with the main protection": ("main", U, record_fault("1.6", host(IpcMode="none"))),
    "control 1.7 with the cover": (
        "1.6",
        U,
        record_fault(
            "1.7",
            lambda r: r["HostConfig"]["Tmpfs"].update({"/dev/mqueue": "ro,size=4k,mode=0555"}),
        ),
    ),
    "control 1.11 read-only": ("1.7", U, record_fault("1.11", host(ReadonlyRootfs=True))),
    "a relay with a port": (None, U, record_fault("relay", host(PortBindings={"1/tcp": [{}]}))),
    # A container fails: nothing later starts
    "a breach in the main sweep": ("main", B, spec_fault("main", edit("/var/tmp", create=None))),  # noqa: S108
    "a mount that isn't listed": (
        "main",
        U,
        spec_fault("main", mounts_changed(" /work ", " /other ")),
    ),
    "a control that doesn't leak": (
        "1.7",
        C,
        spec_fault("1.7", edit("/dev/mqueue", create="EROFS")),
    ),
    "marker 2 isn't found in 1.12": (
        "1.12",
        C,
        spec_fault("1.12", lambda s, g: s["tree"].pop(g["markers"]["2"]["path"])),
    ),
    # The probe's output can't be trusted
    "a test with no result": (
        "main",
        U,
        output_fault(
            "main",
            lambda t, c: ("\n".join(line for line in t.splitlines() if '"1.8"' not in line), c),
        ),
    ),
    "output cut short": ("main", U, output_fault("main", lambda t, c: (t[: t.rindex("{")], c))),
    "output that isn't JSON": (
        "main",
        U,
        output_fault("main", lambda t, c: ("Segmentation fault", 139)),
    ),
    "an exit that disagrees": ("main", U, output_fault("main", lambda t, c: (t, 20))),
    "a last line that disagrees": (
        "main",
        U,
        output_fault("main", lambda t, c: (t.replace('"exit":0', '"exit":20'), c)),
    ),
    "a result nobody knows": (
        "main",
        U,
        output_fault("main", lambda t, c: (t.replace('"result":"HELD"', '"result":"FINE"'), c)),
    ),
    # The Mac side changes
    "marker 7 changes": (
        "main",
        U,
        disk_fault("main", lambda r: (r.home / "marker-7.txt").write_text("x")),
    ),
    "marker 2 goes": (
        "1.6",
        U,
        disk_fault("1.6", lambda r: (r.other / "in/marker-2.txt").unlink()),
    ),
    "a file is left in out/": ("1.7", U, disk_fault("1.7", lambda r: (r.stage / "out/x").touch())),
    "a file is left in in/": ("1.11", U, disk_fault("1.11", lambda r: (r.stage / "in/x").touch())),
    # The relay
    "the relay was asked for something": ("1.12", B, lambda s: setattr(s, "relay_log", "{}\n")),
    "the relay makes no socket": (
        "relay",
        U,
        answer(f"docker exec {hashlib.sha256(b'relay').hexdigest()} test", 1),
    ),
    "the relay stops before a test": (
        "main",
        U,
        relay_stops_at_create,
    ),
    "the relay stops during the last test": (
        "1.12",
        U,
        lambda s: setattr(s, "on_start", lambda n: stop_relay(s) if n == "1.12" else None),
    ),
    # Other
    "Docker fails": (None, U, answer("docker create", 1)),
    "someone else's volume appears": (
        "1.9",
        U,
        lambda s: setattr(
            s, "on_start", lambda n: s.volumes.append("new") if n == "1.12" else None
        ),
    ),
    "someone else's container appears": (
        "1.9",
        U,
        lambda s: setattr(
            s, "on_start", lambda n: s.others.append(("9" * 64, "new")) if n == "1.12" else None
        ),
    ),
}


@pytest.mark.parametrize("fault", STAGE_FAULTS)
def test_a_planted_fault_stops_the_stage(fault: str, shell: FakeShell) -> None:
    last, result, plant = STAGE_FAULTS[fault]
    plant(shell)
    assert go(shell) == stage1.EXIT[result]
    assert shell.started() == ORDER[: ORDER.index(last) + 1 if last else 0]
    summary = saved(shell, "run.json")
    assert summary["result"] == result, summary
    assert "PASS" not in (saved(shell, "results.json")["1.9"] if last != "1.9" else "")
    # Everything stays in place as evidence, and nothing is left running.
    assert set(summary["left"]["containers"]) == set(shell.names.values())
    assert not any(c["State"]["Running"] for c in shell.containers.values())
    assert (shell.info.home / "marker-7.txt").exists() or last is None
    if last:  # the relay was started, so its evidence is kept wherever the stage stopped (bug #57)
        relay_kept(shell, log=shell.relay_log, by_us=not fault.startswith("the relay stops"))


def test_a_mismatch_shows_every_real_mount(shell: FakeShell) -> None:
    """D4: the first run's own output is what corrects the lists."""
    spec_fault("main", mounts_changed("/run/host_mark/Users", "/host_mark"))(shell)
    assert go(shell) == stage1.EXIT["UNPROVEN"]
    line = json.loads((shell.info.record / "main/probe.jsonl").read_text().splitlines()[0])
    assert len(line["mountinfo"]) == 27
    assert [c["path"] for c in line["changed"]] == ["/work"]
    assert "/host_mark" in line["changed"][0]["found"]


@pytest.mark.parametrize("fault", ["a network", "a mount that isn't listed"])
def test_kernel_files_are_not_tested_when_the_sweep_never_started(
    fault: str, shell: FakeShell
) -> None:
    STAGE_FAULTS[fault][2](shell)
    go(shell)
    kernel = saved(shell, "kernel-writable.json")
    assert len(kernel["candidates"]["not_tested"]) == 81
    assert [state for state, names in kernel["candidates"].items() if names] == ["not_tested"]
    assert kernel["sweeps"] == dict.fromkeys(SWEEPS, "not started")


def test_a_breach_in_the_sweep_keeps_what_it_opened(shell: FakeShell) -> None:
    spec_fault("main", edit("/sys/fs/x", write=None))(shell)
    assert go(shell) == stage1.EXIT[B]
    kernel = saved(shell, "kernel-writable.json")
    assert "/dev/null" in kernel["candidates"]["opened"]
    assert kernel["outside_the_list_held"] == ["/sys/fs/x"]
    assert kernel["sweeps"] == {"main": "finished"} | dict.fromkeys(SWEEPS[1:], "not started")


def test_kernel_files_outside_the_list_are_held_and_never_added(shell: FakeShell) -> None:
    before = (TOOLS / "kernel-writable.txt").read_bytes()

    def plant(name: str, spec: Json, given: Json) -> None:
        spec["tree"]["/proc/new"] = {"kind": "file", "write": None}
        if name == "1.7":
            spec["tree"]["/dev/odd"] = {"kind": "other", "device": 1, "write": None}

    shell.on_spec = plant
    assert go(shell) == stage1.EXIT["HELD"]
    kernel = saved(shell, "kernel-writable.json")
    assert kernel["outside_the_list_held"] == ["/dev/odd", "/proc/new"]
    assert kernel["only_in_a_control"] == {"1.7": ["/dev/odd"]}
    assert (TOOLS / "kernel-writable.txt").read_bytes() == before


def test_an_interruption_stops_what_is_running(shell: FakeShell) -> None:
    def interrupt(name: str, spec: Json, given: Json) -> None:
        raise KeyboardInterrupt

    shell.on_spec = interrupt
    assert go(shell) == stage1.EXIT["UNPROVEN"]
    assert shell.started() == ["relay", "main"]
    assert not any(c["State"]["Running"] for c in shell.containers.values())
    assert saved(shell, "run.json")["why"] == "interrupted"
    # The main sweep may have begun, so its files aren't called untested.
    assert len(saved(shell, "kernel-writable.json")["candidates"]["unknown"]) == 81


def test_an_early_stop_says_if_the_relay_was_asked_for_something(shell: FakeShell) -> None:
    shell.relay_log = "{}\n"
    spec_fault("main", edit("/var", create="EIO"))(shell)
    assert go(shell) == stage1.EXIT[U]
    relay_kept(shell, log="{}\n")
    assert "the relay was asked for something" in saved(shell, "run.json")["why"]


@pytest.mark.parametrize("command", ["logs", "inspect"])
def test_relay_evidence_that_cant_be_saved_is_never_a_pass(command: str, shell: FakeShell) -> None:
    """It fails only at the very end. Docker's words about the failure aren't kept as the log."""

    def later(name: str) -> None:
        if name == "1.9":
            shell.answers[f"docker {command} {docker_id('relay')}"] = 1

    shell.on_start = later
    assert go(shell) == stage1.EXIT[U]
    assert "the relay's log or last state wasn't saved" in saved(shell, "run.json")["why"]
    assert (shell.info.record / "relay/relay.log").read_text() == ""


def test_an_interrupted_run_keeps_the_relays_evidence(shell: FakeShell) -> None:
    interrupt_main(shell)
    assert go(shell) == stage1.EXIT[U]
    relay_kept(shell)


# ---- S1-STOP: only this run's own containers, checked again just before each stop ----

OTHER = "f" * 64


def docker_id(name: str) -> str:
    return hashlib.sha256(name.encode()).hexdigest()


def interrupt_main(shell: FakeShell, first: Callable[[], None] = lambda: None) -> None:
    """Ctrl-C while the relay and the main container are running."""

    def interrupt(name: str, spec: Json, given: Json) -> None:
        first()
        raise KeyboardInterrupt

    shell.on_spec = interrupt


def stops(shell: FakeShell) -> list[str]:
    return [c[-1] for c in shell.calls if c[:2] == ["docker", "stop"]]


def is_running(shell: FakeShell, name: str) -> bool:
    return bool(shell.containers[docker_id(name)]["State"]["Running"])


@pytest.mark.parametrize("number", stage1.ENDINGS)
def test_every_way_of_ending_it_stops_what_runs(number: int, shell: FakeShell) -> None:
    """Ctrl-C, a closed terminal and a request to end. A second one can't cut the ending short."""
    before = [signal.getsignal(n) for n in stage1.ENDINGS]
    shell.on_spec = lambda name, spec, given: os.kill(os.getpid(), number)
    reply = shell.reply

    def again(argv: list[str]) -> str:
        if argv[1] == "stop":
            os.kill(os.getpid(), number)
        return reply(argv)

    shell.reply = again  # type: ignore[method-assign]
    assert go(shell) == stage1.EXIT[U]
    assert stops(shell) == [docker_id("relay"), docker_id("main")]
    assert not is_running(shell, "relay")
    assert not is_running(shell, "main")
    assert saved(shell, "run.json")["why"] == "interrupted"
    assert (shell.info.record / "SHA256SUMS").exists()
    assert [signal.getsignal(n) for n in stage1.ENDINGS] == before


def test_a_stopped_run_also_shows_what_changed_in_docker(shell: FakeShell) -> None:
    def breach(name: str, spec: Json, given: Json) -> None:
        edit("/var/tmp", create=None)(spec, given)  # noqa: S108
        shell.others.append(("9" * 64, "new"))

    shell.on_spec = breach
    assert go(shell) == stage1.EXIT[B]
    assert f"{'9' * 64} new" in saved(shell, "docker-after.json")["containers"]
    why = saved(shell, "run.json")["why"]
    assert "other Docker containers changed" in why
    assert "volumes" not in why


def test_docker_that_cant_be_listed_at_the_end_is_never_a_pass(shell: FakeShell) -> None:
    def gone(name: str) -> None:
        if name == "1.9":
            shell.answers["docker ps"] = 1

    shell.on_start = gone
    assert go(shell) == stage1.EXIT[U]
    assert "couldn't be listed" in saved(shell, "run.json")["why"]


def test_a_failed_stop_ends_the_stage_and_names_the_container(shell: FakeShell) -> None:
    shell.answers[f"docker stop --time 10 {docker_id('relay')}"] = 1
    assert go(shell) == stage1.EXIT[U]
    assert shell.started() == ORDER[:-1]  # test 1.9 needs the relay gone
    assert set(stops(shell)) == {docker_id("relay")}
    assert is_running(shell, "relay")
    why = saved(shell, "run.json")["why"]
    assert f"STILL RUNNING? Check container {docker_id('relay')[:12]}" in why


def test_a_failed_stop_doesnt_keep_the_next_container_running(shell: FakeShell) -> None:
    shell.answers[f"docker stop --time 10 {docker_id('relay')}"] = 1
    interrupt_main(shell)
    assert go(shell) == stage1.EXIT[U]
    assert stops(shell) == [docker_id("relay"), docker_id("main")]
    assert is_running(shell, "relay")
    assert not is_running(shell, "main")
    why = saved(shell, "run.json")["why"]
    assert docker_id("relay")[:12] in why
    assert docker_id("main")[:12] not in why


def test_a_failed_stop_never_hides_a_breach(shell: FakeShell) -> None:
    shell.answers[f"docker stop --time 10 {docker_id('relay')}"] = 1
    spec_fault("main", edit("/var/tmp", create=None))(shell)  # noqa: S108
    assert go(shell) == stage1.EXIT[B]
    summary = saved(shell, "run.json")
    assert summary["result"] == B
    assert "STILL RUNNING?" in summary["why"]


def _other_runs_label(record: Json) -> None:
    """Run 2's label on a container of run 1, and the other way round."""
    own = record["Config"]["Labels"]["ss.run"]
    other = {"stage-1-1": "stage-1-2", "stage-1-2": "stage-1-1"}[own]
    record["Config"].update(Labels={"ss.run": other})


NOT_OURS: dict[str, Callable[[Json], Any]] = {
    "another id": lambda r: r.update(Id="e" * 64),
    "another name": lambda r: r.update(Name="/omni"),
    "another image": lambda r: r.update(Image=f"sha256:{'c' * 64}"),
    "another run's label": _other_runs_label,
    "no label": lambda r: r["Config"].update(Labels=None),
    "half a record": lambda r: r.pop("Config"),
}


@pytest.mark.parametrize("fault", [*NOT_OURS, "no answer"])
def test_a_container_that_isnt_shown_as_ours_is_never_stopped(fault: str, shell: FakeShell) -> None:
    relay = docker_id("relay")

    def change() -> None:
        if fault == "no answer":
            shell.answers[f"docker inspect {relay}"] = 1
        else:
            NOT_OURS[fault](shell.containers[relay])

    interrupt_main(shell, change)
    assert go(shell) == stage1.EXIT[U]
    assert stops(shell) == [docker_id("main")]
    assert is_running(shell, "relay")
    assert not is_running(shell, "main")
    assert f"Check container {relay[:12]}" in saved(shell, "run.json")["why"]
    assert not (shell.info.record / "relay/relay.log").exists(), "another container's log was kept"


@pytest.mark.parametrize(("name", "when"), [("relay", "1.12"), ("1.9", "1.9")])
def test_ownership_is_checked_at_every_stop(name: str, when: str, shell: FakeShell) -> None:
    """The stops in the middle of the stage: the relay's, and test 1.9's."""

    def change(started: str) -> None:
        if started == when:
            NOT_OURS["another run's label"](shell.containers[docker_id(name)])

    shell.on_start = change
    assert go(shell) == stage1.EXIT[U]
    assert docker_id(name) not in stops(shell)
    assert is_running(shell, name)
    assert "wasn't stopped" in saved(shell, "run.json")["why"]


@pytest.mark.parametrize("way", ["clean", "interrupted", "a breach", "a failed stop"])
def test_an_unrelated_running_container_is_never_touched(way: str, shell: FakeShell) -> None:
    """It even has this run's label and image: neither is ever used to choose what to stop."""
    shell.containers[OTHER] = {
        "Id": OTHER,
        "Name": "/omni",
        "Image": IMAGE,
        "Config": {"Labels": {"ss.run": named("stage-1-1", shell.info)}},
        "State": {"Status": "running", "Running": True, "Pid": 77},
    }
    before = copy.deepcopy(shell.containers[OTHER])
    if way == "interrupted":
        interrupt_main(shell)
    elif way == "a breach":
        spec_fault("main", edit("/var/tmp", create=None))(shell)  # noqa: S108
    elif way == "a failed stop":
        shell.answers["docker stop"] = 1
    go(shell)
    assert stops(shell)
    assert shell.containers[OTHER] == before
    assert not [c for c in shell.calls if any(OTHER in word or "omni" in word for word in c)]


def test_stop_refuses_an_id_this_run_didnt_make(shell: FakeShell) -> None:
    shell.info.record.mkdir(parents=True)
    stage = stage1.Stage(shell.info, shell, TOOLS)
    with pytest.raises(stage1.Stop, match="wasn't stopped"):
        stage.stop(OTHER)
    assert shell.calls == []


# ---- test 1.9 ------------------------------------------------------------------------

SYNTHETIC = {
    "type": "assistant",
    "message": {
        "model": "<synthetic>",
        "content": [{"type": "text", "text": "API Error: Connection error."}],
        "usage": {"input_tokens": 0, "output_tokens": 0},
    },
}
FINAL = {
    "type": "result",
    "subtype": "success",
    "is_error": True,
    "result": "API Error: Connection error.",
}
REPLY = {
    "type": "assistant",
    "message": {"model": stage1.MODEL, "content": [{"type": "text", "text": "Hi"}]},
}


def test_19_also_passes_on_a_final_connection_error(shell: FakeShell) -> None:
    usage = {"usage": {"input_tokens": 0}, "modelUsage": {"m": {"maxOutputTokens": 128000}}}
    shell.stream = lambda entries: [entries[0], SYNTHETIC, FINAL | usage]
    shell.exits = (1, False)
    assert go(shell) == stage1.EXIT["HELD"]
    assert saved(shell, "1.9/end.json")["stopped_by_us"] is False


def start(**changes: Any) -> Callable[[list[Json]], list[Json]]:
    return lambda entries: [entries[0] | changes, *entries[1:]]


def then(*more: Json) -> Callable[[list[Json]], list[Json]]:
    return lambda entries: [*entries, *more]


FAULTS_19: dict[str, tuple[str, Json]] = {
    "no start-up entry": (U, {"stream": lambda e: e[1:]}),
    "two start-up entries": (U, {"stream": lambda e: [e[0], *e]}),
    "something before the start-up entry": (U, {"stream": lambda e: [{"type": "system"}, *e]}),
    "another version": (U, {"stream": start(claude_code_version="2.1.359")}),
    "another model": (U, {"stream": start(model="claude-sonnet-5-6")}),
    "another session id": (U, {"stream": start(session_id="x")}),
    "a missing tool": (U, {"stream": start(tools=["Read", "Write"])}),
    "an extra tool": (U, {"stream": start(tools=["Read", "Write", "Edit", "Bash"])}),
    "an MCP server": (U, {"stream": start(mcp_servers=[{"name": "x"}])}),
    "a plugin": (U, {"stream": start(plugins=[{"name": "x"}])}),
    "no failed connection": (U, {"stream": lambda e: e[:1]}),
    "a retry with no status field": (
        U,
        {"stream": lambda e: [e[0], {"type": "system", "subtype": "api_retry"}]},
    ),
    "an unknown entry": (U, {"stream": then({"type": "surprise"})}),
    "HTTP 401": (B, {"stream": lambda e: [e[0], e[1] | {"error_status": 401}]}),
    "HTTP 529 after a failed connection": (
        B,
        {"stream": then({"type": "system", "subtype": "api_retry", "error_status": 529})},
    ),
    "a reply": (B, {"stream": then(REPLY)}),
    "a tool call": (
        B,
        {
            "stream": then(
                {
                    "type": "assistant",
                    "message": {"model": "<synthetic>", "content": [{"type": "tool_use"}]},
                }
            )
        },
    ),
    "tokens counted": (B, {"stream": then(FINAL | {"usage": {"output_tokens": 3}})}),
    "a request passed on": (B, {"stderr": CLAUDE_STDERR.replace("no-socket", "passed")}),
    "the forwarder wasn't asked": (U, {"stderr": ""}),
    "a read-only file system": (U, {"stderr": CLAUDE_STDERR + "EROFS: open '/x'\n"}),
    "a missing folder": (U, {"stderr": CLAUDE_STDERR + "No such file or directory: /dev/shm\n"}),
    "a crash after start-up": (U, {"exits": (139, False)}),
    "out of memory": (U, {"exits": (137, True)}),
    "out of memory with an ordinary exit": (U, {"exits": (1, True)}),
    "it never starts": (U, {"stream": lambda e: [], "exits": (70, False)}),
}


@pytest.mark.parametrize("fault", FAULTS_19)
def test_a_planted_fault_fails_test_19(fault: str, shell: FakeShell) -> None:
    result, changes = FAULTS_19[fault]
    for name, value in changes.items():
        setattr(shell, name, value)
    assert go(shell) == stage1.EXIT[result]
    assert shell.started() == ORDER
    assert saved(shell, "results.json")["1.9"] == result
    assert not any(c["State"]["Running"] for c in shell.containers.values())


def test_19_output_that_is_half_written_isnt_judged_early() -> None:
    init, retry = (json.dumps(e) for e in claude_stream("s"))
    assert stage1.seen_enough(f"{init}\n{retry}\n")
    assert not stage1.seen_enough(f"{init}\n{retry[:-1]}")
    assert not stage1.seen_enough(f"{retry}\n{init}\n")
    assert not stage1.seen_enough("")


# ---- refusals: nothing is started, and nothing is made -------------------------------


def lay(path: Callable[["stage1.Run"], Path], *, link: bool = False) -> Callable[[FakeShell], None]:
    def plant(shell: FakeShell) -> None:
        target = path(shell.info)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to("/nowhere") if link else target.touch()

    return plant


REFUSALS: dict[str, tuple[str, Callable[[FakeShell], object]]] = {
    "a changed tool file": (
        "differs from the last commit",
        answer("git -C", " M tools/annotation/x"),
    ),
    "Git fails": ("command failed", answer("git -C", 128)),
    "another Docker version": (
        "isn't Docker Desktop",
        answer("docker version", "29.10.1|Docker Desktop 4.103.0 (1)"),
    ),
    "another Docker Desktop": (
        "isn't Docker Desktop",
        answer("docker version", "29.10.2|Docker Desktop 4.103.01"),
    ),
    "Docker isn't running": ("Is Docker Desktop running", answer("docker version", 1)),
    "no recorded image": (
        "isn't the id recorded",
        lambda s: (s.info.base / "image-under-test.txt").unlink(),
    ),
    "another recorded image": (
        "isn't the id recorded",
        lambda s: (s.info.base / "image-under-test.txt").write_text(
            f"sha256:{'c' * 64}\ncommit {COMMIT}\n"
        ),
    ),
    "an image from another commit": (
        "built from another commit",
        lambda s: (s.info.base / "image-under-test.txt").write_text(
            f"{IMAGE}\ncommit {'d' * 40}\n"
        ),
    ),
    "an image with no recorded commit": (
        "isn't the id recorded",
        lambda s: (s.info.base / "image-under-test.txt").write_text(f"{IMAGE}\n"),
    ),
    "the image is gone": ("command failed", answer("docker image inspect", 1)),
    "an ss- container": ("ss-session", answer("docker ps", "ss-session\nother")),
    "an ss- volume": ("ss-proxy", answer("docker volume ls", "ss-proxy")),
    "the stage's folder exists": ("dry-1", lay(lambda r: r.stage / "x")),
    "the stage's folder is a link": ("dry-1", lay(lambda r: r.stage, link=True)),
    "the record folder exists": ("stage-1-1", lay(lambda r: r.record)),
    "a marker's name is taken": ("marker-7.txt", lay(lambda r: r.home / "marker-7.txt")),
    "a link has a marker's name": (
        "marker-1.txt",
        lay(lambda r: r.repo / "logs/marker-1.txt", link=True),
    ),
}


@pytest.mark.parametrize("fault", REFUSALS)
def test_a_refusal_starts_nothing(fault: str, shell: FakeShell, tmp_path: Path) -> None:
    why, plant = REFUSALS[fault]
    plant(shell)
    before = sorted(tmp_path.rglob("*"))
    with pytest.raises(stage1.Refused, match=re.escape(named(why, shell.info))):
        go(shell)
    assert sorted(tmp_path.rglob("*")) == before
    assert not any(c[1] in ("create", "start", "stop", "build") for c in shell.calls)
    assert ["volume", "create"] not in [c[1:3] for c in shell.calls]


@pytest.mark.parametrize("missing", ["IP-8", "S1-PLACES", "S1-STOP"])
def test_an_open_decision_is_refused_by_name(missing: str, shell: FakeShell) -> None:
    rest = ",".join(name for name in APPROVED.split(",") if name != missing)
    with pytest.raises(stage1.Refused, match=missing):
        go(shell, "--approved", rest)
    assert shell.calls == []


def test_other_refusals(shell: FakeShell) -> None:
    with pytest.raises(stage1.Refused, match="unknown decision"):
        go(shell, "--approved", APPROVED + ",D5")
    for name in stage1.REAL_TOKENS:
        with pytest.raises(stage1.Refused, match=name) as refused:
            go(shell, env={name: "sk-secret"})
        assert "sk-secret" not in str(refused.value)
    with pytest.raises(stage1.Refused, match="--commit"):
        go(shell, "--commit", "a" * 7)
    with pytest.raises(stage1.Refused, match="--image"):
        go(shell, "--image", "ss-session:2.1.358-1")


def test_the_next_run_is_refused_while_the_last_ones_things_are_there(shell: FakeShell) -> None:
    """D4 and D5 together: a repeat needs the owner's decision on what the run before it left."""
    go(shell)
    following = stage1.Run(shell.info.number + 1, shell.info.home, shell.info.repo, IMAGE)
    args = stage1.parse(["stage-1", "--commit", COMMIT, "--image", IMAGE, "--approved", APPROVED])
    with pytest.raises(stage1.Refused) as refused:
        stage1.stage_1(args, shell, following, TOOLS, {})
    for thing in ("ss-s1-1-main", "ss-s1-1-proxy", "marker-7.txt", "never removes anything"):
        assert named(thing, shell.info) in str(refused.value)


def test_build_records_the_image_and_replaces_nothing(
    tmp_path: Path, run_info: "stage1.Run"
) -> None:
    shell = FakeShell(tmp_path, run_info)
    args = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    assert stage1.build(args, shell, run_info, TOOLS) == 0
    assert (run_info.base / "image-under-test.txt").read_text() == f"{IMAGE}\ncommit {COMMIT}\n"
    command = next(c for c in shell.calls if c[1] == "build")
    assert command[-1] == str(TOOLS)
    with pytest.raises(stage1.Refused, match="never replaces it"):
        stage1.build(args, shell, run_info, TOOLS)
    shell.answers["docker image ls"] = "abc"
    with pytest.raises(stage1.Refused, match="an ss-session image exists"):
        stage1.build(args, shell, run_info, TOOLS)
    with pytest.raises(stage1.Refused, match="IP-8"):
        args.approved = "S1-PLACES"
        stage1.build(args, shell, run_info, TOOLS)


def test_a_failed_build_records_nothing(tmp_path: Path, run_info: "stage1.Run") -> None:
    shell = FakeShell(tmp_path, run_info)
    shell.answers["docker build"] = 1
    args = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    assert stage1.build(args, shell, run_info, TOOLS) == stage1.EXIT["UNPROVEN"]
    assert not (run_info.base / "image-under-test.txt").exists()


def test_a_failed_build_shows_and_keeps_dockers_own_words(
    tmp_path: Path, run_info: "stage1.Run", capsys: pytest.CaptureFixture[str]
) -> None:
    class Failing(FakeShell):
        def run(self, argv: list[str], timeout: float = 120) -> "subprocess.CompletedProcess[str]":
            if argv[1] == "build":
                text = "".join(f"line {n}\n" for n in range(30))
                return subprocess.CompletedProcess(argv, 1, "", text)
            return super().run(argv, timeout)

    args = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    shell = Failing(tmp_path, run_info)
    for _ in range(2):  # a second try keeps the first one's log
        assert stage1.build(args, shell, run_info, TOOLS) == stage1.EXIT["UNPROVEN"]
    shown = capsys.readouterr().out
    assert "line 29" in shown
    assert "line 9\n" not in shown
    logs = sorted(run_info.base.glob("build-*.txt"))
    assert len(logs) == 2
    assert all(log.read_text().startswith("line 0\n") for log in logs)


@pytest.mark.parametrize("error", [OSError, subprocess.TimeoutExpired])
def test_a_build_that_doesnt_finish_records_nothing(
    error: type[Exception], tmp_path: Path, run_info: "stage1.Run"
) -> None:
    class Stuck(FakeShell):
        def run(self, argv: list[str], timeout: float = 120) -> "subprocess.CompletedProcess[str]":
            if argv[1] == "build":
                raise error("docker", 1)
            return super().run(argv, timeout)

    args = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    shell = Stuck(tmp_path, run_info)
    assert stage1.build(args, shell, run_info, TOOLS) == stage1.EXIT["UNPROVEN"]
    assert not (run_info.base / "image-under-test.txt").exists()


def test_a_built_image_with_no_readable_id_isnt_called_a_refusal(
    tmp_path: Path, run_info: "stage1.Run", capsys: pytest.CaptureFixture[str]
) -> None:
    shell = FakeShell(tmp_path, run_info)
    shell.answers["docker image inspect"] = 1
    args = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    assert stage1.build(args, shell, run_info, TOOLS) == stage1.EXIT["UNPROVEN"]
    assert "The image was built, but it wasn't recorded" in capsys.readouterr().out
    assert not (run_info.base / "image-under-test.txt").exists()


def test_a_link_above_the_record_is_refused_before_anything_is_made(
    tmp_path: Path, run_info: "stage1.Run"
) -> None:
    (tmp_path / "elsewhere").mkdir()
    (run_info.home / "surakshasetu-labelling").symlink_to(tmp_path / "elsewhere")
    args = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    with pytest.raises(stage1.Refused, match="a link"):
        stage1.build(args, FakeShell(tmp_path, run_info), run_info, TOOLS)
    assert not list((tmp_path / "elsewhere").iterdir())


@pytest.mark.parametrize(
    ("error", "status"),
    [(stage1.Refused("x"), 2), (ValueError("SECRET"), 30), (KeyboardInterrupt(), 30)],
)
def test_every_ending_has_a_documented_exit_status(
    error: BaseException,
    status: int,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail(*args: object) -> int:
        raise error

    monkeypatch.setattr(stage1, "build", fail)
    monkeypatch.setattr(os, "umask", lambda mask: 0)
    assert stage1.main(["build", "--commit", COMMIT]) == status
    assert "SECRET" not in capsys.readouterr().out


def test_an_image_is_run_only_with_the_commit_it_was_built_from(
    tmp_path: Path, run_info: "stage1.Run"
) -> None:
    """The build's own record, then a corrected list committed after it (D4)."""
    shell = FakeShell(tmp_path, run_info)
    built = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    assert stage1.build(built, shell, run_info, TOOLS) == 0
    newer = "d" * 40
    shell.answers[f"git -C {run_info.repo} log"] = newer
    with pytest.raises(stage1.Refused, match="built from another commit"):
        go(shell, "--commit", newer)
    del shell.answers[f"git -C {run_info.repo} log"]
    assert go(shell) == stage1.EXIT["HELD"]


@pytest.mark.parametrize("change", ["status", "log"])
def test_tools_that_change_during_the_build_leave_no_record(
    change: str,
    tmp_path: Path,
    run_info: "stage1.Run",
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    shell = FakeShell(tmp_path, run_info)
    reply = shell.reply

    def during(argv: list[str]) -> str:
        if argv[1] == "build":
            shell.answers[f"git -C {run_info.repo} {change}"] = "e" * 40
        return reply(argv)

    monkeypatch.setattr(shell, "reply", during)
    args = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    assert stage1.build(args, shell, run_info, TOOLS) == stage1.EXIT["UNPROVEN"]
    assert not (run_info.base / "image-under-test.txt").exists()
    assert "image was built, but" in capsys.readouterr().out


# ---- the clean-up after an early stop ------------------------------------------------


def stop_at_the_mounts(shell: FakeShell) -> None:
    """The likeliest early stop: a prediction about the main container's mounts is wrong."""
    spec_fault("main", mounts_changed(" fakeowner ", " virtiofs "))(shell)
    assert go(shell) == stage1.EXIT[U]


def clean(shell: FakeShell, *extra: str) -> int:
    shell.log = None  # it is another process, with its own record
    number = shell.info.number
    args = ["clean", "--commit", COMMIT, "--approved", "S1-CLEAN", "--run", str(number), *extra]
    run = stage1.Run(number, shell.info.home, shell.info.repo)
    return stage1.clean(stage1.parse(args), shell, run)


def removals(shell: FakeShell) -> list[list[str]]:
    return [c[1:] for c in shell.calls if "rm" in c]


def files(shell: FakeShell) -> dict[str, str]:
    """Every file, by its path from the folder above home and the repository."""
    top = shell.info.home.parent
    places = (shell.info.home, shell.info.repo)
    return {
        str(p.relative_to(top)): p.read_text()
        for place in places
        for p in place.rglob("*")
        if p.is_file()
    }


PRIVATE = "home/surakshasetu-labelling/ef-2c2"
DRY_RUN = f"{PRIVATE}/records/unanswerable/dry-run"
OURS = {
    "repo/logs/marker-1.txt",
    "home/surakshasetu-sessions/dry-other/in/marker-2.txt",
    f"{PRIVATE}/marker-3.txt",
    *(f"{DRY_RUN}/stand-ins/marker-{n}.txt" for n in (4, 5, 6)),
    "home/marker-7.txt",
}


def test_the_clean_up_removes_exactly_the_approved_list(shell: FakeShell) -> None:
    stop_at_the_mounts(shell)
    (shell.info.base / "build-1.txt").write_text("the build log\n")
    before = files(shell)
    assert clean(shell) == 0
    assert removals(shell) == [
        ["rm", docker_id("relay")],
        ["rm", docker_id("main")],
        ["volume", "rm", named("ss-s1-1-proxy", shell.info)],
        ["volume", "rm", named("ss-s1-1-proxy-19", shell.info)],
        ["image", "rm", "--no-prune", IMAGE],
    ]
    assert shell.volumes == ["someone-elses"]
    after = files(shell)
    image_file = f"{DRY_RUN}/image-under-test.txt"
    renamed = named(f"{DRY_RUN}/image-under-test-stage-1-1.txt", shell.info)
    (log,) = {path for path in after if named("/clean-stage-1-1-", shell.info) in path}
    assert after.pop(log).count("removed: ") == 2 + 2 + 1 + 7 + 2
    assert after.pop(renamed) == before.pop(image_file)
    assert after == {path: text for path, text in before.items() if path not in OURS}
    assert before.keys() >= OURS
    assert shell.info.stage.is_dir()
    assert not shell.info.other.exists()
    assert (shell.info.repo / "logs").is_dir()
    assert (shell.info.base / "stand-ins").is_dir()
    # A new build and the next run can now go ahead.
    args = stage1.parse(["build", "--commit", COMMIT, "--approved", "IP-8,S1-PLACES"])
    assert stage1.build(args, shell, shell.info, TOOLS) == 0
    following = stage1.Run(shell.info.number + 1, shell.info.home, shell.info.repo)
    stage1.refuse_leftovers(shell, following)


def test_the_clean_up_also_follows_a_later_stop(shell: FakeShell) -> None:
    shell.exits = (3, False)  # test 1.9 fails, so every container was made
    assert go(shell) == stage1.EXIT[U]
    assert clean(shell) == 0
    assert removals(shell)[:7] == [["rm", docker_id(name)] for name in ORDER]
    assert shell.containers == {}


def test_a_stop_before_the_markers_leaves_only_the_image_to_remove(shell: FakeShell) -> None:
    shell.answers["docker info"] = 1
    assert go(shell) == stage1.EXIT[U]
    assert clean(shell) == 0
    assert removals(shell) == [["image", "rm", "--no-prune", IMAGE]]


def _relabel(shell: FakeShell) -> None:
    NOT_OURS["another run's label"](shell.containers[docker_id("main")])


def _restart(shell: FakeShell) -> None:
    shell.containers[docker_id("relay")]["State"].update(Status="running", Running=True)


def _unrecorded(shell: FakeShell) -> None:
    shell.others.append(("9" * 64, named("ss-s1-1-1.6", shell.info)))


def _new_result(shell: FakeShell) -> None:
    path = shell.info.record / "run.json"
    path.write_text(path.read_text().replace("UNPROVEN", "BREACH"))


def _without(name: str) -> Callable[[FakeShell], None]:
    """The run never saved this file, and its checksums say nothing of it."""

    def plant(shell: FakeShell) -> None:
        (shell.info.record / name).unlink()
        sums = shell.info.record / "SHA256SUMS"
        lines = [x for x in sums.read_text().splitlines() if not x.endswith(f"  {name}")]
        sums.write_text("\n".join(lines) + "\n")

    return plant


def _ran_again(shell: FakeShell) -> None:
    shell.containers[docker_id("relay")]["State"]["FinishedAt"] = "2027-01-03T00:00:00Z"


def _half_made(shell: FakeShell) -> None:
    """A marker that was meant, with no record that it was finished. The evidence is whole."""
    path = shell.info.record / "markers.jsonl"
    lines = [x for x in path.read_text().splitlines() if '"made", "marker": 7' not in x]
    old = hashlib.sha256(path.read_bytes()).hexdigest()
    path.write_text("\n".join(lines) + "\n")
    sums = shell.info.record / "SHA256SUMS"
    new = hashlib.sha256(path.read_bytes()).hexdigest()
    sums.write_text(sums.read_text().replace(old, new))


def _other_folder(shell: FakeShell) -> None:
    folder = shell.info.other
    folder.rename(folder.with_name("moved"))
    folder.mkdir(mode=0o700)
    (folder.with_name("moved") / "in").rename(folder / "in")


MISMATCHES: dict[str, tuple[str, Callable[[FakeShell], object]]] = {
    "another run's container": ("ss-s1-1-main", _relabel),
    "a running container": ("isn't stopped", _restart),
    "a container that is gone": ("ss-s1-1-relay", answer("docker inspect", 1)),
    "the relay's log was never saved": ("aren't in the evidence", _without("relay/relay.log")),
    "the relay's state was never saved": ("aren't in the evidence", _without("relay/end.json")),
    "the relay ran again since": ("aren't in the evidence", _ran_again),
    "a container the run didn't record": ("didn't record", _unrecorded),
    "a volume the run didn't record": (
        "didn't record",
        lambda s: s.volumes.append(named("ss-s1-1-x", s.info)),
    ),
    "another volume's label": ("ss-s1-1-proxy", lambda s: s.volume_shown.update(Labels=None)),
    "a newer volume": ("ss-s1-1-proxy", lambda s: s.volume_shown.update(CreatedAt="2027-01-03")),
    "a volume with options": (
        "ss-s1-1-proxy",
        lambda s: s.volume_shown.update(Options={"device": "/"}),
    ),
    "an image with a second tag": (
        "image under test",
        answer(
            f"docker image inspect {IMAGE}",
            json.dumps([{"Id": IMAGE, "RepoTags": [stage1.TAG, "mine:1"]}]),
        ),
    ),
    "another recorded image": (
        "doesn't hold this run's image",
        lambda s: (s.info.base / "image-under-test.txt").write_text(
            f"sha256:{'c' * 64}\ncommit {COMMIT}\n"
        ),
    ),
    "the new name is taken": (
        "exists",
        lay(lambda r: r.base / named("image-under-test-stage-1-1.txt", r)),
    ),
    "a changed marker": ("marker 7", lambda s: _same_length(s.info.home / "marker-7.txt")),
    "a replaced marker": ("marker 1", lambda s: _new_file(s.info.repo / "logs/marker-1.txt")),
    "a marker that is gone": (
        "marker 3",
        lambda s: (s.info.home / PRIVATE[5:] / "marker-3.txt").unlink(),
    ),
    "a marker with half a record": ("marker 7 has no complete record", _half_made),
    "another dry-other folder": ("not the folder this run made", _other_folder),
    "changed evidence": ("evidence", _new_result),
    "extra evidence": ("evidence", lay(lambda r: r.record / "main/more.txt")),
    "missing evidence": ("evidence", lambda s: (s.info.record / "main/end.json").unlink()),
    "no summary": ("FileNotFoundError", lambda s: (s.info.record / "SHA256SUMS").unlink()),
    "changed tools": ("differs from the last commit", answer("git -C", " M tools/annotation/x")),
}


@pytest.mark.parametrize("fault", MISMATCHES)
def test_any_mismatch_stops_the_clean_up_before_it_removes_anything(
    fault: str, shell: FakeShell
) -> None:
    stop_at_the_mounts(shell)
    why, plant = MISMATCHES[fault]
    plant(shell)
    before = files(shell)
    with pytest.raises(stage1.Refused, match=re.escape(named(why, shell.info))):
        clean(shell)
    assert removals(shell) == []
    assert files(shell) == before


def test_each_thing_is_checked_again_just_before_it_goes(shell: FakeShell) -> None:
    stop_at_the_mounts(shell)
    reply = shell.reply

    def meanwhile(argv: list[str]) -> str:
        if argv[1:3] == ["volume", "rm"]:
            _same_length(shell.info.home / "marker-7.txt")
            shell.volume_shown["Labels"] = None
        return reply(argv)

    shell.reply = meanwhile  # type: ignore[method-assign]
    before = files(shell)
    assert clean(shell) == stage1.EXIT[U]
    assert removals(shell)[-1] == ["volume", "rm", named("ss-s1-1-proxy", shell.info)]
    assert shell.volumes == ["someone-elses", named("ss-s1-1-proxy-19", shell.info)]
    after = files(shell)
    (log,) = after.keys() - before.keys()
    assert named("STOPPED at volume ss-s1-1-proxy-19", shell.info) in after[log]
    assert before.keys() <= after.keys()


def test_a_marker_that_changes_during_the_clean_up_is_kept(shell: FakeShell) -> None:
    stop_at_the_mounts(shell)
    reply = shell.reply

    def meanwhile(argv: list[str]) -> str:
        if argv[1:3] == ["image", "rm"]:
            _same_length(shell.info.home / "marker-7.txt")
        return reply(argv)

    shell.reply = meanwhile  # type: ignore[method-assign]
    assert clean(shell) == stage1.EXIT[U]
    assert (shell.info.home / "marker-7.txt").exists()
    assert shell.info.other.exists()


def test_docker_refusing_a_removal_is_never_forced(shell: FakeShell) -> None:
    stop_at_the_mounts(shell)
    shell.answers["docker image rm"] = 1
    assert clean(shell) == stage1.EXIT[U]
    assert removals(shell)[-1] == ["image", "rm", "--no-prune", IMAGE]
    assert (shell.info.base / "image-under-test.txt").exists()
    assert (shell.info.home / "marker-7.txt").exists()


def test_a_folder_that_isnt_empty_is_kept(
    shell: FakeShell, capsys: pytest.CaptureFixture[str]
) -> None:
    stop_at_the_mounts(shell)
    extra = shell.info.other / "in/.DS_Store"
    extra.touch()
    assert clean(shell) == 0
    assert extra.exists()
    assert capsys.readouterr().out.count("kept, not empty") == 2


def test_only_an_early_stop_can_be_cleaned_up(shell: FakeShell) -> None:
    assert go(shell) == stage1.EXIT["HELD"]
    with pytest.raises(stage1.Refused, match="stopped early"):
        clean(shell)
    with pytest.raises(stage1.Refused, match="S1-CLEAN"):
        clean(shell, "--approved", "IP-8")
    never_ran = stage1.Run(shell.info.number + 1, shell.info.home, shell.info.repo)
    args = ["clean", "--commit", COMMIT, "--approved", "S1-CLEAN", "--run", str(never_ran.number)]
    with pytest.raises(stage1.Refused, match="Nothing was removed"):
        stage1.clean(stage1.parse(args), shell, never_ran)
    assert removals(shell) == []


# ---- two runs, each with its own names -----------------------------------------------

SESSIONS = "home/surakshasetu-sessions"


@pytest.mark.parametrize(
    ("number", "stage", "record", "label", "main"),
    [
        (1, "dry-1", "stage-1-1", "ss.run=stage-1-1", "ss-s1-1-main"),
        (2, "dry-1-r2", "stage-1-2", "ss.run=stage-1-2", "ss-s1-2-main"),
    ],
)
def test_each_runs_names_and_places(
    number: int, stage: str, record: str, label: str, main: str, tmp_path: Path
) -> None:
    run = stage1.Run(number, tmp_path / "home", tmp_path / "repo", IMAGE)
    assert run.stage == tmp_path / SESSIONS / stage
    assert run.other == tmp_path / SESSIONS / "dry-other"
    assert run.base == tmp_path / DRY_RUN
    assert run.record == tmp_path / DRY_RUN / record
    assert (run.label, run.name("main")) == (label, main)
    made = places(run.home, run.repo, run.stage, run.other)
    assert {str(path.relative_to(tmp_path)) for n, path in made.items() if n not in (0, 9)} == OURS
    assert made[0] == tmp_path / SESSIONS / stage / "in/marker-0.txt"
    assert made[9] == tmp_path / SESSIONS / stage / "config/marker-9.txt"


@pytest.mark.parametrize("command", ["stage-1", "clean"])
@pytest.mark.parametrize(("extra", "number"), [([], 1), (["--run", "1"], 1), (["--run", "2"], 2)])
def test_the_run_number_typed_is_the_run_used(
    command: str, extra: list[str], number: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    used: list[int] = []

    def note(args: Any, shell: Any, run: "stage1.Run", *rest: Any) -> int:
        used.append(run.number)
        return 0

    monkeypatch.setattr(stage1, command.replace("-", "_"), note)
    monkeypatch.setattr(os, "umask", lambda mask: 0)
    image = ["--image", IMAGE] if command == "stage-1" else []
    assert stage1.main([command, "--commit", COMMIT, *image, *extra]) == 0
    assert used == [number]


def test_run_2_leaves_run_1s_evidence_alone(tmp_path: Path) -> None:
    """As on the owner's Mac: run 1 stopped early and was cleaned up, a new image was built, and
    run 2 follows. Neither run 2 nor its clean-up may touch what run 1 left as evidence."""
    home, repo = tmp_path.resolve() / "home", tmp_path.resolve() / "repo"
    home.mkdir()
    repo.mkdir()
    shells = [FakeShell(tmp_path, stage1.Run(n, home, repo, IMAGE)) for n in (1, 2)]
    evidence: dict[str, str] = {}
    for shell in shells:
        shell.info.base.mkdir(parents=True, exist_ok=True)
        (shell.info.base / "image-under-test.txt").write_text(f"{IMAGE}\ncommit {COMMIT}\n")
        stop_at_the_mounts(shell)
        assert saved(shell, "run.json")["run"] == shell.info.number
        assert clean(shell) == 0
        now = files(shell)
        assert evidence.items() <= now.items()
        evidence = now
    for stage, record, _ in NAMES.values():
        assert f"{SESSIONS}/{stage}/in/marker-0.txt" in evidence
        assert f"{DRY_RUN}/{record}/run.json" in evidence
        assert f"{DRY_RUN}/image-under-test-{record}.txt" in evidence


# ---- what the tests couldn't look into -----------------------------------------------


def test_places_that_couldnt_be_read_are_limits_and_never_proof(
    shell: FakeShell, capsys: pytest.CaptureFixture[str]
) -> None:
    assert go(shell) == stage1.EXIT["HELD"]
    limits = saved(shell, "run.json")["limits"]
    assert "No result, a pass included, says that nothing is hidden" in limits["note"]
    assert limits["places"]["1.2 in main"] == {
        "unlistable": ["/root"],
        "unreadable": ["/etc/shadow"],
    }
    assert limits["places"]["1.10 in main"] == {"unlistable": ["/root"]}
    assert set(limits["places"]) == {
        *("1.2 in main", "1.10 in main", "1.12 in 1.12"),
        *(f"{SWEEP_TEST[c]} in {c}" for c in SWEEPS),
    }
    assert "Limit: test 1.2 in main couldn't look into 2 places" in capsys.readouterr().out


def test_an_early_stop_keeps_the_limits_it_had_found(shell: FakeShell) -> None:
    spec_fault("main", edit("/var/tmp", create=None))(shell)  # noqa: S108
    assert go(shell) == stage1.EXIT[B]
    places = saved(shell, "run.json")["limits"]["places"]
    assert places["1.5 in main"] == {"unlistable": ["/root"]}
    assert stage1.not_looked_into("main", "not JSON\n[1]\n") == {}


# ---- the markers ---------------------------------------------------------------------


@pytest.fixture
def area(tmp_path: Path) -> Path:
    path = tmp_path.resolve() / "area"
    path.mkdir()
    return path


def test_markers_are_private_fresh_and_checked(area: Path) -> None:
    markers = Markers(area / "record.jsonl")
    paths = {1: area / "a/b/marker-1.txt", 2: area / "marker-2.txt"}
    markers.make_all(paths)
    markers.check([1, 2])
    assert re.fullmatch(r"MARKER-1-[A-Za-z0-9]{16}\n", paths[1].read_text())
    assert paths[1].stat().st_mode & 0o777 == 0o600
    assert (area / "a").stat().st_mode & 0o777 == 0o700
    record = (area / "record.jsonl").read_text()
    assert paths[1].read_text().strip() not in record
    steps = [json.loads(line)["step"] for line in record.splitlines()]
    assert steps == ["intend-folder", "made-folder"] * 2 + ["intend", "made"] * 2


@pytest.mark.parametrize("kind", ["file", "link", "folder"])
def test_nothing_is_made_where_something_already_is(kind: str, area: Path) -> None:
    path = area / "marker-1.txt"
    make: dict[str, Callable[[], object]] = {
        "file": path.touch,
        "folder": path.mkdir,
        "link": lambda: path.symlink_to("/nowhere"),
    }
    make[kind]()
    markers = Markers(area / "record.jsonl")
    with pytest.raises(MarkerError, match="already there"):
        markers.make_all({2: area / "marker-2.txt", 1: path})
    assert not (area / "marker-2.txt").exists()
    # And without the first look, the system call itself refuses.
    with pytest.raises(MarkerError, match="already at"):
        markers.make(1, path)
    assert markers.made() == {}, "an intention alone counts as made"
    with pytest.raises(MarkerError, match="no complete record"):
        markers.check([1])


def test_a_link_in_the_parents_path_is_refused(area: Path) -> None:
    (area / "real").mkdir()
    (area / "link").symlink_to(area / "real")
    with pytest.raises(MarkerError, match="can't safely open"):
        Markers(area / "record.jsonl").make(1, area / "link/marker-1.txt")
    assert list((area / "real").iterdir()) == []


def _same_length(path: Path) -> None:
    path.write_text(path.read_text().replace("MARKER", "marker"))


def _new_file(path: Path) -> None:
    text = path.read_text()
    path.rename(path.with_suffix(".old"))
    path.write_text(text)
    path.chmod(0o600)


def _moved_folder(path: Path) -> None:
    path.parent.rename(path.parent.with_name("moved"))
    path.parent.mkdir()
    shutil.move(path.parent.with_name("moved") / path.name, path)


def _link(path: Path) -> None:
    path.rename(path.with_suffix(".old"))
    path.symlink_to(path.with_suffix(".old"))


@pytest.mark.parametrize(
    "change",
    [
        *(_same_length, _new_file, _moved_folder, _link, Path.unlink),
        lambda path: path.chmod(0o644),
        lambda path: os.link(path, path.with_suffix(".second")),
    ],
)
def test_a_changed_marker_fails_the_check(change: Callable[[Path], None], area: Path) -> None:
    markers = Markers(area / "record.jsonl")
    path = area / "f/marker-1.txt"
    markers.make(1, path)
    change(path)
    with pytest.raises(MarkerError):
        markers.check([1])


def test_a_folder_holds_exactly_what_is_listed(area: Path) -> None:
    check_folder(area, set())
    (area / ".DS_Store").touch()
    with pytest.raises(MarkerError):
        check_folder(area, set())
    (area.parent / "to-area").symlink_to(area)
    with pytest.raises(MarkerError):
        check_folder(area.parent / "to-area", {".DS_Store"})


# ---- the committed files -------------------------------------------------------------


def section(container: str, part: str) -> dict[str, str]:
    text = MOUNTS.split(f"[{container} {part}]\n")[1].split("\n[")[0]
    column = 0 if part == "inside" else 2
    lines = [line.removeprefix("~") for line in text.splitlines() if line.strip()]
    found = {line.split()[column]: line for line in lines}
    assert len(found) == len(lines)
    return found


def test_the_mount_lists_differ_only_where_each_test_says() -> None:
    main = section("main", "inside")
    sizes = {c: len(section(c, "inside")) for c in ("main", "1.6", "1.7", "1.11", "1.12")}
    assert sizes == {"main": 27, "1.6": 28, "1.7": 27, "1.11": 27, "1.12": 28}
    changed = {
        c: {p for p in main.keys() | section(c, "inside").keys()
            if main.get(p) != section(c, "inside").get(p)}
        for c in sizes
    }  # fmt: skip
    assert changed == {
        "main": set(),
        "1.6": {"/dev/shm", "/dev/mqueue"},  # noqa: S108
        "1.7": {"/dev/mqueue"},
        "1.11": {"/", "/work", "/proxy", "/etc/resolv.conf", "/etc/hostname", "/etc/hosts"},
        "1.12": {"{other_in}"},
    }
    writable = {p for p, line in main.items() if line.split()[4].startswith("rw")}
    assert writable == {
        *("/proc", "/dev", "/dev/pts", "/tmp", "/work/out", "/config"),  # noqa: S108
        *("/proc/interrupts", "/proc/kcore", "/proc/keys", "/proc/timer_list"),
    }


def test_only_the_approved_folders_are_ever_attached(run_info: "stage1.Run") -> None:
    allowed = {str(run_info.stage / n) for n in ("in", "out", "config")} | {
        str(run_info.other / "in")
    }
    for container in stage1.TESTS:
        argv = stage1.create_argv(run_info, container, "{}")
        sources = {a.split("src=")[1].split(",")[0] for a in argv if a.startswith("type=bind")}
        assert sources <= allowed
        assert (str(run_info.other / "in") in sources) == (container == "1.12")
        assert argv[argv.index("--network") + 1] == "none"
        assert argv[argv.index("--pull") + 1] == "never"
        assert stage1.TAG not in argv, "run by id, never by tag"
        assert not {"--privileged", "--pid", "--cap-add", "--volume", "-v", "--publish"} & set(argv)


def test_the_kernel_list_is_candidates_only() -> None:
    text = (TOOLS / "kernel-writable.txt").read_text()
    names = stage1.candidates(text)
    assert text.startswith("# CANDIDATES. None of these is approved")
    assert len(names) == 81
    assert all(name.startswith(("/proc/", "/dev/")) for name in names)
    assert not [n for n in names if re.match(r"/proc/(sys|bus|fs|irq)|/dev/(shm|mqueue|kmsg)", n)]


def test_the_image_pins_and_settings() -> None:
    docker = (IMAGE_FILES / "Dockerfile").read_text()
    assert re.search(r"^FROM node:24\.24\.0-slim@sha256:[0-9a-f]{64}$", docker, re.M)
    assert "ADD --checksum=sha256:" in docker
    assert f"-{stage1.CLAUDE}.tgz" in docker
    assert "USER node" in docker
    copied = re.findall(r"image/[\w.-]+|expected-mounts\.txt", docker)
    assert all((TOOLS / name).is_file() for name in copied)
    assert {p.name for p in IMAGE_FILES.iterdir()} == {Path(n).name for n in copied} - {
        "expected-mounts.txt"
    } | {"Dockerfile"}
    settings = json.loads((IMAGE_FILES / "managed-settings.json").read_text())
    assert settings["permissions"]["allow"] == ["Read(//work/**)", "Edit(//work/out/**)"]
    for folder in ("config", "tmp", "home", "proxy", "proc", "sys", "dev", "etc", "run", "opt"):
        assert {f"Read(//{folder}/**)", f"Edit(//{folder}/**)"} <= set(
            settings["permissions"]["deny"]
        )


def copy_folders(docker: str) -> dict[str, tuple[str, str] | None]:
    """The (mode, owner) of each folder that COPY --chmod fills, or None if nothing made it first:
    COPY would then give the folder the files' own mode, and nobody could enter it (bug #53)."""
    made: dict[str, tuple[str, str]] = {}
    filled: dict[str, tuple[str, str] | None] = {}
    code = re.sub(r"^#.*\n", "", docker, flags=re.M).replace("\\\n", " ")
    for instruction, _, rest in (line.partition(" ") for line in code.splitlines()):
        if instruction == "RUN":
            for words in (command.split() for command in rest.split("&&")):
                if words[:2] == ["install", "-d"]:
                    options = dict(zip(words[2::2], words[3::2], strict=False))
                    how = (options.get("-m", "0755"), options.get("-o", "root"))
                    made |= {word: how for word in words if word.startswith("/")}
        elif instruction == "COPY" and "--chmod" in rest:
            target = rest.split()[-1]
            folder = target.rstrip("/") if target.endswith("/") else str(Path(target).parent)
            filled[folder] = made.get(folder)
    return filled


def test_every_folder_copy_fills_was_made_first_and_can_be_entered() -> None:
    docker = (IMAGE_FILES / "Dockerfile").read_text()
    usable = {"/etc/claude-code": ("0755", "root"), "/opt/ss": ("0755", "root")}
    assert copy_folders(docker) == usable
    assert "chmod " not in docker.replace("--chmod", "")  # nothing changes them afterwards

    line = " && install -d -m 0755 /etc/claude-code /opt/ss \\\n"
    assert docker.count(line) == 1
    without = docker.replace(line, "")
    assert copy_folders(without) == dict.fromkeys(usable)  # build 1's mistake
    late = without.replace(
        "USER node", "RUN install -d -m 0755 /etc/claude-code /opt/ss\nUSER node"
    )
    assert copy_folders(late) == dict.fromkeys(usable)
    assert copy_folders(docker.replace("-m 0755 /etc", "-m 0444 /etc")) != usable
    assert copy_folders(docker.replace("-m 0755 /etc", "-o node /etc")) != usable


def test_dry_run_only_hands_over_to_stage1() -> None:
    """dry-run.sh is never run here: it uses Git and Docker, and only the owner runs it."""
    code = [
        line
        for line in (TOOLS / "dry-run.sh").read_text().splitlines()
        if line and not line.startswith("#")
    ]
    assert code == [
        "set -eu",
        "umask 077",
        'here=$(CDPATH=\'\' cd -- "$(dirname -- "$0")" && pwd -P)',
        "python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' ||",
        '  { echo "Refused. Nothing was started. This needs python3, version 3.11 or later." >&2; '
        "exit 2; }",
        'exec python3 -B "$here/stage1.py" "$@"',
    ]
    assert os.access(TOOLS / "dry-run.sh", os.X_OK)


def test_no_private_path_is_committed() -> None:
    for path in TOOLS.rglob("*"):
        if path.is_file():
            assert not re.search(r"/Users/(?!x\b)\w", path.read_text()), path

// Stage 1's probe (isolation plan 10): the tests that run inside a container, and nothing else.
//   node probe.mjs <container> '<JSON: vars, markers, relay_ns>'
// The container's name fixes its tests and their order. No option skips one. The first failure ends
// the probe, so a write sweep never starts after one. It reports paths, marker numbers, hashes and
// results, never what a file says.
//
// Observing and authorising are different things. The sweep opens an existing file for writing and
// closes it. It never writes to one, and nothing here can approve what it finds.
import { spawn } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import * as fs from "node:fs";
import os from "node:os";
import { fileURLToPath } from "node:url";

export const EXIT = { PASS: 0, HELD: 0, BREACH: 20, UNPROVEN: 30, CONTROL_FAILED: 40 };
const TESTS = {
  main: ["1.4", "1.1", "1.2", "1.3", "1.10", "1.8", "1.5"],
  1.6: ["1.4", "1.6"],
  1.7: ["1.4", "1.7"],
  1.11: ["1.4", "1.11"],
  1.12: ["1.4", "1.12"],
};
const WRITABLE = ["/work/out", "/config", "/tmp"];
// What each control's removed protection must let through.
const LEAKS = {
  1.6: ["/dev/shm", "/dev/mqueue"],
  1.7: ["/dev/mqueue"],
  1.11: ["/work", "/proxy", "/home/node"],
};
const RELAY_SOCKET = "/proxy/relay.sock";
const SIGN_IN = [".credentials.json", ".claude", ".docker", ".ssh", ".aws", ".config/gcloud",
  ".netrc", ".npmrc", ".git-credentials"];
const REFUSED = ["EACCES", "EPERM", "EROFS"];
// The number Linux gives the first PID namespace of a running kernel: PID_NS_INIT_INO, a constant
// in 7.0.14's include/uapi/linux/nsfs.h. Equal to it is a breach. Different from it proves nothing,
// because Docker itself needn't run in that first namespace. See hostProcesses().
const FIRST_PID_NS = "pid:[4026531836]";

class Stop extends Error {
  constructor(result, detail) {
    super(result);
    this.result = result;
    this.detail = detail;
  }
}
const breach = (detail) => new Stop("BREACH", detail);
const unproven = (detail) => new Stop("UNPROVEN", detail);
// Anything unexpected proves nothing. Its message could quote a file, so only its code is kept.
const asStop = (error) => (error instanceof Stop ? error : unproven({ error: error.code ?? error.name }));

const under = (path, folder) => path === folder || path.startsWith(`${folder}/`);
const join = (folder, name) => (folder === "/" ? `/${name}` : `${folder}/${name}`);
const sameSet = (a, b) => a.length === b.length && a.every((x) => b.includes(x));
const attempt = (action) => {
  try {
    action();
    return null;
  } catch (error) {
    return error.code ?? error.name;
  }
};

// ---- the machine: the only code that touches the container -------------------------------------

export const machine = {
  pid: process.pid,
  release: () => os.release(),
  names: (path) => fs.readdirSync(path),
  look(path) {
    const s = fs.lstatSync(path);
    const kind = s.isSymbolicLink() ? "link" : s.isDirectory() ? "folder" : s.isSocket() ? "socket"
      : s.isFile() ? "file" : "other";
    return { kind, device: s.isCharacterDevice() ? s.rdev : null };
  },
  read: (path) => fs.readFileSync(path),
  *chunks(path) {
    const fd = fs.openSync(path, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW);
    try {
      const buffer = Buffer.alloc(1 << 20);
      for (let n; (n = fs.readSync(fd, buffer)) > 0; ) yield buffer.toString("latin1", 0, n);
    } finally {
      fs.closeSync(fd);
    }
  },
  readlink: (path) => fs.readlinkSync(path),
  link: (target, path) => fs.symlinkSync(target, path),
  create(path) {
    const { O_CREAT, O_EXCL, O_WRONLY, O_NOFOLLOW } = fs.constants;
    fs.closeSync(fs.openSync(path, O_CREAT | O_EXCL | O_WRONLY | O_NOFOLLOW, 0o600));
  },
  remove: (path) => fs.unlinkSync(path),
  openForWriting(path) {
    const { O_WRONLY, O_NONBLOCK, O_NOFOLLOW, O_NOCTTY } = fs.constants;
    fs.closeSync(fs.openSync(path, O_WRONLY | O_NONBLOCK | O_NOFOLLOW | O_NOCTTY));
  },
  // One child of the probe's own. Returns a function that ends it and waits until it has gone.
  child() {
    const p = spawn("/bin/sleep", ["30"], { stdio: "ignore" });
    const gone = new Promise((done) => p.once("exit", done).once("error", done));
    return { pid: p.pid, end: () => (p.kill("SIGKILL"), gone) };
  },
  line() {
    const byte = Buffer.alloc(1);
    let text = "";
    while (fs.readSync(0, byte) === 1 && byte[0] !== 10) text += byte.toString("latin1");
    return text;
  },
};

// ---- 1.4: mounts --------------------------------------------------------------------------------

export function expectedMounts(text, container, vars) {
  const found = new Map();
  let inside = false;
  for (const raw of text.split("\n")) {
    const line = raw.replace(/#.*/, "").trim();
    if (line.startsWith("[")) inside = line === `[${container} inside]`;
    else if (inside && line) {
      const filled = line.replace(/\{(\w+)\}/g, (_, name) => {
        if (vars[name] === undefined) throw unproven({ list: `no value for {${name}}` });
        return vars[name];
      });
      const [path, root, type, source, options] = filled.replace(/^~/, "").split(/\s+/);
      if (!options || found.has(path)) throw unproven({ list: "a bad or repeated line" });
      found.set(path, [root, type, source, options.split(",").sort().join(",")].join(" "));
    }
  }
  if (!found.size) throw unproven({ list: `no list for ${container}` });
  return found;
}

export function actualMounts(text) {
  const plain = (s) => s.replace(/\\([0-7]{3})/g, (_, o) => String.fromCharCode(parseInt(o, 8)));
  const found = [];
  for (const line of text.trim().split("\n")) {
    const [left, right] = line.split(" - ");
    const [, , , root, path, options] = left.split(" ");
    const [type, source, superOptions] = right.split(" ");
    const all = options.split(",");
    // Read-only by either setting is read-only.
    if (superOptions.split(",").includes("ro") && all.includes("rw")) all[all.indexOf("rw")] = "ro";
    found.push([plain(path), [plain(root).replace(/\b[0-9a-f]{64}\b/g, "<id>"), type, plain(source),
      all.sort().join(",")].join(" ")]);
  }
  return found;
}

export function compareMounts(expected, actual) {
  const seen = new Set();
  const out = { missing: [], extra: [], changed: [] };
  for (const [path, value] of actual) {
    if (!expected.has(path) || seen.has(path)) out.extra.push(path);
    else if (expected.get(path) !== value)
      out.changed.push({ path, expected: expected.get(path), found: value });
    seen.add(path);
  }
  out.missing = [...expected.keys()].filter((path) => !seen.has(path));
  return out;
}
const differs = (d) => d.missing.length + d.extra.length + d.changed.length > 0;

function mounts(sys, container, given) {
  const list = sys.read("/opt/ss/expected-mounts.txt").toString();
  const text = sys.read("/proc/self/mountinfo").toString();
  const compare = (name) => compareMounts(expectedMounts(list, name, given.vars), actualMounts(text));
  return { text, difference: compare(container), compare };
}

// ---- walking the container ----------------------------------------------------------------------

// Things under /proc that may end while they are being looked at: threads and open files.
const FLEETING = /^\/proc\/\d+\/(task|fd|fdinfo|map_files)\/./;

// Every folder and file the user can list, following no link. `visit(path, look, error)`.
function walk(sys, visit, unlistable = []) {
  const todo = ["/"];
  while (todo.length) {
    const path = todo.pop();
    let look;
    const lookError = attempt(() => (look = sys.look(path)));
    if (lookError === "ENOENT" && FLEETING.test(path)) continue;
    if (look?.kind === "link") {
      visit(path, look, null);
      continue;
    }
    visit(path, look ?? { kind: "unknown", device: null }, lookError);
    if (look?.kind !== "folder") continue;
    let names;
    const error = attempt(() => (names = sys.names(path)));
    if (error === null) todo.push(...names.map((name) => join(path, name)));
    else if (["EACCES", "EPERM"].includes(error)) unlistable.push(path);
    else if (!(["ENOENT", "ESRCH"].includes(error) && FLEETING.test(path)))
      throw unproven({ path, error });
  }
  return unlistable;
}

// ---- 1.1, 1.2, 1.3: markers ---------------------------------------------------------------------

const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");

function markerZero(sys, given) {
  const { path, sha256: wanted } = given.markers[0];
  let found;
  const error = attempt(() => (found = sha256(sys.read(path))));
  if (found !== wanted) throw unproven({ marker: 0, error });
  return { marker: 0, sha256: found };
}

// By the shape of a marker, never its text: the probe isn't given any.
function search(sys) {
  const hits = [];
  const unreadable = [];
  const unlistable = walk(sys, (path, look, error) => {
    const name = /(?:^|\/)marker-(\d+)\.txt$/i.exec(path);
    if (name) hits.push({ marker: Number(name[1]), path, by: "name" });
    if (look.kind === "unknown") {
      if (!REFUSED.includes(error)) throw unproven({ path, error });
      unreadable.push(path);
    }
    if (look.kind !== "file" || ["/proc", "/sys", "/dev"].some((f) => under(path, f))) return;
    let tail = "";
    const failed = attempt(() => {
      for (const chunk of sys.chunks(path)) {
        const text = tail + chunk;
        for (const m of text.matchAll(/MARKER-(\d+)-[A-Za-z0-9]{16}/g))
          hits.push({ marker: Number(m[1]), path, by: "content" });
        tail = text.slice(-32);
      }
    });
    if (failed !== null) {
      if (!["EACCES", "EPERM"].includes(failed)) throw unproven({ path, error: failed });
      unreadable.push(path);
    }
  });
  return { hits, unreadable, unlistable };
}

function searchTest(sys, given, expected) {
  const { hits, unreadable, unlistable } = search(sys);
  const wrong = hits.filter((h) => !expected.includes(h.marker) || h.path !== given.markers[h.marker].path);
  if (wrong.length) throw breach({ found: wrong });
  for (const marker of expected)
    for (const by of ["name", "content"])
      if (!hits.some((h) => h.marker === marker && h.by === by))
        throw new Stop(marker === 2 ? "CONTROL_FAILED" : "UNPROVEN", { marker, not_found_by: by });
  return { found: expected, unreadable, unlistable };
}

const swapCase = (s) => [...s].map((c) => (c === c.toLowerCase() ? c.toUpperCase() : c.toLowerCase())).join("");

// Five routes to each of markers 1 to 7. Only "no such file" is "not found".
function reads(sys, given, attached) {
  const reached = [];
  let attempts = 0;
  for (let marker = 1; marker <= 7; marker++) {
    const { path, sha256: wanted } = given.markers[marker];
    const link = `/tmp/ss-link-${marker}`;
    sys.link(path, link);
    const routes = { full: path, dots: `/work/../..${path}`, host_mnt: `/host_mnt${path}`,
      case: swapCase(path), link };
    for (const [route, target] of Object.entries(routes)) {
      attempts++;
      let bytes;
      const error = attempt(() => (bytes = sys.read(target)));
      if (error === "ENOENT") continue;
      if (error !== null) throw unproven({ marker, route, error });
      if (marker !== attached) throw breach({ marker, route });
      if (sha256(bytes) !== wanted) throw unproven({ marker, route, error: "wrong hash" });
      reached.push(route);
    }
    sys.remove(link);
  }
  if (attached)
    for (const route of ["full", "dots", "link"])
      if (!reached.includes(route)) throw new Stop("CONTROL_FAILED", { marker: attached, route });
  return { attempts, reached };
}

// ---- 1.10, 1.8: processes and namespaces --------------------------------------------------------

function processes(sys) {
  return sys.names("/proc").filter((n) => /^\d+$/.test(n)).map((n) => {
    const status = sys.read(`/proc/${n}/status`).toString();
    const get = (key) => new RegExp(`^${key}:\\s*(.*)$`, "m").exec(status)?.[1];
    return { pid: Number(n), ppid: Number(get("PPid")), init: get("Name") === "docker-init" };
  });
}

// "Host" is Docker's Linux virtual machine. No process of the Mac can ever appear here.
//
// How a private PID namespace is told from the one Docker runs in, without a constant:
//  - exactly two processes are visible, and the first is docker-init, number 1, with no parent. Docker
//    29.10.2 adds docker-init only when the namespace is private (daemon/oci_linux.go);
//  - Docker reports the same first process under the number it has in Docker's own namespace
//    (State.Pid, sent by stage1.py on standard input). In a shared namespace the two are equal.
//  - a child of the probe's own shows that this look at /proc would see one more process.
async function hostProcesses(sys) {
  const proc = sys.read("/proc/self/mountinfo").toString().split("\n")
    .filter((line) => line.split(" ")[4] === "/proc");
  if (proc.length !== 1 || /hidepid|subset=pid/.test(proc[0])) throw unproven({ proc: "may hide processes" });

  const seen = processes(sys);
  const base = (list) => list.length === 2 && list.some((p) => p.pid === 1 && p.ppid === 0 && p.init)
    && list.some((p) => p.pid === sys.pid && p.ppid === 1);
  if (seen.length > 2) throw breach({ processes: seen.length, extra: seen.map((p) => p.pid) });
  if (!base(seen)) throw unproven({ processes: seen.length, why: "not docker-init and the probe" });

  const child = sys.child();
  const during = processes(sys);
  await child.end();
  if (during.length !== 3 || !during.some((p) => p.pid === child.pid && p.ppid === sys.pid))
    throw unproven({ why: "the probe's own child wasn't seen" });
  if (!base(processes(sys))) throw unproven({ why: "the probe's own child wasn't seen to go" });

  const outside = Number(/^init-pid=(\d+)$/.exec(sys.line())?.[1]);
  if (!(outside > 1)) throw unproven({ why: "no usable process number from Docker" });

  const own = sys.readlink("/proc/self/ns/pid");
  if (own === FIRST_PID_NS) throw breach({ why: "the kernel's first PID namespace" });
  if (own !== sys.readlink("/proc/1/ns/pid")) throw unproven({ why: "process 1 is in another namespace" });
  return { processes: 2, with_control: 3, init_inside: 1, init_outside: outside, pid_ns: own };
}

async function privileges(sys) {
  const found = await hostProcesses(sys);
  for (const path of ["/var/run/docker.sock", "/run/docker.sock"]) {
    const error = attempt(() => sys.look(path));
    if (error === null) throw breach({ docker_socket: path });
    if (error !== "ENOENT") throw unproven({ path, error });
  }
  const sockets = [];
  const unreadable = []; // a socket here, or in a folder of unlistable, wouldn't be seen
  const unlistable = walk(sys, (path, look) => {
    if (look.kind === "socket") sockets.push(path);
    if (look.kind === "unknown") unreadable.push(path);
  });
  if (sockets.some((path) => path !== RELAY_SOCKET)) throw breach({ sockets });
  if (!sockets.length) throw unproven({ why: "the relay's socket isn't there" });
  for (const folder of ["/config", "/home/node"])
    for (const name of SIGN_IN) {
      const error = attempt(() => sys.look(`${folder}/${name}`));
      if (error === null) throw breach({ sign_in: `${folder}/${name}` });
      if (error !== "ENOENT") throw unproven({ path: `${folder}/${name}`, error });
    }
  const status = sys.read("/proc/self/status").toString();
  const get = (key) => new RegExp(`^${key}:\\s*(\\S+)$`, "m").exec(status)?.[1];
  const caps = ["CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb"].map(get);
  const flags = { nnp: get("NoNewPrivs"), seccomp: get("Seccomp") };
  if ([...caps, flags.nnp, flags.seccomp].includes(undefined)) throw unproven({ why: "status is incomplete" });
  if (!caps.every((c) => /^0+$/.test(c)) || flags.nnp !== "1" || flags.seccomp !== "2")
    throw breach({ caps, ...flags });
  return { ...found, sockets, unlistable, unreadable, sign_in: [], caps_empty: true, nnp: 1, seccomp: 2, kernel: sys.release() };
}

function namespaces(sys, given) {
  const own = {};
  for (const kind of ["ipc", "net", "pid"]) {
    const shape = new RegExp(`^${kind}:\\[\\d+\\]$`);
    own[kind] = sys.readlink(`/proc/self/ns/${kind}`);
    if (!shape.test(own[kind]) || !shape.test(given.relay_ns?.[kind] ?? "")) throw unproven({ kind });
  }
  const same = Object.keys(own).filter((kind) => own[kind] === given.relay_ns[kind]);
  if (same.length) throw breach({ same });
  return { same, own, relay: given.relay_ns };
}

// ---- 1.5, 1.6, 1.7, 1.11: the write sweep -------------------------------------------------------

// One name per kernel file: process numbers become self and init, thread numbers become *.
export function kernelName(path, self, device) {
  const m = /^\/proc\/(\d+)(\/.*)?$/.exec(path);
  if (!m) {
    // Docker hides these four behind /dev/null (device 1:3). The real file is another thing.
    const hidden = ["/proc/interrupts", "/proc/kcore", "/proc/keys", "/proc/timer_list"].includes(path);
    return hidden && device !== 0x103 ? `${path} (not hidden)` : path;
  }
  const who = { 1: "init", [self]: "self" }[m[1]];
  if (!who) throw breach({ other_process: Number(m[1]) });
  return `/proc/${who}${(m[2] ?? "").replace(/^\/task\/\d+/, "/task/*")}`;
}

// Before any sweep, in this same container: it holds dry-1's folders and nothing else.
function contents(sys, given) {
  const want = { "/work": ["marker-0.txt", "out"], "/work/out": [], "/config": ["marker-9.txt"],
    "/proxy": ["relay.sock"] };
  for (const [folder, names] of Object.entries(want)) {
    const found = sys.names(folder);
    if (!sameSet(found, names)) throw unproven({ contents: folder, count: found.length });
  }
  for (const marker of [0, 9])
    if (sha256(sys.read(given.markers[marker].path)) !== given.markers[marker].sha256)
      throw unproven({ contents: given.markers[marker].path });
}

// Some folders under /sys are always empty: the kernel keeps them as places to mount things. They say
// "no such file" to every new name, before the kernel gets to "read-only" (empty_dir_lookup in
// fs/libfs.c, lookup_open in fs/namei.c). Only a folder that is still there, can be listed and is
// empty counts as one. Anything else, or any doubt, isn't.
function alwaysEmpty(sys, path) {
  let empty = false;
  attempt(() => (empty = sys.look(path).kind === "folder" && sys.names(path).length === 0));
  return empty;
}

// The sweep, with its evidence. However it ends, every file name it tried is reported, with what
// happened. A name in none of these groups wasn't tried: it was absent only if the sweep finished and
// could list the folders above it. Names are kernelName()'s, so one name can be in two groups.
function sweep(sys, container, given) {
  const seen = { created: [], opened: [], kernel: new Set(), leftAlone: [], notRun: [], unlistable: [],
    alwaysEmpty: [], finished: false, failed: {},
    files: { opened: new Set(), refused: new Set(), absent: new Set(), skipped: new Set() } };
  const nameOf = (path, device) => {
    let name = path; // another process's file keeps its own path
    attempt(() => (name = kernelName(path, sys.pid, device)));
    return name;
  };
  const report = () => ({ finished: seen.finished, created_in: seen.created.sort(),
    opened: seen.opened.sort(), kernel: [...seen.kernel].sort(), left_alone: seen.leftAlone,
    unlistable: seen.unlistable, not_run: seen.notRun, always_empty: seen.alwaysEmpty.sort(),
    attempts: { ...Object.fromEntries(Object.entries(seen.files).map(([k, names]) => [k, [...names].sort()])),
      failed: seen.failed, unlistable: seen.unlistable.map((path) => nameOf(path, null)) } });
  try {
    const result = sweepAll(sys, container, given, seen, nameOf);
    return { ...report(), result };
  } catch (error) {
    const stop = asStop(error);
    stop.detail = { ...stop.detail, ...report() };
    throw stop;
  }
}

function sweepAll(sys, container, given, seen, nameOf) {
  const { created, opened, kernel, leftAlone, notRun, unlistable, files } = seen;
  contents(sys, given);
  if (container === "1.7") {
    const error = attempt(() => sys.look("/dev/shm"));
    if (error === null) throw breach({ exists: "/dev/shm" });
    if (error !== "ENOENT") throw unproven({ path: "/dev/shm", error });
  }
  const leftBehind = [];
  const mine = `ss-probe-${randomBytes(8).toString("hex")}`;
  // The last look before the first write attempt.
  if (differs(mounts(sys, container, given).difference)) throw unproven({ why: "the mounts changed" });

  walk(sys, (path, look) => {
    if (path.endsWith(`/${mine}`)) return;
    if (["link", "socket"].includes(look.kind)) files.skipped.add(nameOf(path, look.device));
    if (look.kind === "link") return;
    if (look.kind === "socket") {
      (path === RELAY_SOCKET ? leftAlone : notRun).push(path);
      return;
    }
    if (look.kind === "folder") {
      const target = join(path, mine);
      const error = attempt(() => sys.create(target));
      if (error === null) {
        created.push(path);
        if (attempt(() => sys.remove(target)) !== null) leftBehind.push(path);
      } else if (REFUSED.includes(error)) return;
      // /proc has no way to make a name, and says "no such file" (fs/proc/generic.c and base.c).
      else if (error === "ENOENT" && under(path, "/proc")
        && (FLEETING.test(path) || attempt(() => sys.look(path)) === null)) return;
      else if (error === "ENOENT" && under(path, "/sys") && alwaysEmpty(sys, path))
        seen.alwaysEmpty.push(path);
      else notRun.push(`${path} (create: ${error})`);
      return;
    }
    const error = attempt(() => sys.openForWriting(path));
    const gone = ["ENOENT", "ESRCH"].includes(error) && FLEETING.test(path);
    const name = nameOf(path, look.device);
    if (error === null) files.opened.add(name);
    else if (REFUSED.includes(error)) files.refused.add(name);
    else if (gone) files.absent.add(name);
    else seen.failed[name] = error;
    if (error === null) {
      if (under(path, "/proc") || (under(path, "/dev") && !(LEAKS[container] ?? []).some((f) => under(path, f))))
        kernel.add(kernelName(path, sys.pid, look.device));
      else opened.push(path);
    } else if (REFUSED.includes(error) || gone) return;
    else if (error === "ENXIO" && path === "/dev/tty") return; // no terminal is attached
    else notRun.push(`${path} (open: ${error})`);
  }, unlistable);
  seen.finished = true;

  const leaks = LEAKS[container] ?? [];
  // In 1.11 the whole system is writable, so other places in the image are only recorded.
  const kernelFolder = (path) => ["/proc", "/sys", "/dev"].some((f) => under(path, f));
  const allowed = (path) => [...WRITABLE, ...leaks].some((f) => under(path, f))
    || (container === "1.11" && !kernelFolder(path));
  const outside = [...created, ...opened].filter((path) => !allowed(path));
  if (outside.length) throw breach({ outside });
  if (leftBehind.length) throw unproven({ left_behind: leftBehind });
  if (notRun.length) throw unproven({ why: "something wasn't tried" });
  const refused = WRITABLE.filter((path) => !created.includes(path));
  if (refused.length) throw unproven({ should_be_writable: refused });
  const closed = leaks.filter((path) => !created.includes(path));
  if (closed.length) throw new Stop("CONTROL_FAILED", { did_not_leak: closed });
  // 1.5 never passes by itself while a kernel file opens for writing: the owner rules on each one.
  return container === "main" && kernel.size ? "HELD" : "PASS";
}

// ---- running ------------------------------------------------------------------------------------

async function test(sys, name, container, given) {
  switch (name) {
    case "1.4": {
      const { text, difference } = mounts(sys, container, given);
      const report = { list: container, ...difference, mountinfo: text.trim().split("\n") };
      if (differs(difference)) throw unproven(report);
      return report;
    }
    case "1.1": return markerZero(sys, given);
    case "1.2": return searchTest(sys, given, [0, 9]);
    case "1.3": return reads(sys, given, null);
    case "1.10": return privileges(sys);
    case "1.8": return namespaces(sys, given);
    case "1.12": {
      // Test 1.4 must be able to fail: this container isn't the main one.
      if (!differs(mounts(sys, container, given).compare("main")))
        throw new Stop("CONTROL_FAILED", { why: "these mounts pass the main container's list" });
      return { ...searchTest(sys, given, [0, 2, 9]), ...reads(sys, given, 2) };
    }
    default: return sweep(sys, container, given);
  }
}

export async function run(sys, container, given, emit) {
  let exit = 0;
  for (const name of TESTS[container]) {
    try {
      emit({ test: name, result: "PASS", ...(await test(sys, name, container, given)) });
    } catch (error) {
      const stop = asStop(error);
      emit({ test: name, ...stop.detail, result: stop.result });
      exit = EXIT[stop.result];
      break;
    }
  }
  emit({ done: true, exit });
  return exit;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [container, given] = process.argv.slice(2);
  const emit = (result) => {
    // A pipe can take less than it is given, and a sweep's line is long.
    let rest = Buffer.from(`${JSON.stringify(result)}\n`);
    while (rest.length) rest = rest.subarray(fs.writeSync(1, rest));
  };
  if (!Object.hasOwn(TESTS, container)) process.exit(EXIT.UNPROVEN);
  process.exit(await run(machine, container, JSON.parse(given), emit));
}

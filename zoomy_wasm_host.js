// Runs a Zoomy .wasm program under Node.js (WASI preview 1):  node zoomy_wasm_host.js program.wasm
// The program's standard input, output and error are this process's; files it opens, writes or deletes are looked up in the current directory (an absolute path fails), and it sees this process's environment.
// It runs in a worker thread with a large stack, so deeply recursive programs get the Zoomy error instead of a crash.
const fs = require("fs");
const { Worker, isMainThread, workerData, parentPort } = require("node:worker_threads");

if (isMainThread) {
  const file = process.argv[2];
  if (!file) { console.error("usage: node zoomy_wasm_host.js program.wasm"); process.exit(2); }
  // the program sees the real environment; COLUMNS and LINES come from the terminal when they are not set (WASI has no ioctl)
  const env = { ...process.env, NODE_NO_WARNINGS: "1" };
  if (env.COLUMNS === undefined && process.stdout.columns) env.COLUMNS = String(process.stdout.columns);
  if (env.LINES === undefined && process.stdout.rows) env.LINES = String(process.stdout.rows);
  // a socket as standard input cannot be re-opened for polling; touching process.stdin makes it non-blocking
  try { if (fs.fstatSync(0).isSocket()) process.stdin.pause(); } catch (e) {}
  const w = new Worker(__filename, { workerData: { file }, resourceLimits: { stackSizeMb: 512 }, stdin: false, env });
  w.on("message", (code) => { process.exitCode = code; });
  w.on("error", (e) => { console.error("zoomy: " + e.message); process.exitCode = 1; });
} else {
  const { WASI } = require("node:wasi");
  const { file } = workerData;
  const penv = { ...process.env };
  delete penv.NODE_NO_WARNINGS;
  const wasi = new WASI({ version: "preview1", args: [file], env: penv, preopens: { ".": "." }, returnOnExit: true });
  // standard input and output are done here (not by node:wasi): a full or empty pipe must make us wait, not lose data
  const imports = wasi.getImportObject();
  const w = imports.wasi_snapshot_preview1;
  const { fd_write, fd_read } = w;
  let mem = null;
  // 'turn on key mode' / 'turn off key mode': no line buffering or echo on a terminal, given back on exit (stty does it, the way a terminal program can)
  const { execFileSync } = require("node:child_process");
  const isTerminal = require("node:tty").isatty(0);
  const keyState = { saved: null };
  const stty = (args) => execFileSync("stty", args, { stdio: ["inherit", "pipe", "ignore"] }).toString().trim();
  const keyMode = (on) => {
    if (!isTerminal) return;
    try {
      if (on) {
        if (keyState.saved === null) keyState.saved = stty(["-g"]);
        stty(["-icanon", "-echo", "min", "0", "time", "0"]);
      } else if (keyState.saved !== null) {
        stty([keyState.saved]);
        keyState.saved = null;
      }
    } catch (e) { /* no stty: the program still runs, with line input */ }
  };
  const giveBackKeys = () => keyMode(false);
  const nap = new Int32Array(new SharedArrayBuffer(4));
  const retry = (f) => { for (;;) { try { return f(); } catch (e) { if (e.code !== "EAGAIN") throw e; Atomics.wait(nap, 0, 0, 2); } } };
  w.fd_write = (fd, iovs, n, nw) => {
    if (fd !== 1 && fd !== 2) return fd_write(fd, iovs, n, nw);
    const d = new DataView(mem.buffer);
    let total = 0;
    for (let i = 0; i < n; i++) {
      const p = d.getUint32(iovs + 8 * i, true), l = d.getUint32(iovs + 8 * i + 4, true);
      const buf = Buffer.from(mem.buffer, p, l);
      let off = 0;
      try { while (off < l) off += retry(() => fs.writeSync(fd, buf, off, l - off)); } catch (e) { return 29; }
      total += l;
    }
    d.setUint32(nw, total, true);
    return 0;
  };
  // 'read the waiting input': WASI's own poll_oneoff in Node does not say when input can be read, so look for ourselves:
  // try to read without waiting, and keep what arrived for the next fd_read
  let held = null, pollfd = -1;
  const ready = () => {
    if (held !== null) return true;
    try {
      if (fs.fstatSync(0).isFile()) return true;
      if (pollfd < 0) {
        try { pollfd = fs.openSync("/dev/stdin", fs.constants.O_RDONLY | fs.constants.O_NONBLOCK); } catch (e) { pollfd = 0; }
      }
      const buf = Buffer.alloc(4096);
      held = buf.subarray(0, fs.readSync(pollfd, buf, 0, buf.length, null));
      return true;
    } catch (e) {
      return e.code !== "EAGAIN";
    }
  };
  w.poll_oneoff = (subs, events, n, ne) => {
    const d = new DataView(mem.buffer);
    if (n === 1 && d.getUint8(subs + 8) === 0) {            // one clock subscription: 'wait N seconds' - sleep for its time
      const nanoseconds = Number(d.getBigInt64(subs + 24, true));
      if (nanoseconds > 0) Atomics.wait(nap, 0, 0, nanoseconds / 1e6);
      d.setBigUint64(events, 1n, true); d.setUint32(ne, 1, true);
      return 0;
    }
    d.setBigUint64(events, ready() ? 2n : 1n, true);       // the event's userdata: 2 = input, 1 = the clock
    d.setUint32(ne, 1, true);
    return 0;
  };
  w.fd_read = (fd, iovs, n, nr) => {
    if (fd !== 0) return fd_read(fd, iovs, n, nr);
    const d = new DataView(mem.buffer);
    const p = d.getUint32(iovs, true), l = d.getUint32(iovs + 4, true);
    let got = 0;
    if (held !== null) {
      got = Math.min(l, held.length);
      held.copy(Buffer.from(mem.buffer, p, l), 0, 0, got);
      held = got < held.length ? held.subarray(got) : null;
      d.setUint32(nr, got, true);
      return 0;
    }
    try { got = retry(() => fs.readSync(0, Buffer.from(mem.buffer, p, l), 0, l, null)); } catch (e) { if (e.code !== "EOF") return 29; }
    d.setUint32(nr, got, true);
    return 0;
  };
  imports.zoomy = { key_mode: (on) => keyMode(on !== 0) };
  WebAssembly.compile(fs.readFileSync(file)).then((m) => WebAssembly.instantiate(m, imports)).then((inst) => {
    mem = inst.exports.memory;
    try {
      parentPort.postMessage(wasi.start(inst));
    } catch (e) {
      if (e instanceof RangeError) {
        fs.writeSync(2, "zoomy: runtime error: too many nested calls (a function calls itself without stopping?)\n");
        parentPort.postMessage(255);
      } else throw e;
    } finally {
      giveBackKeys();
    }
  }).catch((e) => { giveBackKeys(); fs.writeSync(2, "zoomy: " + e.message + "\n"); parentPort.postMessage(1); });
}

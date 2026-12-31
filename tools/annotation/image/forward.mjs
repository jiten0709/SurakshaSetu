// The forwarder: 127.0.0.1:3128 inside the session's container -> the relay's socket. It only passes
// bytes; proxy.mjs decides what is allowed. Its log goes to standard error, one SS-FWD line each. It
// never logs a system error's text: test 1.9 reads "no such file" as a missing-folder error.
import { closeSync, writeSync } from "node:fs";
import net from "node:net";
import { fileURLToPath } from "node:url";

export function forwarder(socketPath, log) {
  return net.createServer((client) => {
    log("attempt");
    const relay = net.connect(socketPath);
    let passed = false;
    relay.on("connect", () => {
      passed = true;
      log("passed");
      client.pipe(relay).pipe(client);
    });
    relay.on("error", () => {
      if (!passed) log("no-socket");
      client.destroy();
    });
    relay.on("close", () => client.destroy());
    client.on("error", () => relay.destroy());
    client.on("close", () => relay.destroy());
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const log = (event) =>
    writeSync(2, `SS-FWD ${JSON.stringify({ t: new Date().toISOString(), event })}\n`);
  forwarder("/proxy/relay.sock", log).listen(3128, "127.0.0.1", () => {
    writeSync(3, "ready\n");
    closeSync(3);
  });
}

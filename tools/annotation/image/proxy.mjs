// The relay: the only way out of a session. It listens on a Unix socket and connects to one address.
// Everything else is refused. Its log is one line per request: time, address, allowed or refused.
// It prints nothing at start-up, so in stage 1, where nothing asks it for anything, its log is empty.
import net from "node:net";
import { fileURLToPath } from "node:url";

const ALLOWED = "api.anthropic.com:443";
const MAX_HEAD = 8192;

export function relay(log, connect = () => net.connect(443, "api.anthropic.com")) {
  return net.createServer((client) => {
    let head = Buffer.alloc(0);
    client.on("error", () => client.destroy());
    client.on("data", function read(chunk) {
      head = Buffer.concat([head, chunk]);
      const end = head.indexOf("\r\n\r\n");
      if (end < 0 && head.length <= MAX_HEAD) return;
      client.off("data", read);
      const line = head.toString("latin1", 0, Math.max(head.indexOf("\r\n"), 0));
      const asked = /^CONNECT (\S+) HTTP\/1\.[01]$/.exec(line)?.[1];
      if (end < 0 || end > MAX_HEAD || asked !== ALLOWED) {
        log("refused", asked ?? line);
        client.end("HTTP/1.1 403 Forbidden\r\n\r\n");
        return;
      }
      log("allowed", asked);
      client.pause();
      const upstream = connect();
      upstream.on("connect", () => {
        client.write("HTTP/1.1 200 Connection Established\r\n\r\n");
        upstream.write(head.subarray(end + 4));
        client.pipe(upstream).pipe(client);
      });
      upstream.on("error", () => client.destroy());
      upstream.on("close", () => client.destroy());
      client.on("close", () => upstream.destroy());
    });
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const log = (result, address) =>
    console.log(JSON.stringify({ t: new Date().toISOString(), address: address.slice(0, 200), result }));
  relay(log).listen("/proxy/relay.sock");
}

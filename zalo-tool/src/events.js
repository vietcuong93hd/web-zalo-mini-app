// Server-sent events hub: pushes realtime updates (QR codes, account status, campaign progress) to the dashboard.
import { EventEmitter } from "node:events";

export const bus = new EventEmitter(); // sự kiện nội bộ (khách trả lời...)
const clients = new Set();

export function addClient(res) {
  res.writeHead(200, {
    "Content-Type": "text/event-stream",
    "Cache-Control": "no-cache",
    Connection: "keep-alive",
  });
  res.write(": connected\n\n");
  clients.add(res);
  const ping = setInterval(() => res.write(": ping\n\n"), 25000);
  res.on("close", () => {
    clearInterval(ping);
    clients.delete(res);
  });
}

export function broadcast(type, data) {
  const payload = `event: ${type}\ndata: ${JSON.stringify(data)}\n\n`;
  for (const res of clients) res.write(payload);
}

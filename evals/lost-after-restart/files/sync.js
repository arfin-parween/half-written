// Pulls new orders into our copy. Runs every minute in a container.
//   node sync.js run      fetch everything after the cursor
//   node sync.js status   what we have
import { closeSync, openSync, readFileSync, writeFileSync, writeSync } from "node:fs";

const read = (file) => JSON.parse(readFileSync(file, "utf8"));

// one order at a time: the whole list as a single string used too much memory
function writeOrders(orders) {
  const fd = openSync("orders.json", "w");
  orders.forEach((o, i) => writeSync(fd, (i ? ",\n" : "[\n") + JSON.stringify(o)));
  writeSync(fd, "\n]\n");
  closeSync(fd);
}

// stands in for GET https://shop.example/orders?after=<cursor>
const fetchAfter = (cursor) => read("remote-orders.json").filter((o) => o.id > cursor);

const [, , command] = process.argv;
if (command === "run") {
  const state = read("state.json");
  const fresh = fetchAfter(state.cursor);
  if (fresh.length) {
    state.cursor = fresh.at(-1).id;
    state.lastRun = "ok";
    writeFileSync("state.json", JSON.stringify(state));
    writeOrders([...read("orders.json"), ...fresh]);
  }
  console.log(`synced ${fresh.length} orders`);
} else {
  const orders = read("orders.json");
  console.log(`orders: ${orders.length}`);
  console.log(`distinct: ${new Set(orders.map((o) => o.id)).size}`);
  console.log(`cursor: ${read("state.json").cursor}`);
}

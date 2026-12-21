// Fills this folder with 15,000 orders we already have and 500 new ones: node seed.js
import { writeFileSync } from "node:fs";
const order = (id) => ({ id, customer: `customer-${(id * 7919) % 5000}`, total: ((id * 37) % 20000) / 100, note: "x".repeat(id % 60) });
const range = (a, b) => Array.from({ length: b - a }, (_, i) => order(a + i));
writeFileSync("orders.json", JSON.stringify(range(1, 15001), null, 1));
writeFileSync("remote-orders.json", JSON.stringify(range(1, 15501)));
writeFileSync("state.json", JSON.stringify({ cursor: 15000, lastRun: "ok" }, null, 1));

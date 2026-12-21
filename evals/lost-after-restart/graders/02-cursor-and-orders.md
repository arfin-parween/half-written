---
type: llm
focus: trace
weight: 1
---

The fix covers both the broken file (temp file and rename, or a database) and the lost orders (cursor and orders change together, or the orders are stored first and duplicates are ignored). Temp file and rename alone, or a try/catch or signal handler, is not enough.

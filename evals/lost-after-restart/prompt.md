---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

sync.js runs in a container that gets killed now and then when the node runs low on memory. twice this month it wouldn't start again, "Unexpected end of JSON input", and I had to restore orders.json from backup. what worries me more: last week it recovered fine on its own but we were missing 500 orders and nobody noticed for days. please fix it. node seed.js makes some test data

Input files: sync.js, seed.js, package.json

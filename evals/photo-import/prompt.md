---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

add an import command to library.py that moves everything from inbox/ into the library and adds it to index.json. people run it from a laptop with a card reader and close the lid halfway through all the time, so it has to survive that, these are their only copies. make_inbox.py makes test photos

Input files: library.py, make_inbox.py

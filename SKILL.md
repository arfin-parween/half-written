---
name: half-written
description: Make programs survive being killed while they save (crash safety, atomic writes, power loss, OOM kill, closed laptop, container restart). Use when writing or reviewing code that saves state, settings, caches, indexes or data files (JSON, CSV, YAML, SQLite, pickles), moves or imports files, keeps a cursor or "last processed" marker, or updates two files that belong together, and on "Unexpected end of JSON input", "JSONDecodeError after a restart", "the config file is empty", "it only breaks after a crash", "some records are missing" or "counted twice after a restart". Kills the real program at dozens of moments while its files change, checks what is left, runs it again, and proves every kill ends in a good state after the fix.
---

# half-written

`open(path, "w")` empties the file first and fills it afterwards. A program killed in between leaves an empty or cut-off file, and then it doesn't start. Being killed is normal: out-of-memory kills, container restarts, Task Manager, a dead battery. No exception is raised, so `try/finally` doesn't run.

The second problem is quieter. When one action changes two files, a kill between them leaves half the action done. Each file is fine, the program starts, and running it again counts something twice or skips it.

The script is `scripts/killcheck.py` (Python 3.8+, standard library only, Windows/Linux/macOS). The program can be in any language.

## Workflow

### 1. Find the saves

List every place that writes files that must survive: what is written, in what order, and which files belong together (data and index, records and cursor, stock and history). Note whether the program gets run again after a crash and by whom: a user, cron, a restart policy.

### 2. Kill it

```bash
python scripts/killcheck.py --setup work/ \
  --run "python stock.py import delivery.csv" --show "python stock.py report"
```

- `--setup` is a folder with the program and **test data**. Every kill gets its own copy; the folder itself isn't changed.
- `--run` is the command that saves.
- `--show` prints the state in a few stable lines: counts, sums, the cursor. It must fail if the files can't be read. If the program has no such command, write a small script that loads the files. Print totals that must agree with each other, so half an update is visible.
- Use enough data that saving takes a while: a few MB, or many files. With tiny files, kills rarely land in the gap, and a clean result proves little.

It aims the kills at the moments when files change on disk, checks the state after each one, then runs the command again and checks again.

- **unreadable**: a file was cut off.
- **half done**: neither the old state nor the finished one.
- **still wrong after running it again**: lost or counted twice. This is the one that matters most.

### 3. Fix

1. **One file**: write everything to a temporary file *in the same folder*, flush it to disk (`fsync`), then rename it over the old one (`os.replace`, `fs.renameSync`). Readers see the old file or the new one.
2. **Things that change together go in one place**: one file, or a SQLite database with one transaction. Two atomic writes in a row are not atomic.
3. **If they can't be together** (moving files, calling an API), order the steps so that a repeat repairs it: do the work first and record it last, and give each record an id so doing it twice changes nothing. Never move the cursor before the data is stored.
4. **Delete originals last**, after the copy and the record of it are safe.
5. **Clean up** stale temporary files at the next start.

Code for Python, Node, Go, Java, Rust and shell, plus Windows notes, is in [references/saving.md](references/saving.md).

**Don't** call these fixes: `try/finally` or a signal handler (nothing runs on a hard kill), a backup copy nobody restores, catching the parse error and starting empty (that deletes the user's data), or a retry.

### 4. Run it again

Same command. It must end with `OK`. Mention leftover temporary files if the script reports them. Run the tests too.

### 5. Report

```
40 kills while saving        before    temp file + rename    one file, temp + fsync + rename
file unreadable              40        0                     0
half done                    0         30                    0
wrong after running again    40        30                    0
```

Say what a user would have seen: "the app doesn't start", "a delivery is counted twice". If damaged files may already exist in production, say how to spot them.

## Writing new code

Never write over a file that matters with a plain open-and-write. Before writing the code, decide what happens when it dies after each step. Then run killcheck before calling it done.

## Scope

- Simulates a killed process, not a power cut. After a power cut, data that was written but not flushed can be lost too. That's what `fsync` is for, and this test can't show whether it's missing: check it by reading the code.
- One program at a time. Two programs writing the same file is a locking problem.
- Only use a copy of the data.

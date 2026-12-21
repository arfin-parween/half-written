# half-written

**Day 26 of [30 Days of Claude Skills](https://github.com/arfin-parween/30-days-of-claude-skills)**

![Before and after: killed 40 times while saving, a program with a plain JSON save left an unreadable file every time; writing to a temp file and renaming it still left 30 of 40 imports half done and counted twice; one file saved atomically left 0 damaged](assets/before-after.png)

This is how nearly every small program saves its data:

```python
with open("stock.json", "w") as f:
    json.dump(stock, f)
```

`open(..., "w")` **empties the file first**, then fills it. If the program is killed in between, the data is gone: half a file, or nothing. The next start says `JSONDecodeError`.

And programs do get killed. The server runs out of memory, the container restarts, someone uses Task Manager, the laptop battery dies. No exception is raised, so your `finally` block doesn't run either.

`half-written` makes Claude **kill the program dozens of times while it saves**, look at what's left, run it again, and fix it until every kill ends well.

## The demo

A warehouse tool ([`before/stock.py`](examples/stock/before/stock.py)) with 20,000 products in `stock.json` and past deliveries in `history.json`. Importing a delivery updates both. It even refuses to import the same delivery twice.

```
$ python ../../scripts/killcheck.py --setup before \
    --run "python stock.py import delivery.csv" --show "python stock.py report"

40 kills, spread over about 184 changes on disk

right after the kill
  nothing changed yet (fine)     0 of 40
  already finished (fine)        0 of 40
  unreadable                     40 of 40
  half done                      0 of 40
after running it again
  still wrong                    40 of 40

- unreadable: killed at "stock.json emptied or shortened" -> json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
- unreadable: killed at "stock.json being written" -> json.decoder.JSONDecodeError: Expecting ',' delimiter: line 1760 column 17 (char 31004)

BROKEN: 40 of 40 kills left damage, and 40 were still wrong after running it again.
```

**Every kill destroyed the data.** The kills are aimed at the moments when files change, so this isn't how often it happens in real life. It's what happens when it does.

### The first fix: write a new file, then rename it

[`first-fix/stock.py`](examples/stock/first-fix/stock.py) is the standard advice, and it's good advice: write to `stock.json.tmp`, then swap it in with `os.replace`. Nobody ever sees half a file.

```
  unreadable                     0 of 40
  half done                      30 of 40
after running it again
  still wrong                    30 of 40

- half done: ... units in stock: 614151; units delivered: 608824
- wrong after running it again: ... units in stock: 619478; units delivered: 614151
```

**No more broken files. But now the delivery is counted twice.** There are two files, and the kill lands between them: the stock is updated, the history doesn't know. So the user does the obvious thing and runs the import again. The tool sees no record of the delivery and adds all 5,327 units a second time. Nothing crashes, nothing is logged, and the warehouse has stock that doesn't exist.

### The fix

[`after/stock.py`](examples/stock/after/stock.py) keeps stock and history in **one file**, so they can only change together, and saves it with temp file, `fsync` and rename.

```
  nothing changed yet (fine)     40 of 40
  unreadable                     0 of 40
  half done                      0 of 40
after running it again
  still wrong                    0 of 40

OK: every kill left the old state or the finished one, and running it again finished the job.
```

| 40 kills while saving | before | first fix (temp file + rename) | after (one file, saved atomically) |
|---|---|---|---|
| file can't be read | **40** | 0 | 0 |
| delivery half done | 0 | **30** | 0 |
| wrong after running it again | **40** | **30** | 0 |

The kills are real and so is the timing, so another computer gives slightly different counts. These are from Windows. On Linux: 39 of 39, 27 of 38 and 0 of 39 kills left damage (kills that came too late aren't counted).

Run it yourself (Python 3.8+, nothing to install, about 30 seconds each):

```bash
git clone https://github.com/arfin-parween/half-written
cd half-written/examples/stock
python make_data.py before && python make_data.py first-fix && python make_data.py after --one-file
python ../../scripts/killcheck.py --setup before \
  --run "python stock.py import delivery.csv" --show "python stock.py report"     # or first-fix, or after
```

## How it works

[`scripts/killcheck.py`](scripts/killcheck.py):

1. Runs your command once, undisturbed, to learn the state before and after it (`--show` prints the state) and how often the files change on disk.
2. For each kill, copies the folder, starts the command, watches the files, and kills the process at a different change each time. It's a hard kill, children included: `SIGKILL`, or a terminated job on Windows.
3. Runs `--show`. The only good answers are the old state and the finished one.
4. Runs the command **again**, like a user or a scheduler would. Now only the finished state will do. This catches records that got lost or counted twice.
5. Exits 1 if any kill left damage.

It works with programs in any language: one of the evals is a Node sync job that loses 500 orders, because it saves its cursor before the orders. Claude uses it before touching anything, fixes the order and the grouping of the saves, and runs it again. [The reference](references/saving.md) has:

- the save function for Python, Node, Go, Java, Rust and shell
- what to do when things can't go in one file: cursors, moved files, logs, API calls
- the details that bite: temp files on another disk, `fsync`, antivirus on Windows, files mounted into Docker

It triggers on code that saves files and on *"Unexpected end of JSON input"*, *"the config file is empty"* or *"counted twice after a restart"*.

## Install

**Claude Code** (all projects):

```bash
git clone https://github.com/arfin-parween/half-written ~/.claude/skills/half-written
```

For one project only, clone it into `.claude/skills/half-written` inside that project. To update: `git -C ~/.claude/skills/half-written pull`

**Claude.ai**: download the repo as a ZIP (Code → Download ZIP) and upload it under Settings → Capabilities → Skills.

## Requirements and limits

- Python 3.8+, standard library only. Windows, Linux and macOS. The program can be in any language.
- It kills the process, not the power. A power cut can also lose data the operating system hadn't written yet. The fix handles that with `fsync`, but this test can't prove it.
- It only sees the moments it hits. With small files the window is tiny, so test with a few MB, and don't read a clean run on tiny data as proof.
- Related: [charged-twice](https://github.com/arfin-parween/charged-twice) (retries over a network) and [every-deploy](https://github.com/arfin-parween/every-deploy) (polite shutdowns). This one is about shutdowns that aren't polite.

## Contributing

Contributions are welcome, including your first one. [CONTRIBUTING.md](CONTRIBUTING.md) shows how to set up and check a change.

## License

MIT

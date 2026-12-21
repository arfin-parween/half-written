# Contributing

Thanks for helping out! First-time contributors are welcome.

## Pick something to work on

- Look for issues labelled [`good first issue`](https://github.com/arfin-parween/half-written/issues?q=is%3Aopen+label%3A%22good+first+issue%22) or [`help wanted`](https://github.com/arfin-parween/half-written/issues?q=is%3Aopen+label%3A%22help+wanted%22). If there are none, open one with your idea or the bug you found.
- Comment on the issue before you start, so two people don't do the same work.
- For anything bigger than a small fix, wait for an answer before you write the code.

## Set up

You need Python 3.8 or newer. On Windows, use Git Bash for the commands below. If `python3` isn't found, use `python`, or the other way round. There's nothing to install. Fork the repo on GitHub, then:

```bash
git clone https://github.com/<your-username>/half-written
cd half-written
git switch -c my-change
```

## Check your change

The example has a broken version and a fixed one. Run the check on both, each time from the top folder of the repo.

The broken version:

```bash
cd examples/stock
python make_data.py before
python ../../scripts/killcheck.py --setup before --run "python stock.py import delivery.csv" --show "python stock.py report"
```

You should see `BROKEN: 40 of 40 kills left damage`.

The fixed version:

```bash
cd examples/stock
python make_data.py after --one-file
python ../../scripts/killcheck.py --setup after --run "python stock.py import delivery.csv" --show "python stock.py report"
```

You should see `OK`, with **0 of 40**.

Then run `git status` to confirm that only the files you meant to change have changed.

## Open a pull request

- Keep each PR to one fix or feature.
- Write `Fixes #<issue number>` in the description if it closes an issue.
- Say what you changed and paste the last lines of both checks.
- If you change an option or the output, update `SKILL.md` and `README.md` too.

## Guidelines

- Every kill starts from a fresh copy of the data. Nothing may be killed or changed outside it.
- The scripts use only what comes with Python. Please don't add dependencies.
- Keep it working on Windows, macOS and Linux.

## Where things are

| Path | What it is |
|---|---|
| `SKILL.md` | The instructions Claude follows |
| `scripts/killcheck.py` | Kills a program at many moments and checks what's left on disk |
| `references/` | Details Claude reads when it needs them |
| `examples/stock` | The demo from the README |
| `evals/` | Test cases for the skill itself |

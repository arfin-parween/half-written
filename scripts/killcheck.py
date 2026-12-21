#!/usr/bin/env python3
"""Kill a program at every stage of saving its files, and check what it leaves behind.

    python killcheck.py --run "python stock.py import delivery.csv" --show "python stock.py report" --setup data/

For each kill, in a fresh copy of the folder:
  1. start the command and kill it (no cleanup, like an out-of-memory kill) as its files change on disk
  2. --show must still work, and print the state from before the command or the finished one, nothing between
  3. run the command again, the way a user or a scheduler would: --show must print the finished state

Standard library only. Exit code 1 if any kill leaves damage.
"""
import argparse, os, re, shlex, shutil, signal, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor


def split(cmd):
    parts = shlex.split(cmd, posix=os.name != "nt")
    parts = [p[1:-1] if len(p) > 1 and p[0] == p[-1] and p[0] in "\"'" else p for p in parts]
    return [shutil.which(parts[0]) or parts[0]] + parts[1:]


class Killable:
    """A process that can be killed together with its children, at once and without warning."""

    def __init__(self, cmd, cwd, env):
        flags = {} if os.name == "nt" else {"start_new_session": True}
        self.job = None
        if os.name == "nt":
            import ctypes
            self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            self.k32.CreateJobObjectW.restype = ctypes.c_void_p
            self.job = ctypes.c_void_p(self.k32.CreateJobObjectW(None, None))
        self.p = subprocess.Popen(split(cmd), cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, **flags)
        if self.job:
            import ctypes
            self.k32.AssignProcessToJobObject(self.job, ctypes.c_void_p(int(self.p._handle)))

    def kill(self):
        if self.job:
            self.k32.TerminateJobObject(self.job, 137)
            self.p.kill()
        else:
            try:
                os.killpg(self.p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        self.p.wait()

    def close(self):
        if self.job:
            self.k32.CloseHandle(self.job)


def snapshot(folder):
    seen = {}
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", "node_modules", ".git")]
        for n in names:
            path = os.path.join(root, n)
            try:
                st = os.stat(path)
                seen[os.path.relpath(path, folder)] = (st.st_size, st.st_mtime_ns)
            except OSError:
                pass
    return seen


def describe(old, new):
    for n in new:
        if n not in old:
            return "%s created" % n
        if new[n][0] < old[n][0]:
            return "%s emptied or shortened" % n
    for n in old:
        if n not in new:
            return "%s gone" % n
    for n in new:
        if new[n] != old[n]:
            return "%s being written" % n
    return ""


class Check:
    def __init__(self, a):
        self.a = a
        self.env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        self.env.update(e.split("=", 1) for e in a.env)
        self.tmp = tempfile.mkdtemp(prefix="killcheck-")
        self.count = 0

    def fresh(self):
        self.count += 1
        folder = os.path.join(self.tmp, str(self.count))
        shutil.copytree(self.a.setup, folder, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        return folder

    def finish(self, cmd, folder):
        try:
            p = subprocess.run(split(cmd), cwd=folder, env=self.env, stdin=subprocess.DEVNULL, capture_output=True,
                               timeout=self.a.timeout)
        except subprocess.TimeoutExpired:
            return 1, "", "no answer after %d s" % self.a.timeout
        return p.returncode, p.stdout.decode("utf-8", "replace").strip(), p.stderr.decode("utf-8", "replace").strip()

    def watch(self, folder, stop_at=None, delay=0):
        """Run the command; kill it at the given on-disk change, or `delay` seconds after it. Returns (changes, last change, killed)."""
        last, changes, what = snapshot(folder), 0, ""
        run = Killable(self.a.run, folder, self.env)
        end = time.time() + self.a.timeout
        try:
            while True:
                done = run.p.poll() is not None
                now = snapshot(folder)
                if now != last:
                    changes, what, last = changes + 1, describe(last, now), now
                    if stop_at and changes >= stop_at and not done:
                        late = time.perf_counter() + delay
                        while time.perf_counter() < late:
                            pass
                        if run.p.poll() is None:
                            run.kill()
                            return changes, what, True
                if done:
                    return changes, what, False
                if time.time() > end:
                    run.kill()
                    sys.exit("--run did not finish in %d s" % self.a.timeout)
        finally:
            run.close()

    def aftermath(self, folder, what):
        code, state, err = self.finish(self.a.show, folder)
        again = None
        if not self.a.no_rerun:
            fails, _, err2 = self.finish(self.a.run, folder)
            show, state2, err3 = self.finish(self.a.show, folder)
            again = fails or show, state2, err2 if fails else err3, bool(set(snapshot(folder)) - self.expected)
        shutil.rmtree(folder, ignore_errors=True)
        return code, state, err, again

    def main(self):
        a = self.a
        folder = self.fresh()
        code, before, err = self.finish(a.show, folder)
        if code:
            sys.exit("--show fails before anything was killed:\n" + err[-800:])
        code, _, err = self.finish(a.run, folder)
        if code:
            sys.exit("--run fails without being killed:\n" + err[-800:])
        _, after, _ = self.finish(a.show, folder)
        self.expected = set(snapshot(folder))
        if after == before:
            sys.exit("--show prints the same before and after --run, so it cannot tell them apart")
        code, _, err = self.finish(a.run, folder)
        again = self.finish(a.show, folder)[1]
        if not a.no_rerun and (code or again != after):
            print("note: running the command twice, with no kill at all, %s\n" % ("fails" if code else "changes the result again"))
        # how many times does the disk change while it runs? (median of 3; polling misses some)
        counts = []
        for _ in range(3):
            folder = self.fresh()
            counts.append(self.watch(folder)[0])
            shutil.rmtree(folder, ignore_errors=True)
        total = sorted(counts)[1]
        if not total:
            sys.exit("no file in %s changed while --run was running" % a.setup)
        kills = a.kills
        print("%s\n%d kills, spread over about %d changes on disk\n" % (a.run, kills, total), flush=True)
        bad = {"unreadable": [], "half done": [], "wrong after running it again": []}
        clean = {"nothing changed": 0, "finished": 0}
        landed = missed = left = 0
        # kill one at a time, so the timing is right; then look at what is left, several at once
        dead = []
        for i in range(kills):
            folder = self.fresh()
            # few changes (one big write per file): aim at each one again, a little later every time
            at, delay = (1 + i * total // kills, 0) if total >= kills else (1 + i % total, (i // total) * 0.0007)
            _, what, killed = self.watch(folder, at, delay)
            if killed:
                dead.append((folder, what))
            else:
                missed += 1
                shutil.rmtree(folder, ignore_errors=True)
        landed = len(dead)
        with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 2))) as pool:
            results = list(pool.map(lambda d: self.aftermath(*d), dead))
        for (_, what), (code, state, err, again) in zip(dead, results):
            if code:
                bad["unreadable"].append((what, last_line(err, code)))
            elif state == before:
                clean["nothing changed"] += 1
            elif state == after:
                clean["finished"] += 1
            else:
                bad["half done"].append((what, compare(state, before, after)))
            if again:
                fails, state, err, extra = again
                if fails:
                    bad["wrong after running it again"].append((what, last_line(err, fails)))
                elif state != after:
                    bad["wrong after running it again"].append((what, compare(state, before, after)))
                left += extra
        shutil.rmtree(self.tmp, ignore_errors=True)
        if not landed:
            sys.exit("the command finished before it could be killed every time; use more data")
        print("right after the kill")
        print("  %-30s %d of %d" % ("nothing changed yet (fine)", clean["nothing changed"], landed))
        print("  %-30s %d of %d" % ("already finished (fine)", clean["finished"], landed))
        for name in ("unreadable", "half done"):
            print("  %-30s %d of %d" % (name, len(bad[name]), landed))
        if not a.no_rerun:
            print("after running it again\n  %-30s %d of %d" % ("still wrong", len(bad["wrong after running it again"]), landed))
        print()
        for name, hits in bad.items():
            for what, detail in list({h[1]: h for h in hits}.values())[:a.examples]:
                print("- %s: killed at \"%s\" -> %s" % (name, what, detail[:220]))
        if missed:
            print("- %d kills came too late, the command had finished; not counted" % missed)
        if left:
            print("- leftover files stay behind after %d of %d kills, even after running it again" % (left, landed))
        n = sum(map(len, bad.values()))
        if n:
            hurt = len(bad["unreadable"]) + len(bad["half done"])
            print("\nBROKEN: %d of %d kills left damage%s." % (hurt, landed, "" if a.no_rerun else
                  ", and %d were still wrong after running it again" % len(bad["wrong after running it again"])))
            return 1
        print("\nOK: every kill left the old state or the finished one%s." % ("" if a.no_rerun else ", and running it again finished the job"))
        return 0


def last_line(err, code):
    lines = err.splitlines()
    return ([l for l in lines if re.search(r"\w*(Error|Exception)\b", l)] or lines or ["exit code %d" % code])[-1].strip()


def compare(state, before, after):
    """The lines the command was meant to change: what is there now, and what a finished run prints."""
    s, b, f = (x.splitlines() for x in (state, before, after))
    pick = lambda x, i: x[i].strip() if i < len(x) else "(no line)"
    rows = [i for i in range(max(len(s), len(f), len(b))) if not pick(s, i) == pick(f, i) == pick(b, i)][:3]
    return "%s   (finished: %s)" % ("; ".join(pick(s, i) for i in rows), "; ".join(pick(f, i) for i in rows))


def main():
    ap = argparse.ArgumentParser(description="Kill a program while it saves its files and check what it leaves.")
    ap.add_argument("--run", required=True, help="the command that changes files")
    ap.add_argument("--show", required=True, help="prints the state read from those files; fails if it can't read them")
    ap.add_argument("--setup", required=True, help="folder with the program and its data; copied for every kill")
    ap.add_argument("--kills", type=int, default=40)
    ap.add_argument("--no-rerun", action="store_true", help="skip step 3 (the command is not meant to be repeated)")
    ap.add_argument("--env", action="append", default=[], help="NAME=value")
    ap.add_argument("--timeout", type=int, default=60, help="seconds for one run")
    ap.add_argument("--examples", type=int, default=2)
    a = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    check = Check(a)
    try:
        return check.main()
    finally:
        shutil.rmtree(check.tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

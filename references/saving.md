# Saving files so that a kill can't break them

## One file

The order is always: temporary file in the same folder, write, flush, `fsync`, close, rename.

**Python**

```python
def save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
```

Use `os.replace`, not `os.rename`, which fails on Windows when the target exists. If several processes may save at once, use a unique name from `tempfile.mkstemp(dir=folder)` and keep the old file's permissions.

**Node**

```js
import { open, rename } from "node:fs/promises";

async function save(path, data) {
  const tmp = `${path}.tmp`;
  const f = await open(tmp, "w");
  try {
    await f.writeFile(JSON.stringify(data));
    await f.sync();
  } finally {
    await f.close();
  }
  await rename(tmp, path);
}
```

Two `save` calls that overlap would share the temporary file. Queue them, or use a unique name. The `write-file-atomic` package does both.

**Go**: `os.CreateTemp(dir, ...)`, write, `f.Sync()`, `f.Close()`, `os.Rename`. **Java**: `Files.move(tmp, path, ATOMIC_MOVE, REPLACE_EXISTING)` after `FileChannel.force(true)`. **Rust**: the `tempfile` crate, `NamedTempFile::new_in(dir)` and `persist(path)`, with `as_file().sync_all()` before it. **Shell**: `cmd > out.tmp && mv out.tmp out`, never `cmd > out`.

## Things that must change together

| Situation | What goes wrong | Do this |
|---|---|---|
| data file and index, stock and history | one is new, the other old | put both in one file, or in SQLite |
| records and a cursor | cursor first: records lost. Records first: records twice | same transaction, or records first with a unique id |
| move files and list them | files that no list mentions | copy, rename, record, then delete the original |
| append to a log | the last line is cut off | ignore an incomplete last line when reading, and cut it off before the next append |
| write a file and call an API | one happened, the other didn't | record the intent first, send with an idempotency key, record the result |
| many files that form a version | a mix of old and new | write a new folder, then switch one pointer file or symlink |

## SQLite

One transaction replaces most of the work above, and a kill in the middle rolls back at the next open:

```python
with sqlite3.connect("warehouse.db") as con:      # commits at the end, rolls back on an exception
    con.executemany("UPDATE stock SET qty = qty + ? WHERE sku = ?", rows)
    con.execute("INSERT INTO history (file, units) VALUES (?, ?)", (name, units))
```

With a `UNIQUE` file name in `history`, a repeated import fails instead of counting twice. I ran the demo's import this way through 30 kills with no damage. Don't copy a live database file with a plain file copy: use `VACUUM INTO` or the backup API, and keep the `-wal` file with it.

Once a file is larger than a few MB and saved often, SQLite is also faster than writing everything again.

## Details that matter

- **The temporary file must be on the same disk.** From `/tmp`, a "move" is a copy plus a delete, and it can be cut off halfway.
- **`fsync`** matters for power cuts, not for killed processes. Without it, some file systems can keep the rename and lose the contents: a file with the right name and zero bytes. On Linux, also `fsync` the folder if the file must be there after a power cut. On macOS, `fsync` doesn't flush the drive's own cache; `F_FULLFSYNC` does.
- **Windows**: the rename fails with "access denied" while another program has the file open, for example antivirus or a sync client. Retry a few times over about a second.
- **Symlinks**: renaming over a symlink replaces the link. Resolve the path first.
- **Docker**: a single file mounted into a container can't be replaced by a rename. Mount the folder.
- **Reading**: when a file can't be parsed, stop with a clear message or use the last good copy. Never continue with an empty default: the next save would wipe the data.
- **Buffers**: data still inside your program (`print`, `write` without flush) is gone when it's killed.

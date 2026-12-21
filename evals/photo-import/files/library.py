"""Photo library: files live in library/<sha256>.jpg, and index.json lists them.

    python library.py list
"""
import json
import os
import sys


def load():
    if not os.path.exists("index.json"):
        return {}
    with open("index.json", encoding="utf-8") as f:
        return json.load(f)


def list_photos():
    index = load()
    for name in sorted(index):
        size = os.path.getsize(os.path.join("library", index[name]["file"]))
        assert size == index[name]["bytes"], "%s is damaged" % name
    print("photos: %d" % len(index))


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        list_photos()
    else:
        sys.exit(__doc__)

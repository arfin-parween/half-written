"""Warehouse stock, kept in one JSON file, so stock and history can only change together.

    python stock.py import delivery.csv    add a delivery (importing the same one twice does nothing)
    python stock.py report                 totals
"""
import csv, json, os, sys


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    """Swap in a complete new file. The old one stays until the new one is safely on disk."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
        f.flush()
        os.fsync(f.fileno())      # or a power cut can leave the new name on an empty file
    os.replace(tmp, path)


def import_delivery(path):
    data = load("warehouse.json")
    stock, history = data["stock"], data["history"]
    name = os.path.basename(path)
    if any(h["file"] == name for h in history):
        print("already imported")
        return
    units = 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            stock[row["sku"]] = stock.get(row["sku"], 0) + int(row["qty"])
            units += int(row["qty"])
    history.append({"file": name, "units": units})
    save("warehouse.json", data)


def report():
    data = load("warehouse.json")
    stock, history = data["stock"], data["history"]
    print("products: %d" % len(stock))
    print("units in stock: %d" % sum(stock.values()))
    print("units delivered: %d" % sum(h["units"] for h in history))


if __name__ == "__main__":
    import_delivery(sys.argv[2]) if sys.argv[1] == "import" else report()

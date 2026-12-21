"""Warehouse stock, kept in two JSON files.

    python stock.py import delivery.csv    add a delivery (importing the same one twice does nothing)
    python stock.py report                 totals
"""
import csv, json, os, sys


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    # write a new file, then swap it in, so nobody ever sees half a file
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(path + ".tmp", path)


def import_delivery(path):
    stock, history = load("stock.json"), load("history.json")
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
    save("stock.json", stock)
    save("history.json", history)


def report():
    stock, history = load("stock.json"), load("history.json")
    print("products: %d" % len(stock))
    print("units in stock: %d" % sum(stock.values()))
    print("units delivered: %d" % sum(h["units"] for h in history))


if __name__ == "__main__":
    import_delivery(sys.argv[2]) if sys.argv[1] == "import" else report()

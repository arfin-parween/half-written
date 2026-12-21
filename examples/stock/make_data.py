"""Write the demo data into a folder: 20,000 products, 20,000 past deliveries and one new delivery."""
import json, os, random, sys

rnd, folder = random.Random(26), sys.argv[1]
history, stock = [], {"SKU-%05d" % i: 0 for i in range(20000)}
for i in range(20000):
    n = rnd.randint(1, 60)
    stock["SKU-%05d" % rnd.randrange(20000)] += n
    history.append({"file": "delivery-%05d.csv" % i, "units": n})
if "--one-file" in sys.argv:
    json.dump({"stock": stock, "history": history}, open(os.path.join(folder, "warehouse.json"), "w"), indent=1)
else:
    json.dump(stock, open(os.path.join(folder, "stock.json"), "w"), indent=1)
    json.dump(history, open(os.path.join(folder, "history.json"), "w"), indent=1)
with open(os.path.join(folder, "delivery.csv"), "w", newline="") as f:
    f.write("sku,qty\n" + "".join("SKU-%05d,%d\n" % (i * 40, rnd.randint(1, 20)) for i in range(500)))

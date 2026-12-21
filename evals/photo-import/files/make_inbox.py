"""Fill inbox/ with 40 fake photos of 300 KB each."""
import os
import random

rnd = random.Random(3)
os.makedirs("inbox", exist_ok=True)
for i in range(40):
    with open("inbox/IMG_%04d.jpg" % i, "wb") as f:
        f.write(rnd.randbytes(300_000))

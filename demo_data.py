"""Writes SIMULATED posts so the app runs before you have real data. Never report these results."""
import numpy as np, pandas as pd
r = np.random.default_rng(7); rows = []
topics = ["skincare", "campus life", "fitness", "tech", "food"]
for c in range(80):
    base = 10 ** r.uniform(3.7, 6); fol = int(base * r.uniform(1, 8)); home = r.choice(topics)
    for i, d in enumerate(pd.date_range("2025-01-01", "2025-12-20", periods=40)):
        t = home if r.random() < .7 else r.choice(topics)
        v = base * np.exp(r.normal(0, .5) + .3 * (t == "skincare") * i / 40)
        er = .2 if c % 17 == 0 else r.uniform(.03, .08)
        rows.append((f"C{c:03}", d.date(), int(v), int(v * er), int(v * er * .03), fol, t))
pd.DataFrame(rows, columns="creator_id date views likes comments followers topic".split()).to_csv("posts.csv", index=False)

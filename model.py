"""Train, test on later posts, and write candidates.csv + report.json."""
import json, sys, numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingRegressor as GBR, IsolationForest

F = ["log_base", "momentum", "spread", "topic_lift", "trend", "er", "log_followers", "gap"]

def features(df):
    """Every feature uses only posts dated before the post being predicted."""
    out = []
    df = df.sort_values("date").reset_index(drop=True)
    for _, g in df.groupby("creator_id"):
        g = g.copy(); past = g.views.shift()
        g["base"] = past.rolling(10, min_periods=5).median()
        g["momentum"] = np.log(past.rolling(3).mean() / g.base)
        g["spread"] = np.log(past).rolling(10, min_periods=5).std()
        rel = np.log(g.views / g.base)
        g["topic_lift"] = rel.groupby(g.topic).transform(lambda s: s.shift().expanding().mean()).fillna(0)
        g["er"] = ((g.likes + g.comments) / g.views).shift().rolling(10, min_periods=5).mean()
        g["gap"] = g.date.diff().dt.days
        g["y"] = rel
        out.append(g)
    d = pd.concat(out)
    d["log_base"] = np.log(d.base); d["log_followers"] = np.log1p(d.followers)
    # Trend Scout: topic's typical lift in the previous 28 days vs the 28 before
    def trend(row):
        h = d[(d.topic == row.topic) & (d.date < row.date)]
        a = h[h.date >= row.date - pd.Timedelta("28D")].y.median()
        b = h[(h.date < row.date - pd.Timedelta("28D")) & (h.date >= row.date - pd.Timedelta("56D"))].y.median()
        return 0 if pd.isna(a - b) else a - b
    d["trend"] = d.apply(trend, axis=1)
    return d.dropna(subset=F + ["y"])

def main(path):
    d = features(pd.read_csv(path, parse_dates=["date"]))
    t1, t2 = d.date.quantile([.6, .8])
    train, cal, test = d[d.date <= t1], d[(d.date > t1) & (d.date <= t2)], d[d.date > t2].copy()
    m = {q: GBR(loss="quantile", alpha=q, n_estimators=150, max_depth=3, learning_rate=.05,
                random_state=0).fit(train[F], train.y) for q in (.1, .5, .9)}
    # Conformal correction so the 80% range is honest on unseen posts
    miss = np.maximum(m[.1].predict(cal[F]) - cal.y, cal.y - m[.9].predict(cal[F]))
    adj = np.quantile(miss, min(1, .8 * (1 + 1 / len(cal))))
    for name, q, s in (("low", .1, -adj), ("mid", .5, 0), ("high", .9, adj)):
        test[name] = test.base * np.exp(m[q].predict(test[F]) + s)

    # Campaign Auditor: flag unusual creators, using posts before the test period
    h = d[d.date <= t2].assign(vf=lambda x: x.views / (x.followers + 1), e=lambda x: (x.likes + x.comments) / x.views)
    a = h.groupby("creator_id").agg(e=("e", "median"), vf=("vf", "median"), s=("y", "std")).fillna(0)
    flag = pd.Series(IsolationForest(contamination=.07, random_state=0).fit_predict(a) == -1, index=a.index)

    # One candidate per creator: first test post. PRICES ARE SIMULATED.
    c = test.sort_values("date").groupby("creator_id").head(1).copy()
    c["price"] = (5000 + c.followers * .12).round(-3)
    c["suspicious"] = c.creator_id.map(flag).fillna(False).astype(bool)
    c.to_csv("candidates.csv", index=False)

    mae = lambda p: float(np.mean(np.abs(np.log(test.views / p))))
    def spend(order):
        left, got = 1_000_000, 0
        for _, x in order.iterrows():
            if x.price <= left: left -= x.price; got += x.views
        return int(got)
    rep = {"test_posts": len(test), "log_error_model": mae(test.mid), "log_error_recent_median": mae(test.base),
           "coverage_80": float(test.views.between(test.low, test.high).mean()),
           "real_views_our_picks": spend(c.assign(v=c.mid / c.price).sort_values("v", ascending=False)),
           "real_views_most_followed": spend(c.sort_values("followers", ascending=False))}
    json.dump(rep, open("report.json", "w"), indent=2); print(json.dumps(rep, indent=2))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "posts.csv")

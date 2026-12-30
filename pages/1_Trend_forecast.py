import os, runpy, numpy as np, pandas as pd, streamlit as st

st.title("Will this topic still work on launch day?")
if not os.path.exists("posts.csv"):
    runpy.run_path("demo_data.py")
    st.warning("Running on SIMULATED posts.")

@st.cache_data
def weekly():
    d = pd.read_csv("posts.csv", parse_dates=["date"]).sort_values("date")
    base = d.groupby("creator_id").views.transform(lambda v: v.shift().rolling(10, min_periods=5).median())
    d["lift"] = np.log(d.views / base)  # against the creator's own past posts
    d = d.dropna(subset=["lift"])
    w = d.groupby([pd.Grouper(key="date", freq="W"), "topic"]).lift.median().unstack()
    end = d.date.max()
    return w[w.index <= end].interpolate(limit_area="inside")  # drops the unfinished week

def damped(y, h, a=.3, b=.1, phi=.8):
    """Damped-trend exponential smoothing: trends fade instead of growing for ever."""
    level, trend = y[0], 0.0
    for v in y[1:]:
        new = a * v + (1 - a) * (level + phi * trend)
        trend = b * (new - level) + (1 - b) * phi * trend
        level = new
    return level + trend * sum(phi ** i for i in range(1, h + 1))

def backtest(y, h):
    """Forecast past weeks using only what came before them."""
    ends = range(8, len(y) - h + 1)
    real = np.array([y[i + h - 1] for i in ends])
    model = real - np.array([damped(y[:i], h) for i in ends])
    flat = real - np.array([y[max(0, i - 4):i].mean() for i in ends])
    return model, flat

h = st.slider("Weeks until launch", 1, 8, 2)
w, rows = weekly(), []
for topic in w:
    y = w[topic].dropna().to_numpy()
    if len(y) < h + 16:
        rows.append({"Topic": topic, "Verdict": "Not enough history"})
        continue
    em, ef = backtest(y, h)
    better = np.abs(em).mean() < np.abs(ef).mean()  # selection uses these errors, so treat as optimistic
    point = damped(y, h) if better else y[-4:].mean()
    lo, hi = point + np.quantile(em if better else ef, [.1, .9])
    verdict = "Use" if lo > 0 else "Avoid" if hi < 0 else "Uncertain: test small"
    pct = lambda x: f"{np.expm1(x):+.0%}"
    rows.append({"Topic": topic, "Verdict": verdict, "Expected": pct(point),
                 "80% range": f"{pct(lo)} to {pct(hi)}", "Method": "trend" if better else "recent average",
                 "Past weeks tested": len(em)})

st.dataframe(pd.DataFrame(rows), hide_index=True)
st.caption("Change in views compared with a creator's usual post, for the typical post on each topic.")
st.subheader("Weekly history")
st.line_chart(w[st.multiselect("Topics", list(w.columns), list(w.columns)[:2])])
st.caption("Limits: weekly medians are noisy, ranges come from a short history, and sudden events are not predicted.")

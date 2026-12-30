import re, numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
TOPICS = {"sunscreen": "skincare", "skin": "skincare", "college": "campus life", "gym": "fitness",
          "phone": "tech", "snack": "food", "app": "tech"}

def read_goal(text, old):
    """Keyword parser. Swap in an LLM that returns the same dict."""
    g, t = dict(old), text.lower()
    m = re.search(r"(?:₹|rs\.?\s*)?([\d,.]+)\s*(lakh|l\b)", t) or re.search(r"₹\s*([\d,]+)", t)
    if m:
        g["budget"] = float(m[1].replace(",", "")) * (1e5 if m.lastindex == 2 else 1)
    avoid = re.search(r"(?:avoid|no|without) (\w+)", t)
    if avoid: g["avoid"] = g["avoid"] | {TOPICS.get(avoid[1], avoid[1])}
    drop = re.search(r"(?:remove|drop) (c\d+)", t)
    if drop: g["drop"] = g["drop"] | {drop[1].upper()}
    g["topics"] = g["topics"] | ({v for k, v in TOPICS.items() if k in t} - g["avoid"])
    return g

def plan(c, g):
    ok = c[~c.creator_id.isin(g["drop"]) & ~c.topic.isin(g["avoid"])]
    if g["topics"]: ok = ok[ok.topic.isin(g["topics"])]
    if ok.empty: return ok
    value = (ok.mid + ok.low) / 2 * np.where(ok.suspicious, .5, 1)  # penalise doubt
    cap = np.minimum(g["budget"] * .25, g["budget"])
    ub = np.where(ok.price <= cap, 1, 0)
    res = milp(-value.values, constraints=LinearConstraint(ok.price.values, 0, g["budget"]),
               integrality=np.ones(len(ok)), bounds=Bounds(0, ub), options={"time_limit": 5})
    return ok[res.x > .5]

def why_not(cid, c, g, p):
    x = c[c.creator_id == cid]
    if x.empty: return f"{cid} is not in the data."
    x = x.iloc[0]
    if cid in p.creator_id.values: return f"{cid} is already in the plan."
    if cid in g["drop"]: return f"You removed {cid}."
    if x.topic in g["avoid"] or (g["topics"] and x.topic not in g["topics"]): return f"{cid}'s topic ({x.topic}) is outside this brief."
    if x.price > g["budget"] * .25: return f"{cid} would take over 25% of the budget (simulated price ₹{x.price:,.0f})."
    return (f"{cid} gives less for the money: {x.mid:,.0f} likely views at a simulated ₹{x.price:,.0f}"
            + (", and the numbers need checking." if x.suspicious else "."))

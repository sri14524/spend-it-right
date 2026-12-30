import re, json, pandas as pd, streamlit as st
from planner import read_goal, plan, why_not

st.set_page_config(page_title="Spend It Right")
st.title("Where should the money go?")
c = pd.read_csv("candidates.csv")
s = st.session_state
s.setdefault("g", {"budget": 1_000_000.0, "topics": set(), "avoid": set(), "drop": set()})
s.setdefault("started", False); s.setdefault("reply", "")

text = st.chat_input("e.g. Launching a sunscreen for college students, ₹10 lakh")
if text:
    s.g = read_goal(text, s.g); s.started = True
    ask = re.search(r"why not (c\d+)", text.lower())
    s.reply = why_not(ask[1].upper(), c, s.g, plan(c, s.g)) if ask else "Plan updated."
if not s.started:
    st.write("Tell me what you're launching and your budget."); st.stop()

p = plan(c, s.g)
st.info(s.reply)
st.caption(f"Budget ₹{s.g['budget']:,.0f} | Topics: {', '.join(s.g['topics']) or 'all'} | "
           f"Avoiding: {', '.join(s.g['avoid']) or 'nothing'} | Prices are simulated")
if p.empty: st.warning("Nothing fits. Raise the budget or widen the topics."); st.stop()
st.subheader(f"Back {len(p)} creators for ₹{p.price.sum():,.0f}")
st.write(f"Likely views: about {p.mid.sum():,.0f} (sum of each creator's middle estimate).")
for x in p.sort_values("mid", ascending=False).itertuples():
    with st.expander(f"{x.creator_id}: ₹{x.price:,.0f}, {x.low:,.0f} to {x.high:,.0f} views"):
        st.write(f"Middle estimate is {x.mid / x.base:.2f}× their recent median. Topic: {x.topic}, "
                 f"{'rising' if x.trend > 0 else 'not rising'}.")
        if x.suspicious: st.warning("Unusual numbers. Check audience data before paying. This is not an accusation.")
        st.write(f"What would prove this wrong: the post gets under {x.low:,.0f} views.")
st.write("**Given up:** reach from creators over 25% of budget, and topics outside the brief.")
st.caption("Try: “Cut the budget to ₹6,00,000”, “Why not C001?”, “Remove C002”, “Avoid food”.")
with st.expander("How well does the model do?"):
    st.json(json.load(open("report.json")))
if st.button("Approve plan"):
    s.approved = True
if s.get("approved"):
    st.success("Approved. Download the current plan below.")
    st.download_button("Download plan", p[["creator_id", "price", "low", "mid", "high"]].to_csv(index=False), "plan.csv")

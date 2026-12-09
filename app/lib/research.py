"""The team's research question and its answer, with the notebook's numbers. Shown at the top of the opening tab and on
the contagion pages, so the dashboard always answers the question the submission asked.

Research question (submission and notebook cell 1): "Do campus protests spread via measurable provincial and temporal
contagion - where unrest at one university significantly raises protest onset or escalation risk at nearby institutions
within short time windows?"
"""
import streamlit as st

from . import artifacts as art
from .theme import page_link, panel_heading

QUESTION = ("Do campus protests spread via measurable provincial and temporal contagion, where unrest at one university "
            "significantly raises protest onset or escalation risk at nearby institutions within short time windows?")
PROBLEM = ("Sasria, universities, students and SRCs need an evidence-based way to spot high-risk protests before damage "
           "happens, including whether unrest spreads between campuses.")


def _gain(table, name):
    try:
        return float(table.loc[name, "test gain vs national"])
    except (KeyError, TypeError):
        return None


def answer_lines() -> list[tuple[str, str]]:
    """(part, plain answer) pairs, each with the number that backs it; parts not exported yet are left out."""
    h = art.manifest().get("headline", {})
    lines = []
    if "after_before_destructive_same" in h:
        lines.append(("Temporal: in the days after a protest?",
                      f"<b>No.</b> Protest activity is the same in the week before and the week after a destructive protest "
                      f"(after ÷ before = {h['after_before_destructive_same']:.2f}; 1.00 means no change), and the hot-period model fits "
                      f"just as well with time running backwards ({h.get('backward_gain', 0):.0f} vs {h.get('forward_gain', 0):.0f}). "
                      "Model 2c."))
    if art.has("linkage_structures"):
        links = art.table("linkage_structures").set_index("linkage structure")
        size = _gain(links, "Size-aware national (main model)")
        with_province, with_distance = _gain(links, "Size-aware + province"), _gain(links, "Size-aware + distance decay")
        if size is not None and with_province is not None:
            lines.append(("Provincial: to nearby universities?",
                          f"<b>No.</b> Adding which universities share a province to the model changes its forecast of protests it never "
                          f"saw by {with_province - size:+.1f}, and distance by {(with_distance - size) if with_distance is not None else 0:+.1f}, "
                          f"against {size:+.1f} for university size alone. Nearby campuses are no more linked than distant ones. "
                          "Model 2c, provincial test."))
    if "hot_period_days" in h:
        lines.append(("So why do protests bunch together?",
                      f"National hot periods of about <b>{h['hot_period_days']:.0f} days</b> hit many campuses at once, driven by shared "
                      "causes (registration season, funding delays). Destructive protests happen in hotter periods; they do not start them. "
                      "Model 2a."))
    return lines


def show(compact: bool = False, key: str = "panel_research"):
    """The research question and the answer. compact=True: one row for the top of the opening tab."""
    lines = answer_lines()
    with st.container(border=True, key=key):
        if compact:
            text, go = st.columns([5, 1.2], vertical_alignment="center")
            with text:
                verdict = ("<b>Answer: no measurable contagion, temporal or provincial.</b> Protests rise and fall together across the "
                           "country in national hot periods, so this tab watches national pressure first." if lines
                           else "Answer: waiting for the notebook's contagion test (Model 2c).")
                st.markdown(f'<div class="meta" style="font-size:.85rem"><b>Our research question:</b> {QUESTION}</div>'
                            f'<div class="body" style="margin-top:.25rem">{verdict}</div>', unsafe_allow_html=True)
            page_link(go, "views/spread.py", "See the evidence", ":material/arrow_forward:")
            return
        panel_heading(":material/quiz:", "Our research question", QUESTION)
        if not lines:
            art.pending("The answer", "Model 2c (contagion test)")
            return
        for part, text in lines:
            st.markdown(f'<div class="model-line"><span class="chip">{part}</span> {text}</div>', unsafe_allow_html=True)
        st.markdown('<div class="answer" style="margin-top:.6rem"><b>What it means for Sasria:</b> watch national pressure and its '
                    "causes (registration season, NSFAS and funding delays), not neighbouring campuses. That is what the Next wave "
                    "tab does.</div>", unsafe_allow_html=True)

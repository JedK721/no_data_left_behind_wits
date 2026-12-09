"""The notebook's own figures, with a plain-language title and takeaway for each.

Titles and takeaways come from the figure titles in the notebook; numbers come from manifest.json.
A figure that the notebook has not exported is skipped. To add one: export it to artifacts/figures/ and add a row here.
"""
from dataclasses import dataclass

from . import artifacts as art


@dataclass
class Figure:
    file: str                 # stem in artifacts/figures/
    group: str                # section heading on the page
    title: str                # plain-language title
    takeaway: str             # one sentence, may use {headline} numbers
    look_for: str = ""        # what to look at in the picture
    data: str = ""            # "Real data", "Simulated data" or both
    source: str = ""          # notebook cell


MODEL_FIGURES = [
    Figure("model1b_hawkes_timescale", "When do protests come?", "How long does a protest hot period last?",
           "About {hot_period_days:.0f} days: after a burst of protests, activity fades back to normal within roughly a week.",
           "The curve's best point: the time scale that fits the training years best.", "Simulated data", "MODEL 1B"),
    Figure("model1d_hawkes_early_warning", "When do protests come?", "Early warning on days the model never saw",
           "The forecast follows protest hot periods a little more closely than a forecast that knows only the season "
           "(right {early_warning_auc_100} times in 100, against {seasonal_auc_100}).",
           "Where the green forecast rises ahead of a cluster of protests.", "Simulated data", "MODEL 1D"),
    Figure("model1e_spread_structures", "Does protest spread?", "Hot periods are national",
           "University size matters. Distance, province and prestige do not: nearby campuses are no more linked than distant ones.",
           "Only the size-aware bar stands clearly above the rest.", "Simulated data", "MODEL 1E"),
    Figure("model1f_event_study", "Does protest spread?", "Contagion or shared hot periods?",
           "Activity before and after a protest looks the same (after ÷ before = {after_before_destructive_same:.2f}). "
           "Protests share causes; they don't set each other off.",
           "The left and right halves of each curve mirror each other.", "Simulated data", "MODEL 1F"),
    Figure("model2a_escalation_models", "Which protests turn destructive?", "Ranking protests by their risk of turning destructive",
           "The riskiest fifth of protests turned destructive 2.6 times as often as the safest fifth (30% against 12%). "
           "Good for deciding where to look first, not for labelling a single protest.",
           "Left: the bars rise from the safest band to the riskiest. Right: predicted risk matches what happened.", "Simulated data", "MODEL 2A"),
    Figure("model2b_escalation_drivers", "Which protests turn destructive?", "What drives escalation",
           "Engaging students before a protest matters most: it lowers the chance of damage by about {engagement_effect_abs:.0f} "
           "percentage points. Protest size does not.",
           "Green bars lower the risk, red bars raise it, grey bars show no clear effect.", "Simulated data", "MODEL 2B"),
    Figure("model3_university_losses", "Why do some universities lose more?", "Expected yearly loss by university",
           "Universities that lose more mainly protest more often: how often explains {frequency_share:.0%} of the gap.",
           "Right: the dark green 'how often' bars stand far above the others, which sit near the national average.", "Simulated data", "MODEL 3"),
    Figure("model4_bayesian_network", "What is each action worth?", "What happens if stakeholders act before a protest",
           "Mediating every grievance before a protest would save about R{mediation_saving_rm:,.0f} million a year. "
           "Treat it as the size of the prize, not a guarantee.",
           "Left: how conditions and actions feed into damage. Right: the saving from each action.", "Simulated data", "MODEL 4"),
    Figure("model5_actuarial_loss", "How much money is at risk?", "Yearly insured loss: a normal year and a bad year",
           "Expected loss is about R{expected_loss_rm:,.0f} million a year; a bad year that comes once in 200 years costs about "
           "R{var995_rm:,.0f} million.",
           "Right: the spread of simulated years and the 1-in-200 line.", "Simulated data, checked against real episodes", "MODEL 5"),
    Figure("model5b_backtest_sensitivity", "How much money is at risk?", "Would the loss model have predicted years it never saw?",
           "The two real years the model never saw (2024 and 2025) land inside its 90% range. "
           "The bad-year figure grows as more weight goes on real large losses.",
           "Left: red lines = real years the model never saw. Right: the 1-in-200 loss for each weight.", "Simulated data, checked against real episodes", "MODEL 5B"),
    Figure("model5c_university_risk_price", "How much money is at risk?", "What protest risk costs each university",
           "Each university's share of a normal year and of a bad year, and the price per rand insured.",
           "Red bars: universities priced above the national rate.", "Simulated data", "MODEL 5C"),
    Figure("model5d_engagement_discount", "How much money is at risk?", "Engagement as a discount",
           "How much each university's risk price would drop if every grievance were engaged before a protest: from R2 million "
           "a year at the smallest to R69 million at UNISA.",
           "Red bar: price now. Green bar: price with engagement.", "Simulated data", "MODEL 5D"),
    Figure("model6_quantum_actuarial", "Could quantum computing help?", "Quantum versus classical for the same loss question",
           "Quantum needs fewer steps for the same precision, but on today's computers the classical answer is quicker and exact. "
           "Ready for future hardware, not better today.",
           "Left: error for the same number of steps. Middle: classical runs needed to match quantum, and the seconds they take. "
           "Right: quantum's error shrinks faster per step.", "Simulated data", "MODEL 6"),
    Figure("model8_grievance_signals", "Can a message warn of a protest?", "Words or recorded facts?",
           "The facts recorded with a grievance (mainly repeat reports) carry the warning. The words alone are no better than "
           "guessing ({signal_words_auc_100} in 100, where guessing scores 50).",
           "Left: how well each version ranks messages. Right: how often a warning came true.", "Simulated data", "MODEL 8"),
]

STORY_FIGURES = [
    Figure("fig03_pipeline", "1 · The data", "How the data fits together",
           "Real protest records and Sasria's simulated package are cleaned and joined: grievances lead to protests, protests to claims.",
           "", "Real and simulated data", "fig03"),
    Figure("fig02_data_quality_audit", "1 · The data", "What we fixed before analysis",
           "Every cleaning step applied to the data package and how many rows it fixed, led by 19,838 dates converted and "
           "12,230 duplicate rows removed.", "", "Simulated data package", "fig02"),
    Figure("fig01_coverage", "1 · The data", "Protests by university and year",
           "25,000 simulated protests at 26 universities, 2011–2026. Darker cells: more protests. UNISA has by far the most.",
           "", "Simulated data", "fig01"),
    Figure("fig02b_scad_by_year", "2 · Protest in South Africa", "Real protest events in South Africa, by year",
           "Protest events recorded by the Social Conflict Analysis Database (SCAD), 1990–2017, for real-world context.",
           "", "Real data (SCAD)", "fig02b"),
    Figure("fig07_scad_monthly", "2 · Protest in South Africa", "Protest events per month, education highlighted",
           "All protest events each month, with education-related events picked out.", "", "Real data (SCAD)", "fig07"),
    Figure("fig04_swimlane", "2 · Protest in South Africa", "Protest episodes at each university over time",
           "One lane per university, grouped by province. Each dot is a protest episode; colour shows the outcome.",
           "", "Real data", "fig04"),
    Figure("fig05_zoom_triggers", "2 · Protest in South Africa", "#FeesMustFall: protest starts and national triggers",
           "October 2015 to November 2016. Numbered lines mark national events; dots mark when each university's protest began.",
           "", "Real data", "fig05"),
    Figure("fig06_onset_gaps", "2 · Protest in South Africa", "How soon after another university's protest did each one start?",
           "Days between a protest starting and the most recent protest at another university.", "The shaded 7–14 day window.",
           "Real data", "fig06"),
    Figure("fig06b_permutation", "2 · Protest in South Africa", "Is that timing more than chance?",
           "The observed count compared with the counts you get when start dates are shuffled at random.", "", "Real data", "fig06b"),
    Figure("fig02c_grievance_funnel", "3 · From complaint to claim", "From complaint to claim",
           "Of 150,000 grievances, 25,000 (17%) became a protest, 5,000 caused damage and 4,000 led to an insurance claim. "
           "The more often a grievance was reported before, the likelier a protest: about 12% with no earlier reports, "
           "about half with 8 or more.", "", "Simulated data", "fig02c"),
    Figure("fig08b_who_pays", "3 · From complaint to claim", "Who pays for protest damage?",
           "Of R42.7 billion of damage on campuses, Sasria's obligation is R25.8 billion (60%). The other R16.9 billion (40%) "
           "is carried by the universities themselves.", "", "Simulated data", "fig08b"),
    Figure("fig09b_damage_concentration", "3 · From complaint to claim", "A handful of severe protests drive most of the cost",
           "The cost is concentrated: a small share of protests accounts for most of the damage.", "", "Simulated data", "fig09b"),
    Figure("fig10_claims_lodged_vs_paid", "3 · From complaint to claim", "Claims lodged versus paid",
           "For four universities (UKZN, UL, TUT, UWC): the value claimed from Sasria and how much had been paid at the time of the report.",
           "", "Real data (reported claims)", "fig10"),
    Figure("fig10c_double_exposure", "3 · From complaint to claim", "Least insured and least paid out",
           "The universities with the least insurance also recover the least from their claims.",
           "Red bubbles: above the median on both. Bubble size: total loss claimed.", "Simulated data", "fig10c"),
]


def numbers() -> dict:
    """Headline numbers for the takeaways, with 'out of 100' versions of the AUCs."""
    h = dict(art.manifest().get("headline", {}))
    for key in ("early_warning_auc", "seasonal_auc", "signal_auc", "signal_words_auc"):
        if key in h:
            h[f"{key}_100"] = round(100 * h[key])
    if "engagement_effect_pp" in h:
        h["engagement_effect_abs"] = abs(h["engagement_effect_pp"])
    return h


def available(figures: list[Figure]) -> list[Figure]:
    folder = art.ARTIFACTS / "figures"
    return [f for f in figures if (folder / f"{f.file}.png").exists()]


def takeaway(figure: Figure) -> str:
    try:
        return figure.takeaway.format(**numbers())
    except (KeyError, ValueError):                      # a number not exported yet: keep the sentence, drop the gap
        return figure.takeaway.split("(")[0].split("{")[0].rstrip(" :,") + "."


def unlisted() -> list:
    """Figures the notebook exported that this guide does not describe yet (shown at the end, untitled)."""
    known = {f.file for f in MODEL_FIGURES + STORY_FIGURES}
    folder = art.ARTIFACTS / "figures"
    return sorted(p for p in folder.glob("*.png") if p.stem not in known) if folder.exists() else []


def show(figure: Figure):
    """One figure in its own white panel: wide figures span the panel, tall ones sit beside their explanation."""
    import streamlit as st
    from PIL import Image

    from .theme import panel_heading

    path = art.ARTIFACTS / "figures" / f"{figure.file}.png"
    with Image.open(path) as image:
        aspect = image.width / image.height
    with st.container(border=True, key=f"panel_fig_{figure.file}"):
        if aspect >= 1.8:
            panel_heading(":material/insert_chart:", figure.title, takeaway(figure))
            if figure.look_for:
                st.markdown(f'<div class="look-for"><b>What to look at:</b> {figure.look_for}</div>', unsafe_allow_html=True)
            st.image(str(path), width="stretch")
        else:
            picture, words = st.columns([2.1, 1], gap="large", vertical_alignment="center")
            picture.image(str(path), width="stretch")
            with words:
                panel_heading(":material/insert_chart:", figure.title, takeaway(figure))
                if figure.look_for:
                    st.markdown(f'<div class="look-for"><b>What to look at:</b> {figure.look_for}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="fig-source">{figure.data} · from the notebook ({figure.source}) · '
                    f'hover the picture and use the expand button to see it full screen</div>', unsafe_allow_html=True)

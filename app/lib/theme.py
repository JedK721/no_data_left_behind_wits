"""Colours, chart template and page chrome shared by every page.

Brand colours (exact) are used for interface chrome. Chart series use the nearest steps that pass the
colour-blind validator (dataviz skill): see README "Colours".
"""
import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# Interface chrome: exact brand values
SASRIA_BLACK = "#000000"
SASRIA_GOLD = "#FDB820"
SASRIA_RED = "#EF4036"          # protests and alerts ONLY
NB_GREEN = "#0B3D2E"            # notebook theme
NB_SAGE = "#4F9A7A"
NB_GREY = "#BFBFBF"
INK = "#000000"                 # all dark text is pure black
INK_MUTED = "#000000"           # secondary text: black too, set apart by size only
WHITE = "#FFFFFF"               # all light text and light surfaces are pure white
CREAM = "#F8F3E4"               # page background (not the header)
SURFACE = WHITE
SURFACE_ALT = "#F6F0DE"         # chips and quiet fills
PANEL_BORDER = "#E4DCC3"

# Chart series (validated): fixed order, never cycled
SERIES_GREEN = "#1E7A55"
SERIES_GOLD = "#D4960C"         # low contrast on white -> always direct-labelled
SERIES_RED = "#E5392E"          # destructive / damage / protest
REFERENCE_GREY = "#8C8C86"      # baselines and comparison lines (dashed)

# Sequential heat ramp (single hue: gold) for the province choropleth
HEAT_RAMP = ["#FFF6DC", "#FBE3A3", "#F3C860", "#D4960C", "#9A6A05", "#5E4003"]

pio.templates["dirisa"] = go.layout.Template(
    layout=dict(
        font=dict(family="Inter, Segoe UI, sans-serif", color=INK, size=13),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=[SERIES_GREEN, SERIES_GOLD, SERIES_RED, REFERENCE_GREY],
        xaxis=dict(showgrid=False, linecolor="#CFC8B4", ticks="outside", tickcolor="#CFC8B4", zeroline=False, tickfont=dict(color=INK)),
        yaxis=dict(gridcolor="#EEE8D8", zeroline=False, linecolor="rgba(0,0,0,0)", tickfont=dict(color=INK)),
        hoverlabel=dict(bgcolor="white", bordercolor="#D9D7CF", font=dict(color=INK)),
        legend=dict(orientation="h", yanchor="top", y=-0.22, x=0, bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=10, r=10, t=58, b=10),
        title=dict(font=dict(size=17, color=INK)),
    )
)
pio.templates.default = "plotly_white+dirisa"

CSS = f"""
<style>
.block-container {{ padding-top: 3.2rem; padding-bottom: 2rem; max-width: 1500px; }}
.brand-bar {{ background:{SASRIA_BLACK}; color:white; padding:1.4rem 1.8rem; border-radius:12px; display:flex;
             align-items:center; gap:1.3rem; margin-bottom:.5rem; min-height:7.5rem; }}
.brand-bar .sun {{ width:64px; height:64px; border-radius:50%; flex:none;
    background: radial-gradient(circle at 50% 100%, {SASRIA_RED} 0 30%, #F47B20 31% 55%, {SASRIA_GOLD} 56% 100%); }}
.brand-bar h1 {{ font-size:clamp(1.8rem, 2.6vw, 2.5rem); line-height:1.15; margin:0 0 .3rem 0; padding:0; color:white;
                  font-weight:700; letter-spacing:.005em; }}
.brand-bar .sub {{ font-size:clamp(1rem, 1.2vw, 1.15rem); color:{WHITE}; }}
.brand-bar .tag {{ margin-left:auto; font-size:.85rem; background:{SASRIA_GOLD}; color:{SASRIA_BLACK}; padding:.3rem .8rem;
                   border-radius:999px; font-weight:700; white-space:nowrap; }}
.stripe {{ height:6px; border-radius:3px; margin:-.2rem 0 1.2rem 0;
           background: linear-gradient(90deg, {NB_GREEN} 0 40%, {SASRIA_GOLD} 40% 75%, {SASRIA_RED} 75% 100%); }}
/* cream page body; the header (top bar + black banner) keeps its own colours */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ background:{CREAM}; }}
header[data-testid="stHeader"] {{ background:#FCFCFB; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, [data-testid="stWidgetLabel"] p {{ color:{INK}; }}
/* white panels (st.container(border=True, key="panel_…")) */
div[class*="st-key-panel"] {{ background:{WHITE}; border-color:{PANEL_BORDER} !important; border-radius:12px; }}
.panel-heading {{ display:flex; align-items:center; gap:.5rem; font-size:clamp(1.2rem, 1.5vw, 1.4rem); font-weight:700; color:{INK}; line-height:1.25; }}
.panel-heading .material-symbols-rounded {{ font-family:"Material Symbols Rounded"; font-weight:normal; font-style:normal; font-size:1.6rem; line-height:1; color:{NB_GREEN}; font-feature-settings:"liga"; -webkit-font-feature-settings:"liga"; }}
.panel-sub {{ font-size:.9rem; color:{INK}; margin:.15rem 0 .2rem 0; }}
.kpi {{ box-sizing:border-box; background:{WHITE}; border:1px solid {PANEL_BORDER}; border-radius:12px; padding:.7rem .9rem; min-height:6.6rem;
         margin-bottom:1rem; /* Streamlit pulls markdown up by 1rem; this keeps the card inside its slot */ }}
.kpi .label {{ font-size:.88rem; color:{INK}; font-weight:600; display:flex; align-items:flex-start; justify-content:space-between; gap:.3rem; line-height:1.3; }}
.kpi-row {{ display:grid; grid-template-columns:repeat(var(--cards), minmax(0, 1fr)); gap:1rem; margin-bottom:1rem; }}
.kpi-row .kpi {{ margin-bottom:0; min-height:0; height:100%; }}
@media (max-width: 900px) {{ .kpi-row {{ grid-template-columns:repeat(2, minmax(0, 1fr)); }} }}
.kpi .help {{ display:inline-flex; align-items:center; justify-content:center; width:1rem; height:1rem; border-radius:50%;
             border:1px solid #8C8C86; font-size:.68rem; color:{INK}; cursor:help; flex:none; }}
.kpi .value {{ font-size:clamp(1.4rem, 1.9vw, 1.8rem); font-weight:700; color:{INK}; line-height:1.2; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.kpi .note {{ font-size:.8rem; color:{INK}; line-height:1.3; }}
.map-legend {{ font-size:.82rem; color:{INK}; line-height:1.9; margin:.1rem 0 .3rem 0; }}
.map-legend .key {{ display:inline-flex; align-items:center; gap:.3rem; margin-right:.9rem; white-space:nowrap; }}
.map-legend .swatch {{ width:16px; height:11px; border-radius:2px; border:1px solid #9C9C96; display:inline-block; }}
.map-legend .dot, .map-legend .ring {{ margin-right:0; }}
.border-line {{ display:inline-block; width:18px; height:0; border-top:2px solid #282826; vertical-align:middle; }}
.border-line.dashed {{ border-top-style:dashed; }}
.look-for {{ font-size:.92rem; color:{INK}; margin:.35rem 0 .6rem 0; }}
.fig-source {{ font-size:.8rem; color:{INK}; margin-top:.4rem; }}
div[class*="st-key-panel_fig_"] {{ margin-bottom:.6rem; }}
.model-line {{ font-size:.95rem; color:{INK}; margin:.35rem 0; line-height:1.45; }}
.model-line .chip {{ font-weight:700; min-width:4.6rem; text-align:center; }}
.answer {{ font-size:1.08rem; color:{INK}; margin:.2rem 0 .7rem 0; line-height:1.5; }}
.chips {{ display:flex; flex-wrap:wrap; gap:.3rem; margin:.3rem 0; }}
.chips .chip {{ margin-right:0; }}
.card {{ box-sizing:border-box; background:{WHITE}; border:1px solid {PANEL_BORDER}; border-radius:10px; padding:.7rem .85rem; margin-bottom:1rem; }}
.card.alert {{ border-left:5px solid {SASRIA_RED}; }}
.card.flag {{ border-left:5px solid {SASRIA_GOLD}; }}
.card.calm {{ border-left:5px solid {NB_SAGE}; }}
.card .meta {{ font-size:.8rem; color:{INK}; }}
.card .body {{ font-size:.95rem; margin:.3rem 0; color:{INK}; }}
.chip {{ display:inline-block; font-size:.78rem; padding:.1rem .5rem; border-radius:999px; margin-right:.25rem;
         border:1px solid #DDD9CE; background:{SURFACE_ALT}; color:{INK}; }}
.chip.red {{ background:#FDE7E5; border-color:#F6B9B3; }}
.chip.gold {{ background:#FFF3D1; border-color:#F5D98A; }}
.chip.green {{ background:#E3F1EA; border-color:#B9DCCB; }}
.verdict {{ border-radius:12px; padding:1rem 1.2rem; background:{NB_GREEN}; color:{WHITE}; }}
.verdict * {{ color:{WHITE}; }}
/* section headings: larger and with more room above, same sentence case */
div[data-testid="stMarkdownContainer"] h3 {{ font-size:clamp(1.6rem, 2vw, 1.95rem); font-weight:700; padding-top:1.4rem; padding-bottom:.4rem; }}
div[data-testid="stMarkdownContainer"] h4 {{ font-size:clamp(1.3rem, 1.6vw, 1.55rem); font-weight:700; padding-top:.9rem; padding-bottom:.35rem; }}
div[data-testid="stMarkdownContainer"] .verdict h3 {{ color:{WHITE}; margin:0 0 .3rem 0; padding-top:0; }}
.disclaimer {{ font-size:.78rem; color:{INK}; border-top:1px solid {PANEL_BORDER}; margin-top:1.5rem; padding-top:.5rem; }}
/* maps are locked on South Africa, so the zoom buttons would do nothing */
[data-testid="stDeckGlJsonChartZoomButton"] {{ display:none; }}
.dot {{ display:inline-block; width:.6rem; height:.6rem; border-radius:50%; margin-right:.35rem; vertical-align:middle; }}
.dot.red {{ background:{SASRIA_RED}; }}
.dot.uni {{ background:{WHITE}; border:1.6px solid {INK}; box-sizing:border-box; }}
.dot.gold {{ background:{SASRIA_GOLD}; }}
.dot.green {{ background:{NB_SAGE}; }}
.ring {{ display:inline-block; width:.7rem; height:.7rem; border-radius:50%; border:2px solid {SASRIA_GOLD}; vertical-align:middle; margin-right:.3rem; }}
.pending {{ border:1px dashed #CFC8B4; border-radius:10px; padding:1rem; color:{INK}; background:{WHITE}; }}
</style>
"""


def page_header(title: str, subtitle: str, tag: str = "Sasria SDC 2026"):
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f"""<div class="brand-bar"><div class="sun"></div><div><h1>{title}</h1>
        <div class="sub">{subtitle}</div></div><div class="tag">{tag}</div></div><div class="stripe"></div>""",
                unsafe_allow_html=True)


def kpi_card(label: str, value: str, note: str = "", help: str = "") -> str:
    """HTML for one stat card. `help` shows as a "?" with a plain-language explanation on hover."""
    tip = f'<span class="help" title="{html.escape(help, quote=True)}">?</span>' if help else ""
    return (f'<div class="kpi"><div class="label"><span>{label}</span>{tip}</div><div class="value">{value}</div>'
            f'<div class="note">{note}</div></div>')


def kpi(column, label: str, value: str, note: str = "", help: str = ""):
    column.markdown(kpi_card(label, value, note, help), unsafe_allow_html=True)


def kpi_row(cards: list[str]):
    """Several stat cards in one row that always share the same height (wraps on narrow screens)."""
    st.markdown(f'<div class="kpi-row" style="--cards:{len(cards)}">{"".join(cards)}</div>', unsafe_allow_html=True)


def panel_heading(icon: str, title: str, subtitle: str = ""):
    """Icon + title + one-line explanation at the top of a white panel (like the motor-trade dashboard)."""
    name = icon.removeprefix(":material/").removesuffix(":")
    sub = f'<div class="panel-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(f'<div class="panel-heading"><span class="material-symbols-rounded">{name}</span>{title}</div>{sub}',
                unsafe_allow_html=True)


def page_link(column, page: str, label: str, icon: str = "", help: str = ""):
    """A link to another page; plain text when the page is run on its own (tests) and the menu does not exist."""
    try:
        column.page_link(page, label=label, icon=icon or None, help=help or None)
    except Exception:                                   # StreamlitPageNotFoundError outside st.navigation
        column.markdown(f"**{label}**")


def footer(disclaimer: str = ""):
    """Kept for the pages that call it; shows nothing (the team asked for no disclaimer footer: Sasria supplied the data)."""
    return None


def rgb(hex_colour: str, alpha: int = 255):
    hex_colour = hex_colour.lstrip("#")
    return [int(hex_colour[i:i + 2], 16) for i in (0, 2, 4)] + [alpha]

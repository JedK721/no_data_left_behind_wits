"""Colours, chart template and page chrome shared by every page.

Brand colours (exact) are used for interface chrome. Chart series use the nearest steps that pass the
colour-blind validator (dataviz skill): see README "Colours".
"""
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
INK = "#111111"
INK_MUTED = "#5C5C58"
SURFACE = "#FCFCFB"
SURFACE_ALT = "#F3F1EA"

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
        xaxis=dict(showgrid=False, linecolor="#D9D7CF", ticks="outside", tickcolor="#D9D7CF", zeroline=False),
        yaxis=dict(gridcolor="#ECEAE3", zeroline=False, linecolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="white", bordercolor="#D9D7CF", font=dict(color=INK)),
        legend=dict(orientation="h", yanchor="top", y=-0.22, x=0, bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=10, r=10, t=58, b=10),
        title=dict(font=dict(size=17)),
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
.brand-bar .sub {{ font-size:clamp(1rem, 1.2vw, 1.15rem); color:#D8D6CE; }}
.brand-bar .tag {{ margin-left:auto; font-size:.85rem; background:{SASRIA_GOLD}; color:{SASRIA_BLACK}; padding:.3rem .8rem;
                   border-radius:999px; font-weight:700; white-space:nowrap; }}
.stripe {{ height:6px; border-radius:3px; margin:-.2rem 0 1.2rem 0;
           background: linear-gradient(90deg, {NB_GREEN} 0 40%, {SASRIA_GOLD} 40% 75%, {SASRIA_RED} 75% 100%); }}
.kpi {{ background:white; border:1px solid #E6E3DA; border-radius:10px; padding:.65rem .8rem; height:100%; }}
.kpi .label {{ font-size:.74rem; color:{INK_MUTED}; text-transform:uppercase; letter-spacing:.04em; }}
.kpi .value {{ font-size:1.55rem; font-weight:700; color:{INK}; line-height:1.15; }}
.kpi .note {{ font-size:.76rem; color:{INK_MUTED}; }}
.card {{ background:white; border:1px solid #E6E3DA; border-radius:10px; padding:.7rem .85rem; margin-bottom:.55rem; }}
.card.alert {{ border-left:5px solid {SASRIA_RED}; }}
.card.flag {{ border-left:5px solid {SASRIA_GOLD}; }}
.card.calm {{ border-left:5px solid {NB_SAGE}; }}
.card .meta {{ font-size:.74rem; color:{INK_MUTED}; }}
.card .body {{ font-size:.9rem; margin:.25rem 0; }}
.chip {{ display:inline-block; font-size:.72rem; padding:.08rem .45rem; border-radius:999px; margin-right:.25rem;
         border:1px solid #DDD9CE; background:{SURFACE_ALT}; color:{INK}; }}
.chip.red {{ background:#FDE7E5; border-color:#F6B9B3; }}
.chip.gold {{ background:#FFF3D1; border-color:#F5D98A; }}
.chip.green {{ background:#E3F1EA; border-color:#B9DCCB; }}
.verdict {{ border-radius:12px; padding:1rem 1.2rem; background:{NB_GREEN}; color:white; }}
/* section headings: larger and with more room above, same sentence case */
div[data-testid="stMarkdownContainer"] h3 {{ font-size:clamp(1.6rem, 2vw, 1.95rem); font-weight:700; padding-top:1.4rem; padding-bottom:.4rem; }}
div[data-testid="stMarkdownContainer"] h4 {{ font-size:clamp(1.3rem, 1.6vw, 1.55rem); font-weight:700; padding-top:.9rem; padding-bottom:.35rem; }}
div[data-testid="stMarkdownContainer"] .verdict h3 {{ color:white; margin:0 0 .3rem 0; padding-top:0; }}
.disclaimer {{ font-size:.72rem; color:{INK_MUTED}; border-top:1px solid #E6E3DA; margin-top:1.5rem; padding-top:.5rem; }}
/* maps are locked on South Africa, so the zoom buttons would do nothing */
[data-testid="stDeckGlJsonChartZoomButton"] {{ display:none; }}
.dot {{ display:inline-block; width:.6rem; height:.6rem; border-radius:50%; margin-right:.35rem; vertical-align:middle; }}
.dot.red {{ background:{SASRIA_RED}; }}
.dot.gold {{ background:{SASRIA_GOLD}; }}
.dot.green {{ background:{NB_SAGE}; }}
.ring {{ display:inline-block; width:.7rem; height:.7rem; border-radius:50%; border:2px solid {SASRIA_GOLD}; vertical-align:middle; margin-right:.3rem; }}
.pending {{ border:1px dashed #CFCBBF; border-radius:10px; padding:1rem; color:{INK_MUTED}; background:{SURFACE_ALT}; }}
</style>
"""


def page_header(title: str, subtitle: str, tag: str = "SYNTHETIC DATA · Sasria SDC 2026"):
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f"""<div class="brand-bar"><div class="sun"></div><div><h1>{title}</h1>
        <div class="sub">{subtitle}</div></div><div class="tag">{tag}</div></div><div class="stripe"></div>""",
                unsafe_allow_html=True)


def kpi(column, label: str, value: str, note: str = ""):
    column.markdown(f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div>'
                    f'<div class="note">{note}</div></div>', unsafe_allow_html=True)


def footer(disclaimer: str):
    st.markdown(f'<div class="disclaimer">{disclaimer} · Student project for the DIRISA Student Datathon 2026; '
                f'not an official Sasria product. Every number on this page is read from the notebook\'s exported model outputs.</div>',
                unsafe_allow_html=True)


def rgb(hex_colour: str, alpha: int = 255):
    hex_colour = hex_colour.lstrip("#")
    return [int(hex_colour[i:i + 2], 16) for i in (0, 2, 4)] + [alpha]

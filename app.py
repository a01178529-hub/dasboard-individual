import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Is Your Dealership Ready for Electric?", page_icon="⚡", layout="wide",
                   initial_sidebar_state="collapsed")

# ---------- Paleta ----------
BLUE, NAVY, PALE, ACC = "#174A7E", "#142C3B", "#DCEAF7", "#2675B9"
INK, GREY, LIGHT = "#454B54", "#9AA3AD", "#E9EDF1"
TECH = {"hev": ("HEV", NAVY), "phev": ("PHEV", ACC), "bev": ("BEV", "#8FBCE6")}
DATA = Path(__file__).parent / "data"
FIX = {"Coahuila de Zaragoza": "Coahuila", "Michoacán de Ocampo": "Michoacán",
       "Veracruz de Ignacio de la Llave": "Veracruz"}

st.markdown(f"""<style>
.block-container{{max-width:1180px;padding-top:1.5rem}}
#MainMenu,footer,[data-testid="stSidebar"],[data-testid="collapsedControl"]{{display:none}}
html,body,[class*="css"]{{color:{INK};font-family:Inter,'Helvetica Neue',Arial,sans-serif}}
.hero{{background:{NAVY};color:#fff;padding:5rem 3rem;border-radius:6px}}
.hero h1{{font-size:2.7rem;line-height:1.15;margin:0;color:#fff}}
.hero p{{font-size:1.2rem;color:{PALE};margin:.8rem 0 0}}
.kick{{color:{ACC};font-weight:700;letter-spacing:.12em;font-size:.8rem;margin-top:4.5rem}}
.ch h2{{font-size:2.05rem;line-height:1.2;color:{NAVY};margin:.3rem 0}}
.sub{{color:{INK};font-size:1.05rem;margin:0 0 1rem}}
.kpi{{border-top:3px solid {LIGHT};padding:.7rem 0 .4rem}} .kpi.hl{{border-top-color:{BLUE}}}
.kpi .v{{font-size:2.3rem;font-weight:700;color:{INK}}} .kpi.hl .v{{color:{BLUE}}}
.kpi .l{{font-weight:600}} .kpi .s{{color:{GREY};font-size:.85rem}}
.ins{{border-left:4px solid {BLUE};background:{PALE};padding:.8rem 1.1rem;margin:.5rem 0 1rem;border-radius:2px}}
.ct{{font-weight:700;color:{NAVY};margin:.8rem 0 0}} .cs{{color:{GREY};font-size:.85rem;margin-bottom:.2rem}}
</style>""", unsafe_allow_html=True)


# ---------- Helpers ----------
def chapter(kicker, title, sub):
    st.markdown(f"<div class='ch'><div class='kick'>{kicker}</div><h2>{title}</h2><p class='sub'>{sub}</p></div>",
                unsafe_allow_html=True)


def ctitle(t, s):
    st.markdown(f"<div class='ct'>{t}</div><div class='cs'>{s}</div>", unsafe_allow_html=True)


def insight(t):
    st.markdown(f"<div class='ins'>{t}</div>", unsafe_allow_html=True)


def kpi(label, value, sub="", hl=False):
    st.markdown(f"<div class='kpi {'hl' if hl else ''}'><div class='v'>{value}</div><div class='l'>{label}</div>"
                f"<div class='s'>{sub}</div></div>", unsafe_allow_html=True)


def style(f, h=400):
    f.update_layout(height=h, plot_bgcolor="white", paper_bgcolor="white", font=dict(color=INK, size=13),
                    margin=dict(t=10, b=10, l=10, r=10), showlegend=False, hoverlabel=dict(bgcolor="white"))
    f.update_xaxes(showgrid=False, linecolor=LIGHT)
    f.update_yaxes(gridcolor=LIGHT, zeroline=False)
    return f


def note(f, x, y, text, color=BLUE):
    f.add_annotation(x=x, y=y, text=text, showarrow=False, yshift=16, font=dict(color=color, size=13))


n = lambda x: f"{x:,.0f}"


@st.cache_data
def cargar():
    h = pd.read_csv(DATA / "hibridos.csv")
    h["estado"] = h.estado.replace(FIX)
    return h, pd.read_csv(DATA / "venta_total.csv"), json.load(open(DATA / "mx.json"))


hib, mer, geo = cargar()
ult = int(hib[hib.anio == hib.anio.max()].mes.max())

# ---------- 1. Portada ----------
st.markdown("<div class='hero'><h1>Your next customers are going electric.<br>Is your dealership ready?</h1>"
            "<p>Ten years of hybrid and electric sales in Mexico show where the next wave of buyers is heading.</p></div>",
            unsafe_allow_html=True)

# ---------- Filtros (barra superior) ----------
st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)
c1, c2, c3 = st.columns([2, 2.2, 2])
a0, a1 = c1.slider("Years", 2016, 2026, (2016, 2026))
techs = c2.multiselect("Technology", list(TECH), list(TECH), format_func=lambda k: TECH[k][0])
estados = ["All Mexico"] + sorted(e for e in hib.estado.unique() if e != "No especificado")
estado = c3.selectbox("State (Chapters 1 and 4)", estados)
solo = True  # 2026 only has Jan–Oct, so every year is compared over the same months
if not techs or a0 >= a1:
    st.warning("Select at least one technology and a range of two or more years.")
    st.stop()

pf = lambda d: d[d.mes <= ult] if solo else d
rng = lambda d: pf(d[d.anio.between(a0, a1)])
H, M = rng(hib), rng(mer)
Hs = H if estado == "All Mexico" else H[H.estado == estado]
ann = Hs.groupby("anio")[techs].sum()
ann["tot"] = ann[techs].sum(axis=1)
nat = H.groupby("anio")[["hev", "phev", "bev"]].sum()
mk = M.groupby("anio").unidades.sum()
share = nat[techs].sum(axis=1) / mk * 100
yrs = list(ann.index)
tot0, tot1, totp = ann.tot.iloc[0], ann.tot.iloc[-1], ann.tot.iloc[-2]
mult = tot1 / tot0 if tot0 else 0
plabel = f"Jan–{ult} {a1}" if solo else str(a1)
chg = (tot1 / totp - 1) * 100 if totp else 0
scope = estado if estado != "All Mexico" else "Mexico"
chg_share = nat.loc[a1, ["phev", "bev"]].sum() / nat.loc[a1].sum() * 100

# ---------- 2. Executive Summary ----------
chapter("EXECUTIVE SUMMARY", f"Electrified sales reached {n(tot1)} units in {scope} in {plabel}",
        "Four numbers that frame the story.")
k = st.columns(4)
with k[0]: kpi("Electrified vehicles sold", n(tot1), f"{plabel} · {chg:+.1f}% vs previous year", True)
with k[1]: kpi(f"Growth since {a0}", f"{mult:,.1f}×", f"{n(tot0)} units in {a0}", True)
with k[2]: kpi("Share of new-vehicle market", f"{share.iloc[-1]:.1f}%",
               f"National · {share.iloc[-1] - share.iloc[-2]:+.1f} pts vs previous year", True)
with k[3]: kpi("Plug-in and battery-electric share", f"{chg_share:.0f}%",
               f"Of all electrified sales, national, {a1}")

# ---------- 3. Chapter 1 ----------
chapter("",
        f"Electrified vehicle sales in {scope} " + (f"grew {mult:,.0f}× between {a0} and {a1}" if mult > 1.05
                                                    else f"were {chg:+.0f}% vs the previous year"),
        "Units of hybrid and electric vehicles sold per year. Blue labels show the % change vs the previous year.")
yoy = ann.tot.pct_change().dropna() * 100
f = go.Figure()
for nm, lo, hi, col in [("Before pandemic", 0, 2019, "#FFFFFF"), ("During pandemic", 2020, 2022, "#F1F4F7"),
                        ("After pandemic", 2023, 9999, "#EAF2FA")]:
    x0, x1 = max(lo, a0), min(hi, a1)
    if x0 <= x1:
        f.add_vrect(x0=x0 - .5, x1=x1 + .5, fillcolor=col, line_width=0, layer="below", annotation_text=nm,
                    annotation_position="top left", annotation_font=dict(color=GREY, size=12))
f.add_scatter(x=yrs, y=ann.tot, mode="lines+markers", line=dict(color=GREY, width=3), marker=dict(size=7, color=GREY),
              hovertemplate="%{x}<br><b>%{y:,.0f}</b> units<extra></extra>")
post = [y for y in yrs if y >= 2023]
if post:
    f.add_scatter(x=post, y=ann.tot[post], mode="lines+markers", line=dict(color=BLUE, width=5),
                  marker=dict(size=10, color=BLUE), hovertemplate="%{x}<br><b>%{y:,.0f}</b> units<extra></extra>")
    for y in post:
        if y in yoy.index:
            note(f, y, ann.tot[y], f"<b>{yoy[y]:+.0f}%</b>")
f.update_xaxes(dtick=1, range=[a0 - .5, a1 + .5])
f.update_yaxes(range=[0, ann.tot.max() * 1.18])
st.plotly_chart(style(f, 460), width="stretch")
insight(f"<b style='color:{BLUE}'>Key finding:</b> sales rose from {n(tot0)} to {n(tot1)} units. "
        f"The strongest year was {yoy.idxmax()} ({yoy.max():+.0f}%)"
        + (f"; the only year-over-year declines were {', '.join(str(y) for y in yoy[yoy < 0].index)}." if (yoy < 0).any() else "."))

# ---------- 4. Chapter 2 ----------
s0, s1 = share.iloc[0], share.iloc[-1]
chapter("",
        f"Electrified vehicles went from {s0:.1f}% to {s1:.1f}% of new-vehicle sales",
        "Electrified units as a % of all light vehicles sold in Mexico (national). Blue marks the years of acceleration; labels show the gain in percentage points.")
a, b = st.columns([3, 1.2])
with a:
    sy = list(share.index)
    dpt = share.diff()
    hl = [y >= 2023 for y in sy]
    txt = [f"<b>{share[y]:.1f}%</b><br>{dpt[y]:+.1f} pts" if h and pd.notna(dpt[y]) else f"{share[y]:.1f}%"
           for y, h in zip(sy, hl)]
    f = go.Figure(go.Bar(x=sy, y=share.values, marker_color=[BLUE if h else "#C9D0D7" for h in hl], text=txt,
                         textposition="outside", cliponaxis=False,
                         textfont=dict(color=[BLUE if h else GREY for h in hl], size=12),
                         hovertemplate="%{x}<br><b>%{y:.2f}%</b> of all vehicles sold<extra></extra>"))
    f.update_xaxes(dtick=1)
    f.update_yaxes(ticksuffix="%", range=[0, share.max() * 1.3])
    st.plotly_chart(style(f, 400), width="stretch")
with b:
    kpi(f"Share in {a0}", f"{s0:.1f}%", "Starting point")
    kpi(f"Share in {a1}", f"{s1:.1f}%", f"{s1 - s0:+.1f} pts since {a0}", True)
    kpi("Still not electrified", f"{100 - s1:.0f}%", "Room for growth")
insight(f"<b style='color:{BLUE}'>Key finding:</b> the growth is real, but about {100 - s1:.0f} of every 100 new "
        "vehicles sold are still conventional. The opportunity is as large as the gap.")

# ---------- 5. Chapter 3 ----------
base = pf(hib).groupby("anio")[["hev", "phev", "bev"]].sum().sum(axis=1)
mkt = pf(mer).groupby("anio").unidades.sum()
pc = lambda s, y: (s[y] / s[y - 1] - 1) * 100
chapter("",
        f"In 2020 the total market changed {pc(mkt, 2020):+.0f}% while electrified sales changed {pc(base, 2020):+.0f}%",
        "Year-over-year change, total market vs electrified vehicles, and the monthly electrified share around COVID-19.")
a, b = st.columns(2)
with a:
    ctitle("Electrified sales followed a different trajectory after 2020", "Year-over-year change in units (%)")
    lab = ["2020 vs 2019", "2021 vs 2020"]
    f = go.Figure()
    f.add_bar(y=lab, x=[pc(mkt, 2020), pc(mkt, 2021)], orientation="h", name="Total market", marker_color=GREY,
              text=[f"{pc(mkt, y):+.0f}%" for y in (2020, 2021)], hovertemplate="Total market<br>%{y}<br>%{x:+.1f}%<extra></extra>")
    f.add_bar(y=lab, x=[pc(base, 2020), pc(base, 2021)], orientation="h", name="Electrified", marker_color=BLUE,
              text=[f"{pc(base, y):+.0f}%" for y in (2020, 2021)], hovertemplate="Electrified<br>%{y}<br>%{x:+.1f}%<extra></extra>")
    f.update_layout(barmode="group", xaxis=dict(zeroline=True, zerolinecolor=INK, ticksuffix="%"))
    style(f, 340).update_layout(showlegend=True, legend=dict(orientation="h", y=-0.2))
    f.update_yaxes(autorange="reversed")
    st.plotly_chart(f, width="stretch")
with b:
    ctitle("The electrified share kept climbing through the crisis", "Monthly electrified units as % of all vehicles sold")
    me = hib.groupby(["anio", "mes"])[["hev", "phev", "bev"]].sum().sum(axis=1)
    ms = (me / mer.groupby(["anio", "mes"]).unidades.sum() * 100).dropna().reset_index(name="p")
    ms = ms[ms.anio.between(2019, 2022)]
    ms["d"] = pd.to_datetime(dict(year=ms.anio, month=ms.mes, day=1))
    f = go.Figure()
    f.add_vrect(x0="2020-03-01", x1="2020-06-01", fillcolor=LIGHT, line_width=0, layer="below",
                annotation_text="COVID-19", annotation_font_color=GREY, annotation_position="top left")
    f.add_vrect(x0="2021-01-01", x1="2022-06-01", fillcolor="#F4F6F8", line_width=0, layer="below",
                annotation_text="Chip shortage", annotation_font_color=GREY, annotation_position="top left")
    f.add_scatter(x=ms.d, y=ms.p, mode="lines", line=dict(color=GREY, width=3),
                  hovertemplate="%{x|%b %Y}<br><b>%{y:.1f}%</b> of market<extra></extra>")
    pk = ms.loc[ms.groupby("anio").p.idxmax()]
    f.add_scatter(x=pk.d, y=pk.p, mode="markers+text", marker=dict(size=11, color=BLUE),
                  text=[f"{v:.1f}%" for v in pk.p], textposition="top center", textfont=dict(color=BLUE, size=13),
                  hovertemplate="Yearly peak<br>%{x|%b %Y}<br><b>%{y:.1f}%</b> of market<extra></extra>")
    f.update_yaxes(ticksuffix="%", range=[0, ms.p.max() * 1.2])
    st.plotly_chart(style(f, 340), width="stretch")
insight(f"<b style='color:{BLUE}'>Key finding:</b> in 2020 the overall market changed {pc(mkt, 2020):+.0f}% "
        f"while electrified volumes moved {pc(base, 2020):+.0f}%. Compare the two bars: electrified sales did not simply follow the market.")

# ---------- 6. Chapter 4 ----------
last = ann[techs].iloc[-1]
lead = last.idxmax()
gr = {t: (ann[t].iloc[-1] / ann[t].iloc[-2] - 1) * 100 for t in techs if ann[t].iloc[-2] > 0}
fast = max(gr, key=gr.get) if gr else lead
chapter("",
        f"{TECH[lead][0]} leads in volume, while {TECH[fast][0]} grew fastest in {a1} ({gr.get(fast, 0):+.0f}%)",
        f"Sales by technology in {scope}. HEV = conventional hybrid, PHEV = plug-in hybrid, BEV = battery electric.")
a, b = st.columns([1.6, 1])
with a:
    ctitle("Hybrids lead in volume, and electric technologies follow different paths", "Units sold per year, by technology")
    f = go.Figure()
    for t in techs:
        nm = TECH[t][0]
        col = BLUE if t == "hev" else {"phev": "#7C8691", "bev": "#B8C0C8"}[t]
        f.add_scatter(x=yrs, y=ann[t], mode="lines+markers", name=nm, line=dict(color=col, width=4 if t == "hev" else 3),
                      hovertemplate=nm + "<br>%{x}<br><b>%{y:,.0f}</b> units<extra></extra>")
        note(f, yrs[-1], ann[t].iloc[-1], nm, col)
    f.update_xaxes(dtick=1)
    st.plotly_chart(style(f, 400), width="stretch")
with b:
    ctitle(f"{TECH[lead][0]} makes up {last[lead] / last.sum() * 100:.0f}% of electrified sales", f"Units sold in {plabel}, by technology")
    srt = last.sort_values(ascending=False)
    f = go.Figure(go.Bar(y=[TECH[t][0] for t in srt.index], x=srt.values, orientation="h",
                         marker_color=[BLUE if t == "hev" else GREY for t in srt.index],
                         text=[f"{n(v)}  ({v / last.sum() * 100:.0f}%)" for v in srt.values], textposition="outside",
                         cliponaxis=False, hovertemplate="%{y}<br><b>%{x:,.0f}</b> units<extra></extra>"))
    f.update_yaxes(autorange="reversed")
    f.update_xaxes(range=[0, srt.max() * 1.45], showticklabels=False)
    st.plotly_chart(style(f, 400), width="stretch")
bev_note = ""
if "bev" in techs and ann.bev.iloc[-2] > 0:
    bev_note = f" BEV sales changed {gr['bev']:+.0f}% in {a1} versus the previous year."
insight(f"<b style='color:{BLUE}'>Key finding:</b> {TECH[lead][0]} accounts for {last[lead] / last.sum() * 100:.0f}% of "
        f"electrified units in {a1}.{bev_note} Technologies that do not depend on public charging carry most of the volume.")

# ---------- 7. Chapter 5 ----------
g = H[H.estado != "No especificado"].groupby("estado")[techs].sum().sum(axis=1).sort_values(ascending=False)
top4 = g.head(4).sum() / g.sum() * 100
C4 = ["#0B2A4A", "#174A7E", "#2F86CF", "#8FBCE6"]
rank = {s_: i_ + 1 for i_, s_ in enumerate(g.index[:4])}
chapter("",
        f"Four states account for {top4:.0f}% of electrified vehicle sales",
        f"Units sold by state, {a0}–{a1}, selected technologies.")
a, b = st.columns([1.3, 1])
with a:
    ctitle("Sales cluster around Mexico's largest urban markets", "Top four states, each in its own shade of blue (same colors in the ranking)")
    f = go.Figure(go.Choropleth(geojson=geo, locations=g.index, featureidkey="properties.name",
                                z=[rank.get(s_, 0) for s_ in g.index], zmin=0, zmax=4, customdata=g.values,
                                colorscale=[[0, LIGHT], [.2, LIGHT], [.2, C4[0]], [.4, C4[0]], [.4, C4[1]], [.6, C4[1]],
                                            [.6, C4[2]], [.8, C4[2]], [.8, C4[3]], [1, C4[3]]],
                                marker_line_color="white", showscale=False,
                                hovertemplate="%{location}<br><b>%{customdata:,.0f}</b> units<extra></extra>"))
    f.update_geos(fitbounds="locations", visible=False)
    st.plotly_chart(style(f, 460), width="stretch")
with b:
    ctitle("The top four states stand apart from the rest", "Top 10 states by units sold")
    t10 = g.head(10)
    f = go.Figure(go.Bar(y=t10.index, x=t10.values, orientation="h", text=[n(v) for v in t10.values],
                         marker_color=C4 + [GREY] * 6, hovertemplate="%{y}<br><b>%{x:,.0f}</b> units<extra></extra>"))
    f.update_yaxes(autorange="reversed")
    st.plotly_chart(style(f, 460), width="stretch")
insight(f"<b style='color:{BLUE}'>Key finding:</b> {', '.join(g.index[:3])} and {g.index[3]} concentrate {top4:.0f}% of units. "
        "Outside these markets, electrified adoption is still early.")

# ---------- 8. Chapter 6 ----------
cur = pf(hib[hib.anio == a1]).groupby("estado")[["phev", "bev"]].sum().sum(axis=1)
prv = pf(hib[hib.anio == a1 - 1]).groupby("estado")[["phev", "bev"]].sum().sum(axis=1)
d = (cur - prv).drop("No especificado", errors="ignore").sort_values(ascending=False)
t8 = d.head(8)
chapter("",
        f"{t8.index[0]} added the most plug-in and electric vehicles in {a1}",
        f"Additional plug-in hybrid and battery-electric units sold in {plabel} versus the previous year.")
a, b = st.columns([1.5, 1])
with a:
    ctitle("The fastest-growing demand for chargeable vehicles sits in a few states", "Units added vs previous year, PHEV + BEV")
    KEY = ["México", "Nuevo León", "Ciudad de México"]
    f = go.Figure(go.Bar(y=t8.index, x=t8.values, orientation="h",
                         text=[f"+{n(v)}" if s_ in KEY else "" for s_, v in t8.items()], textposition="outside",
                         cliponaxis=False, marker_color=[BLUE if s_ in KEY else GREY for s_ in t8.index],
                         hovertemplate="%{y}<br><b>+%{x:,.0f}</b> units<extra></extra>"))
    f.update_xaxes(range=[0, t8.max() * 1.2])
    f.update_yaxes(autorange="reversed")
    st.plotly_chart(style(f, 400), width="stretch")
with b:
    kpi("Plug-in and electric units", n(cur.sum()), f"{plabel} · {(cur.sum() / prv.sum() - 1) * 100:+.0f}% vs previous year", True)
    kpi("Top 3 states' contribution", f"{t8.head(3).sum() / d[d > 0].sum() * 100:.0f}%", "Of the national increase")
insight(f"<b style='color:{BLUE}'>Why it matters for a dealership:</b> (1) Hybrids and plug-in hybrids are the entry point "
        "for most buyers. (2) The largest increments come from the same few states, where service and sales capacity pays off first. "
        "(3) Battery-electric growth likely depends on charging along highways, a factor this dashboard cannot measure yet.")

# ---------- 9. Data sources ----------
chapter("DATA SOURCES & LIMITATIONS", "How to read this dashboard with care", "")
st.markdown("""
- **Source:** INEGI, *Registro Administrativo de la Industria Automotriz de Vehículos Ligeros* (RAIAVL): monthly hybrid and electric sales by state (2016–2026) and monthly total vehicle sales.
- **2026 is partial** (January–October). The toggle compares all years over the same months.
- **Market share is national only:** total vehicle sales are not available by state.
- **No charging-infrastructure data is included.** The link between charger availability and BEV sales is a hypothesis supported by the sales pattern, not a proven cause. Price, tariffs and model availability also matter.
- **Technology labels:** the INEGI fields are mapped as HEV (hybrid), PHEV (plug-in hybrid) and BEV (electric).
""")

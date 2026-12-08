"""frontend/chart_style.py - ONE place for all chart styling (light + dark).

Matches the reference dashboard:
  * bar charts  -> thin dark-green bars with rounded tops, no grid
  * line charts -> one thin smooth dark-green line, a dot on the last point, no grid
Everything is Plotly. install() (called from style.inject()) also reroutes
st.bar_chart / st.line_chart / st.area_chart through Plotly, so charts that
Streamlit would draw with its own (ugly) defaults come out in this style too.
It works for st.xxx(...) as well as col.xxx(...) / container.xxx(...).
Needs plotly >= 6 for rounded bar tops (older Plotly: square tops, all else works).
"""
import inspect

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

pio.templates.default = "none"      # never inherit plotly_dark / streamlit templates

FONT = "Plus Jakarta Sans, sans-serif"
BAR_RADIUS = 8          # rounded bar tops
BAR_GAP = 0.7          # bigger = thinner bars
DEFAULT_HEIGHT = 300
_MARK = "cp_styled"     # stamped on a figure once it has been styled

LIGHT = dict(
    INK="#2A302D", INK_HI="#101513", MUTED="#7B847F", PANEL="#FFFFFF",
    GOOD="#1F7A4D", BAD="#D3402F", WARN="#C48A1E",
    MAIN="#1F5A3F", CYCLE=["#1F5A3F", "#6DB58F", "#B9DCC9", "#D9A441", "#D3402F"],
    HOVER="#FFFFFF", HOVER_LINE="rgba(16,21,19,0.12)", ZERO="rgba(16,21,19,0.10)",
)
DARK = dict(
    INK="#D5DDD9", INK_HI="#F2F6F4", MUTED="#8FA098", PANEL="#1C2421",
    GOOD="#5FD3A0", BAD="#FF7A6B", WARN="#E8B84A",
    MAIN="#5FD3A0", CYCLE=["#5FD3A0", "#2F7A58", "#9BE3C2", "#E8B84A", "#FF7A6B"],
    HOVER="#1C2421", HOVER_LINE="rgba(255,255,255,0.14)", ZERO="rgba(255,255,255,0.10)",
)


def _palette():
    return DARK if st.session_state.get("cp_mode") == "dark" else LIGHT


# ---------------------------------------------------------------- colours
def _semantic(c, p):
    """Map any green / red / amber hex to the theme colours; leave the rest alone."""
    if not (isinstance(c, str) and c.startswith("#") and len(c) == 7):
        return c
    r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    if g > r + 30 and g > b:
        return p["GOOD"]
    if r > 200 and g > 140 and b < 110:
        return p["WARN"]
    if r > g + 40 and r > b + 40:
        return p["BAD"]
    return c


def _recolor(color, p):
    if color is None:
        return None
    if isinstance(color, (list, tuple)):
        return [_semantic(c, p) for c in color]
    return _semantic(color, p)


def _rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return f"rgba(31,90,63,{alpha})"
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


# ---------------------------------------------------------------- the style
def style_fig(fig, height=None, stepped=False, recolor=True, end_dot=True, **_ignored):
    """Apply the theme to a Plotly figure and return it (use the return value).

    stepped  -> line charts become stairs instead of smooth curves
    recolor  -> greens/reds/ambers snap to the theme palette
    end_dot  -> a dot on the last point of every line
    (old arguments such as blocks / pixel_bars / highlight / stripes are accepted and ignored)
    """
    p = _palette()
    has_title = bool(getattr(fig.layout.title, "text", None))
    multi = len(fig.data) > 1
    fig.update_layout(
        template=None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=p["INK"], size=12),
        colorway=p["CYCLE"],
        margin=dict(l=18, r=18, t=(52 if (has_title or multi) else 22), b=16),
        autosize=True,
        bargap=BAR_GAP,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=12, color=p["MUTED"]),
                    orientation="h", y=1.14, x=0),
        hoverlabel=dict(bgcolor=p["HOVER"], bordercolor=p["HOVER_LINE"],
                        font=dict(family=FONT, color=p["INK_HI"], size=13)),
        title_font=dict(family=FONT, size=15, color=p["INK_HI"]),
        width=None,
        height=height or fig.layout.height or DEFAULT_HEIGHT,
    )
    try:
        fig.update_layout(barcornerradius=BAR_RADIUS)
    except ValueError:
        pass    # older Plotly: square bar tops

    horiz = any(t.type == "bar" and t.orientation == "h" for t in fig.data)
    axis = dict(
        zeroline=False, showline=False, ticks="", showgrid=False,
        tickfont=dict(family=FONT, size=11, color=p["MUTED"]),
        title_font=dict(family=FONT, size=11, color=p["MUTED"]),
        automargin=True,
    )
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    # a single hairline where the bars start, nothing else
    base = dict(zeroline=True, zerolinecolor=p["ZERO"], zerolinewidth=1)
    (fig.update_xaxes if horiz else fig.update_yaxes)(**base)

    bars = [t for t in fig.data if t.type == "bar"]
    lines = [t for t in fig.data if t.type == "scatter" and t.mode and "lines" in t.mode]

    for i, tr in enumerate(bars):
        mc = tr.marker.color
        if isinstance(mc, (list, tuple)) or (mc is not None and not isinstance(mc, str)):
            color = _recolor(list(mc), p) if recolor else list(mc)       # per-bar colours (e.g. SHAP)
        elif isinstance(mc, str) and recolor:
            color = _recolor(mc, p)
        elif len(bars) == 1:
            color = p["MAIN"]
        else:
            color = p["CYCLE"][i % len(p["CYCLE"])]
        tr.update(marker_color=color, marker_line_width=0, marker_pattern_shape="")

    last_dots = []
    for i, tr in enumerate(lines):
        col = tr.line.color if (tr.line and tr.line.color) else (
            p["MAIN"] if len(lines) == 1 else p["CYCLE"][i % len(p["CYCLE"])])
        col = _recolor(col, p) if recolor else col
        if not isinstance(col, str):
            col = p["MAIN"]
        tr.update(line_width=2.2, line_color=col, mode="lines")
        tr.update(line_shape="hv" if stepped else "spline")
        if not stepped:
            tr.update(line_smoothing=1.1)
        if tr.fill and tr.fill != "none" and col.startswith("#"):
            tr.update(fillcolor=_rgba(col, 0.10))
        xs, ys = list(tr.x if tr.x is not None else []), list(tr.y if tr.y is not None else [])
        if end_dot and xs and ys:
            last_dots.append(go.Scatter(
                x=[xs[-1]], y=[ys[-1]], mode="markers", showlegend=False, hoverinfo="skip",
                marker=dict(size=9, color=col, line=dict(width=0)),
            ))
    for d in last_dots:
        fig.add_trace(d)
    if len(bars) + len(lines) <= 1:
        fig.update_layout(showlegend=False)     # one series: no legend needed
    if lines:
        fig.update_layout(hovermode="x unified" if len(lines) > 1 else "closest")

    fig.update_layout(meta=_MARK)       # so it is never styled twice
    return fig


def _is_styled(fig):
    try:
        return fig.layout.meta == _MARK
    except Exception:
        return False


# ---------------------------------------------------------------- st.bar_chart / line_chart / area_chart -> Plotly
def _native_fig(kind, data, x=None, y=None, horizontal=False, stack=None, color=None,
                x_label=None, y_label=None, **_ignored):
    if data is None:
        return None
    df = data if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
    if isinstance(color, str) and not color.startswith("#") and color in df.columns:
        return None                     # "colour by column" -> let Streamlit handle it
    xs = df[x] if x else df.index
    if y is None:
        ycols = [c for c in df.columns if c != x and pd.api.types.is_numeric_dtype(df[c])]
    else:
        ycols = [y] if isinstance(y, str) else list(y)
    if not ycols:
        return None
    colors = [color] if isinstance(color, str) else (list(color) if color else [])
    fig = go.Figure()
    for i, c in enumerate(ycols):
        kw = {"name": str(c)}
        if i < len(colors):
            kw["marker_color" if kind == "bar" else "line_color"] = colors[i]
        if kind == "bar":
            fig.add_bar(x=df[c] if horizontal else xs, y=xs if horizontal else df[c],
                        orientation="h" if horizontal else "v", **kw)
        else:
            fig.add_scatter(x=xs, y=df[c], mode="lines",
                            fill="tozeroy" if (kind == "area" and i == 0) else ("tonexty" if kind == "area" else None),
                            **kw)
    if kind == "bar":
        fig.update_layout(barmode="relative" if stack in (None, True, "normalize", "center", "layered") and len(ycols) > 1 else "group")
    if len(ycols) == 1:
        fig.update_layout(showlegend=False)
    if x_label:
        fig.update_xaxes(title_text=x_label)
    if y_label:
        fig.update_yaxes(title_text=y_label)
    return fig


# ---------------------------------------------------------------- patching
_ORIG = {}
_FUNC = {"bar_chart": "bar", "line_chart": "line", "area_chart": "area"}


def _draw(self, fig, args, kwargs, height=None):
    """Draw a styled figure through the ORIGINAL plotly_chart."""
    plot = _ORIG["plotly_chart"]
    params = inspect.signature(plot).parameters
    kwargs = dict(kwargs)
    kwargs.setdefault("config", {"displayModeBar": False})
    if "theme" in params:
        kwargs.setdefault("theme", None)
    if "width" in params:
        if "use_container_width" not in kwargs:
            kwargs.setdefault("width", "stretch")
    elif "use_container_width" in params:
        kwargs.setdefault("use_container_width", True)
    return plot(self, fig, *args, **kwargs)


def _plotly_chart(self, figure_or_data, *args, **kwargs):
    if isinstance(figure_or_data, go.Figure) and not _is_styled(figure_or_data):
        figure_or_data = style_fig(figure_or_data)
    return _draw(self, figure_or_data, args, kwargs)


def _make_native(name):
    kind = _FUNC[name]

    def native(self, data=None, *args, **kwargs):
        fig = None
        try:
            fig = _native_fig(kind, data, **kwargs)
        except Exception:
            fig = None
        if fig is None:
            return _ORIG[name](self, data, *args, **kwargs)
        height = kwargs.get("height")
        fig = style_fig(fig, height=height if isinstance(height, int) else None)
        return _draw(self, fig, (), {})
    return native


def _set_matplotlib_style():
    try:
        import matplotlib as mpl
    except Exception:
        return
    p = _palette()
    edge = "#3A4540" if p is DARK else "#D9DFDB"      # matplotlib does not accept rgba() strings
    try:
        _apply_mpl(mpl, p, edge)
    except Exception:
        pass        # chart styling must never break the app


def _apply_mpl(mpl, p, edge):
    mpl.rcParams.update({
        "font.family": "sans-serif", "font.size": 10,
        "figure.facecolor": "none", "axes.facecolor": "none", "savefig.transparent": True,
        "axes.edgecolor": edge, "axes.labelcolor": p["MUTED"],
        "xtick.color": p["MUTED"], "ytick.color": p["MUTED"], "text.color": p["INK"],
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.grid": False, "axes.prop_cycle": mpl.cycler(color=p["CYCLE"]),
    })


def install():
    """Make EVERY chart call in the app use this style. Safe to call on every rerun."""
    _set_matplotlib_style()                 # colours follow light/dark, so refresh each run
    if getattr(DeltaGenerator, "_cp_charts", False):
        return
    for name in ("plotly_chart", "bar_chart", "line_chart", "area_chart"):
        _ORIG[name] = getattr(DeltaGenerator, name)
    DeltaGenerator.plotly_chart = _plotly_chart
    for name in _FUNC:
        setattr(DeltaGenerator, name, _make_native(name))
    # module-level st.xxx were bound to the main DeltaGenerator at import time
    main = getattr(st, "_main", None)
    if main is not None:
        st.plotly_chart = lambda *a, **k: _plotly_chart(main, *a, **k)
        for name in _FUNC:
            setattr(st, name, (lambda n: (lambda *a, **k: getattr(DeltaGenerator, n)(main, *a, **k)))(name))
    DeltaGenerator._cp_charts = True


def show(fig, **kw):
    """Style a figure and draw it. Kept so existing show(fig) calls still work."""
    install()
    st.plotly_chart(style_fig(fig, **kw))
"""
Atlas de Rotas — Ticket to Ride
================================================================
Aplicação Streamlit que transforma os tabuleiros de Ticket to Ride
(Alemanha e América do Norte) em um "atlas ferroviário" interativo,
desenhado sobre um mapa Folium real (coordenadas geográficas).

Estrutura de dados esperada — igual ao notebook original:
    ./data/ticket_to_ride_germany.csv
    ./data/ticket_to_ride_north_america.csv
Colunas: Origem, Destino, Cor, Custo

Para rodar:
    pip install -r requirements.txt
    streamlit run app.py
"""

import io
import math
import random
from collections import defaultdict

import folium
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

# ======================================================================
# 1. TOKENS DE DESIGN — "Night Atlas" (tema escuro) / "Day Atlas" (claro)
# ======================================================================

INK          = "#0E1626"   # fundo principal (tema escuro)
PANEL        = "#152238"   # cartões
PANEL_2      = "#1B2A45"   # cartões secundários / hover
BRASS        = "#C9A24B"   # dourado de sinalização ferroviária
BRASS_DIM    = "#8C7333"
IVORY        = "#F3EEE1"   # texto principal sobre fundo escuro
MIST         = "#93A4C2"   # texto secundário

PARCHMENT      = "#EAE2CB"  # fundo (tema claro)
PARCHMENT_PANE = "#F7F2E4"
INK_TXT        = "#25324A"
MIST_LIGHT     = "#5B6B85"

RAIL_COLORS = {
    "Todos": "#9AA5B1", "Cinza": "#9AA5B1", "Cinzento": "#9AA5B1",
    "Verde": "#2F8F57",
    "Preto": "#1B1B1B", "Preta": "#1B1B1B",
    "Rosa": "#E2649A",
    "Amarela": "#D9B23C", "Amarelo": "#D9B23C",
    "Laranja": "#DD7A31",
    "Branca": "#EDEDED", "Branco": "#EDEDED",
    "Vermelha": "#C0392B", "Vermelho": "#C0392B",
    "Azul": "#2E6FBB",
    "Roxa": "#7C4DA6", "Roxo": "#7C4DA6",
}

RESOLUTION_PRESETS = {
    "Boa — 1920 px (tela)": 1920,
    "Alta definição — 3000 px (LinkedIn)": 3000,
    "Ultra / impressão — 6000 px": 6000,
}

FONT_CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;600;700&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
"""

# ======================================================================
# 2. CONFIGURAÇÃO DOS TABULEIROS (coordenadas geográficas lon/lat)
# ======================================================================

GERMANY_COORDS = {
    'Kiel': (10.12, 54.32), 'Rostock': (12.14, 54.09), 'Schwerin': (11.40, 53.63),
    'Hamburg': (9.99, 53.55), 'Bremen': (8.80, 53.07), 'Bremerhaven': (8.60, 53.54),
    'Emden': (7.20, 53.36),
    'Hanover': (9.73, 52.37), 'Berlin': (13.40, 52.52), 'Magdeburg': (11.62, 52.12),
    'Munster': (7.62, 51.96),
    'Dortmund': (7.46, 51.51), 'Essen': (7.01, 51.45), 'Dusseldorf': (6.77, 51.22),
    'Koln': (6.96, 50.93), 'Kassel': (9.47, 51.31), 'Leipzig': (12.37, 51.33),
    'Dresden': (13.73, 51.05), 'Erfurt': (11.02, 50.98), 'Chemnitz': (12.92, 50.83),
    'Koblenz': (7.60, 50.36),
    'Frankfurt': (8.68, 50.11), 'Mainz': (8.24, 49.99), 'Wurzburg': (9.95, 49.79),
    'Nurnberg': (11.07, 49.45), 'Regensburg': (12.10, 49.02), 'Mannheim': (8.46, 49.48),
    'Karlsruhe': (8.40, 49.00), 'Saarbrucken': (6.99, 49.24), 'Stuttgart': (9.18, 48.77),
    'Ulm': (9.99, 48.39), 'Augsburg': (10.89, 48.37), 'Munchen': (11.58, 48.13),
    'Lindau': (9.68, 47.54), 'Freiburg': (7.85, 47.99), 'Konstanz': (9.17, 47.66),
    # Países vizinhos
    'Dinamarca': (10.0, 55.0), 'França': (6.2, 49.0), 'Suiça': (9.0, 47.1),
    'Austria': (12.8, 47.8), 'Holanda': (5.9, 51.8),
}

NA_COORDS = {
    'Vancouver': (-123.12, 49.28), 'Calgary': (-114.07, 51.04), 'Winnipeg': (-97.13, 49.89),
    'Seattle': (-122.33, 47.60), 'Portland': (-122.67, 45.52), 'Helena': (-112.03, 46.59),
    'Sault St. Marie': (-84.33, 46.52), 'Montreal': (-73.57, 45.50), 'Toronto': (-79.38, 43.65),
    'Duluth': (-92.10, 46.78), 'Omaha': (-95.93, 41.25), 'Denver': (-104.99, 39.73),
    'Salt Lake City': (-111.89, 40.76), 'San Francisco': (-122.41, 37.77),
    'Los Angeles': (-118.24, 34.05), 'Las Vegas': (-115.13, 36.16), 'Phoenix': (-112.07, 33.44),
    'Santa Fe': (-105.93, 35.68), 'El Paso': (-106.48, 31.76), 'Kansas City': (-94.57, 39.09),
    'Oklahoma City': (-97.51, 35.46), 'Dallas': (-96.79, 32.77), 'Houston': (-95.36, 29.76),
    'Chicago': (-87.62, 41.87), 'Saint Louis': (-90.19, 38.62), 'Little Rock': (-92.28, 34.74),
    'New Orleans': (-90.07, 29.95), 'Pittsburg': (-79.99, 40.44), 'Nashville': (-86.78, 36.16),
    'Atlanta': (-84.38, 33.74), 'Boston': (-71.05, 42.36), 'New York': (-74.00, 40.71),
    'Washington': (-77.03, 38.90), 'Raleigh': (-78.63, 35.77), 'Charleston': (-79.93, 32.77),
    'Miami': (-80.19, 25.76),
}

NA_CANADIAN_CITIES = {
    'Vancouver', 'Calgary', 'Winnipeg', 'Sault St. Marie', 'Montreal', 'Toronto',
}

BOARDS = {
    "alemanha": {
        "label": "🇩🇪 Alemanha",
        "csv": "./data/ticket_to_ride_germany.csv",
        "coords": GERMANY_COORDS,
        "special_nodes": {'Dinamarca', 'França', 'Suiça', 'Austria', 'Holanda'},
        "special_label": "País vizinho",
        "center": (51.0, 10.3),
        "zoom": 6,
        "typo_fix": {},
    },
    "america_norte": {
        "label": "🌎 América do Norte",
        "csv": "./data/ticket_to_ride_north_america.csv",
        "coords": NA_COORDS,
        "special_nodes": NA_CANADIAN_CITIES,
        "special_label": "Cidade canadense",
        "center": (43.5, -97.0),
        "zoom": 4,
        # correção de um erro de digitação comum na base original
        "typo_fix": {"Saint Pauls": "Saint Louis"},
    },
}

# ======================================================================
# 3. CARREGAMENTO DE DADOS E CONSTRUÇÃO DO GRAFO
# ======================================================================

def load_routes(board_cfg: dict) -> pd.DataFrame:
    """Lê o CSV de rotas do tabuleiro e aplica pequenas correções de dados."""
    df = pd.read_csv(board_cfg["csv"])
    # descarta linhas sem origem/destino (célula vazia na planilha)
    df = df.dropna(subset=["Origem", "Destino"]).copy()
    df["Origem"] = df["Origem"].astype(str).str.strip()
    df["Destino"] = df["Destino"].astype(str).str.strip()
    df["Cor"] = df["Cor"].astype(str).str.strip()
    # Custo pode vir vazio/NaN ou como texto em bases digitadas à mão;
    # convertemos para número e tratamos valores ausentes como 0.
    df["Custo"] = pd.to_numeric(df["Custo"], errors="coerce").fillna(0).astype(int)
    for wrong, right in board_cfg["typo_fix"].items():
        df["Origem"] = df["Origem"].replace(wrong, right)
        df["Destino"] = df["Destino"].replace(wrong, right)
    return df


def build_graph(df: pd.DataFrame, board_cfg: dict):
    """Monta o MultiGraph das rotas e resolve a posição (lon, lat) de cada nó."""
    G = nx.MultiGraph()
    coords = board_cfg["coords"]

    for city in coords:
        G.add_node(city)

    for _, row in df.iterrows():
        origem, destino = row["Origem"], row["Destino"]
        cor_nome = row["Cor"]
        cor_hex = RAIL_COLORS.get(cor_nome, "#9AA5B1")
        custo = row["Custo"]
        G.add_edge(origem, destino, custo=custo, cor_nome=cor_nome, cor_hex=cor_hex)

    pos = {}
    missing = []
    for node in G.nodes():
        if node in coords:
            pos[node] = coords[node]
        else:
            # posição determinística (mesma semente por nome) para não "pular" a cada rerun
            rnd = random.Random(node)
            pos[node] = (rnd.uniform(-125, 14), rnd.uniform(25, 55))
            missing.append(node)

    return G, pos, missing


def compute_stats(G: nx.MultiGraph) -> dict:
    edges = list(G.edges(data=True))
    degrees = dict(G.degree())
    active_nodes = [n for n, d in degrees.items() if d > 0]
    hub = max(degrees, key=degrees.get) if degrees else "—"
    total_cost = sum(d.get("custo", 0) for _, _, d in edges)
    longest = max(edges, key=lambda e: e[2].get("custo", 0)) if edges else None
    colors_used = sorted({d["cor_nome"] for _, _, d in edges})
    return {
        "n_cidades": len(active_nodes),
        "n_rotas": len(edges),
        "custo_total": int(total_cost),
        "hub": hub,
        "hub_grau": degrees.get(hub, 0),
        "rota_mais_longa": longest,
        "n_cores": len(colors_used),
        "cores_usadas": colors_used,
    }


# ======================================================================
# 4. GEOMETRIA — curvas suaves para rotas paralelas (múltiplas ligações)
# ======================================================================

def bezier_curve(p1, p2, curvature: float, n_points: int = 24):
    """Retorna pontos (lat, lon) de uma curva de Bézier quadrática entre
    p1 e p2 (dados como (lon, lat)), deslocada perpendicularmente por
    `curvature` (fração do comprimento do segmento)."""
    (lon1, lat1), (lon2, lat2) = p1, p2
    mx, my = (lon1 + lon2) / 2, (lat1 + lat2) / 2
    dx, dy = lon2 - lon1, lat2 - lat1
    dist = math.hypot(dx, dy)
    if dist == 0 or curvature == 0:
        return [(lat1, lon1), (lat2, lon2)]
    perp_x, perp_y = -dy / dist, dx / dist
    ctrl_x = mx + perp_x * curvature * dist
    ctrl_y = my + perp_y * curvature * dist
    pts = []
    for i in range(n_points):
        t = i / (n_points - 1)
        x = (1 - t) ** 2 * lon1 + 2 * (1 - t) * t * ctrl_x + t ** 2 * lon2
        y = (1 - t) ** 2 * lat1 + 2 * (1 - t) * t * ctrl_y + t ** 2 * lat2
        pts.append((y, x))
    return pts


def group_parallel_edges(G: nx.MultiGraph):
    groups = defaultdict(list)
    for u, v, data in G.edges(data=True):
        groups[tuple(sorted((u, v)))].append((u, v, data))
    return groups


# ======================================================================
# 5. CONSTRUÇÃO DO MAPA FOLIUM
# ======================================================================

MAP_CSS_TEMPLATE = """
<style>
.city-label {{
    font-family: 'Inter', sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: {text_color};
    background: {label_bg};
    border: 1px solid {label_border};
    border-radius: 4px;
    padding: 1px 6px;
    white-space: nowrap;
    box-shadow: 0 1px 3px rgba(0,0,0,0.35);
    pointer-events: none;
}}
.city-label.special {{
    color: {brass};
    border-color: {brass};
    font-weight: 700;
}}
.cost-badge {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 10px;
    font-weight: 600;
    color: {ink};
    background: {brass};
    border-radius: 50%;
    width: 18px; height: 18px;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.4);
    pointer-events: none;
}}
.leaflet-tooltip.rail-tip {{
    font-family: 'Inter', sans-serif;
    font-size: 12px;
    background: {label_bg};
    color: {text_color};
    border: 1px solid {brass};
    border-radius: 6px;
}}
.atlas-legend {{
    position: fixed;
    bottom: 22px; left: 22px;
    z-index: 9999;
    background: {panel};
    border: 1px solid {brass_dim};
    border-radius: 10px;
    padding: 12px 16px;
    font-family: 'Inter', sans-serif;
    color: {text_color};
    box-shadow: 0 4px 18px rgba(0,0,0,0.45);
    max-width: 220px;
}}
.atlas-legend h4 {{
    font-family: 'Oswald', sans-serif;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-size: 12px;
    color: {brass};
    margin: 0 0 8px 0;
}}
.atlas-legend .item {{
    display: flex; align-items: center; gap: 8px;
    font-size: 12px; margin-bottom: 4px;
}}
.atlas-legend .swatch {{
    width: 16px; height: 4px; border-radius: 2px; flex-shrink: 0;
}}
</style>
"""


def build_map(G, pos, board_cfg, theme, color_filter, show_cost_labels, highlight_city, tile_style):
    dark = theme == "dark"
    ink = INK if dark else INK_TXT
    panel = PANEL if dark else PARCHMENT_PANE
    brass = BRASS
    brass_dim = BRASS_DIM
    text_color = IVORY if dark else INK_TXT
    label_bg = "rgba(21,34,56,0.92)" if dark else "rgba(247,242,228,0.94)"
    label_border = BRASS_DIM if dark else "#B79A55"

    m = folium.Map(
        location=board_cfg["center"],
        zoom_start=board_cfg["zoom"],
        tiles=tile_style,
        control_scale=True,
        prefer_canvas=True,
    )
    m.get_root().html.add_child(folium.Element(FONT_CSS))
    m.get_root().html.add_child(folium.Element(
        MAP_CSS_TEMPLATE.format(
            text_color=text_color, label_bg=label_bg, label_border=label_border,
            brass=brass, ink=ink, panel=panel, brass_dim=brass_dim,
        )
    ))

    special_nodes = board_cfg["special_nodes"]
    groups = group_parallel_edges(G)
    colors_used_hex = set()

    for (a, b), group in groups.items():
        group = [e for e in group if (not color_filter) or (e[2]["cor_nome"] in color_filter)]
        n = len(group)
        if n == 0:
            continue
        curvatures = [0.0] if n == 1 else [
            -0.18 + i * (0.36 / (n - 1)) for i in range(n)
        ]
        for (u, v, data), curv in zip(group, curvatures):
            pts = bezier_curve(pos[u], pos[v], curv)
            is_hl_edge = (not highlight_city) or (highlight_city in (u, v))
            color = data["cor_hex"]
            colors_used_hex.add((data["cor_nome"], color))
            folium.PolyLine(
                pts,
                color=color,
                weight=6 if (highlight_city and is_hl_edge) else 4,
                opacity=0.95 if is_hl_edge else 0.12,
                tooltip=folium.Tooltip(
                    f"<b>{u} → {v}</b><br>Custo: {int(data['custo'])} vagões · {data['cor_nome']}",
                    class_name="rail-tip",
                ),
            ).add_to(m)
            if show_cost_labels and is_hl_edge:
                mid = pts[len(pts) // 2]
                folium.map.Marker(
                    mid,
                    icon=folium.DivIcon(html=f'<div class="cost-badge">{int(data["custo"])}</div>',
                                         icon_size=(18, 18), icon_anchor=(9, 9)),
                ).add_to(m)

    hl_neighbors = set(G.neighbors(highlight_city)) if highlight_city else set()

    for node in G.nodes():
        if node not in pos:
            continue
        lon, lat = pos[node]
        is_special = node in special_nodes
        is_hl = node == highlight_city
        dim = bool(highlight_city) and not is_hl and node not in hl_neighbors
        fill = brass if is_hl else ("#4E6B8C" if is_special else ("#F3EEE1" if dark else "#FFFFFF"))
        folium.CircleMarker(
            location=(lat, lon),
            radius=9 if is_special else (8 if is_hl else 6),
            color=brass if (is_special or is_hl) else ("#39496B" if dark else "#B7A98A"),
            weight=1.8,
            fill=True,
            fill_color=fill,
            fill_opacity=0.35 if dim else 0.95,
            tooltip=folium.Tooltip(f"<b>{node}</b>", class_name="rail-tip"),
        ).add_to(m)
        folium.map.Marker(
            (lat, lon),
            icon=folium.DivIcon(
                html=f'<div class="city-label {"special" if is_special else ""}">{node}</div>',
                icon_size=(0, 0), icon_anchor=(-9, 4),
            ),
        ).add_to(m)

    add_legend(m, sorted(colors_used_hex), board_cfg["special_label"], theme)
    return m


def add_legend(m, colors_used_hex, special_label, theme):
    dark = theme == "dark"
    panel = PANEL if dark else PARCHMENT_PANE
    text_color = IVORY if dark else INK_TXT
    items = "".join(
        f'<div class="item"><span class="swatch" style="background:{hexv}"></span>{nome}</div>'
        for nome, hexv in colors_used_hex
    )
    html = f"""
    <div class="atlas-legend" style="background:{panel};color:{text_color};">
        <h4>Cores das rotas</h4>
        {items}
        <div class="item" style="margin-top:8px;">
            <span class="swatch" style="background:{BRASS};height:10px;border-radius:50%;width:10px;"></span>
            {special_label}
        </div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(html))


# ======================================================================
# 5b. EXPORTAÇÃO EM ALTA DEFINIÇÃO (matplotlib, para o post no LinkedIn)
# ======================================================================

def render_static_figure(G, pos, board_cfg, theme, color_filter, show_cost_labels,
                          highlight_city, board_key, fmt="png", width_px=3000, transparent=False):
    """Renderiza uma versão estática (matplotlib) do atlas, em alta resolução,
    pronta para download e publicação (PNG raster ou SVG/PDF vetorial)."""
    dark = theme == "dark"
    bg = INK if dark else PARCHMENT
    panel = PANEL if dark else PARCHMENT_PANE
    text_color = IVORY if dark else INK_TXT
    mist = MIST if dark else MIST_LIGHT
    brass = BRASS
    node_edge = "#39496B" if dark else "#B7A98A"
    node_face = "#F3EEE1" if dark else "#FFFFFF"

    is_vector = fmt in ("svg", "pdf")
    dpi = 300
    width_in = 16 if is_vector else max(width_px / dpi, 6)

    lons = [p[0] for p in pos.values()]
    lats = [p[1] for p in pos.values()]
    lon_span = max(lons) - min(lons) or 1
    lat_span = max(lats) - min(lats) or 1
    aspect = lon_span / lat_span
    chrome_in = 1.7  # espaço fixo reservado p/ título e créditos (não escala com a resolução)
    height_in = width_in / aspect + chrome_in
    chrome_frac = chrome_in / height_in
    bottom_frac = chrome_frac * 0.32
    top_frac = chrome_frac * 0.68
    map_frac = 1 - bottom_frac - top_frac

    fig = plt.figure(figsize=(width_in, height_in), dpi=dpi)
    fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0.03, bottom_frac, 0.94, map_frac])  # [left, bottom, width, height]
    ax.set_facecolor(bg)

    special_nodes = board_cfg["special_nodes"]
    groups = group_parallel_edges(G)
    colors_used = {}

    for (a, b), group in groups.items():
        filtered = [e for e in group if (not color_filter) or (e[2]["cor_nome"] in color_filter)]
        n = len(filtered)
        if n == 0:
            continue
        curvatures = [0.0] if n == 1 else [-0.18 + i * (0.36 / (n - 1)) for i in range(n)]
        for (u, v, data), curv in zip(filtered, curvatures):
            pts = bezier_curve(pos[u], pos[v], curv, n_points=40)
            xs = [p[1] for p in pts]
            ys = [p[0] for p in pts]
            is_hl = (not highlight_city) or (highlight_city in (u, v))
            colors_used[data["cor_nome"]] = data["cor_hex"]
            ax.plot(
                xs, ys, color=data["cor_hex"],
                linewidth=3.6 if (highlight_city and is_hl) else 2.6,
                alpha=0.95 if is_hl else 0.10,
                solid_capstyle="round", zorder=2,
            )
            if show_cost_labels and is_hl:
                mx, my = xs[len(xs) // 2], ys[len(ys) // 2]
                ax.scatter([mx], [my], s=230, color=brass, zorder=3,
                           edgecolors=bg, linewidths=1.0)
                ax.text(mx, my, str(int(data["custo"])), fontsize=8, fontweight="bold",
                        ha="center", va="center", color=INK, zorder=4, family="monospace")

    hl_neighbors = set(G.neighbors(highlight_city)) if highlight_city else set()

    for node in G.nodes():
        if node not in pos:
            continue
        lon, lat = pos[node]
        is_special = node in special_nodes
        is_hl = node == highlight_city
        dim = bool(highlight_city) and not is_hl and node not in hl_neighbors
        face = brass if is_hl else ("#4E6B8C" if is_special else node_face)
        edge_c = brass if (is_special or is_hl) else node_edge
        size = 260 if is_special else (300 if is_hl else 170)
        ax.scatter([lon], [lat], s=size, c=face, edgecolors=edge_c, linewidths=1.6,
                   alpha=0.35 if dim else 0.95, zorder=5)
        ax.annotate(
            node, (lon, lat), xytext=(6, 5), textcoords="offset points",
            fontsize=10.5 if is_special else 9.5,
            fontweight="bold" if (is_special or is_hl) else "medium",
            color=text_color, alpha=0.3 if dim else 1.0,
            zorder=6,
        )

    ax.set_aspect("equal")
    ax.axis("off")

    # --- legenda de cores ---
    handles = [Line2D([0], [0], color=hexv, lw=5, solid_capstyle="round") for hexv in colors_used.values()]
    labels = list(colors_used.keys())
    if handles:
        leg = ax.legend(
            handles, labels, loc="lower right", frameon=True, fontsize=9.5,
            facecolor=panel, edgecolor=BRASS_DIM, labelcolor=text_color,
            title="Cores das rotas", title_fontsize=10,
        )
        leg.get_title().set_color(brass)

    # --- título / créditos (estilo "boarding pass") ---
    fig.text(0.03, 1 - top_frac * 0.32, "ATLAS FERROVIÁRIO · TICKET TO RIDE", fontsize=13,
             color=brass, family="monospace", fontweight="bold", ha="left", va="top")
    fig.text(0.03, 1 - top_frac * 0.62, board_cfg["label"].split(" ", 1)[-1], fontsize=30,
             color=text_color, fontweight="bold", ha="left", va="top")
    fig.text(0.03, bottom_frac * 0.45,
             f"Cidades ativas: {sum(1 for n in G.nodes() if G.degree(n) > 0)}  ·  "
             f"Rotas: {G.number_of_edges()}  ·  #TicketToRide #DataViz",
             fontsize=9.5, color=mist, family="monospace", ha="left", va="center")

    buf = io.BytesIO()
    save_kwargs = dict(format=fmt, dpi=dpi)
    if transparent:
        save_kwargs["transparent"] = True
    else:
        save_kwargs["facecolor"] = bg
    fig.savefig(buf, **save_kwargs)
    plt.close(fig)
    buf.seek(0)

    filename = f"ticket_to_ride_{board_key}_{theme}.{fmt}"
    return buf, filename


# ======================================================================
# 6. ESTILO DA INTERFACE STREAMLIT
# ======================================================================

def inject_app_css(theme: str):
    dark = theme == "dark"
    bg = INK if dark else PARCHMENT
    panel = PANEL if dark else PARCHMENT_PANE
    panel2 = PANEL_2 if dark else "#EFE7D2"
    text = IVORY if dark else INK_TXT
    mist = MIST if dark else MIST_LIGHT
    border = BRASS_DIM if dark else "#C9B98A"

    st.markdown(FONT_CSS, unsafe_allow_html=True)
    st.markdown(f"""
    <style>
        .stApp {{
            background: {bg};
            color: {text};
        }}
        section[data-testid="stSidebar"] {{
            background: {panel};
            border-right: 1px solid {border};
        }}
        section[data-testid="stSidebar"] * {{
            color: {text} !important;
            font-family: 'Inter', sans-serif;
        }}
        h1, h2, h3 {{
            font-family: 'Oswald', sans-serif !important;
            color: {text} !important;
            letter-spacing: 0.02em;
        }}
        p, span, label, div {{
            font-family: 'Inter', sans-serif;
        }}
        .ttr-hero {{
            border: 1px solid {border};
            border-top: 3px solid {BRASS};
            border-bottom: 3px solid {BRASS};
            padding: 22px 28px;
            margin-bottom: 18px;
            background: linear-gradient(135deg, {panel} 0%, {panel2} 100%);
            border-radius: 6px;
        }}
        .ttr-eyebrow {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            letter-spacing: 0.25em;
            text-transform: uppercase;
            color: {BRASS};
            margin-bottom: 6px;
        }}
        .ttr-title {{
            font-family: 'Oswald', sans-serif;
            font-size: 40px;
            font-weight: 600;
            color: {text};
            margin: 0 0 6px 0;
            letter-spacing: 0.01em;
        }}
        .ttr-subtitle {{
            font-family: 'Inter', sans-serif;
            font-size: 15px;
            color: {mist};
            max-width: 640px;
        }}
        .ttr-kpi {{
            background: {panel};
            border: 1px solid {border};
            border-radius: 8px;
            padding: 14px 16px;
            text-align: left;
        }}
        .ttr-kpi .label {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11px;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: {mist};
        }}
        .ttr-kpi .value {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 30px;
            font-weight: 600;
            color: {BRASS};
            margin-top: 2px;
        }}
        .ttr-kpi .sub {{
            font-family: 'Inter', sans-serif;
            font-size: 12px;
            color: {mist};
            margin-top: 2px;
        }}
        .ttr-map-frame {{
            border: 1px solid {border};
            border-radius: 10px;
            padding: 6px;
            background: {panel};
        }}
        .ttr-footer {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11px;
            color: {mist};
            text-align: center;
            padding: 18px 0 6px 0;
            letter-spacing: 0.05em;
        }}
        div[data-testid="stMetricValue"] {{
            font-family: 'IBM Plex Mono', monospace;
        }}
    </style>
    """, unsafe_allow_html=True)


# ======================================================================
# 7. APLICAÇÃO PRINCIPAL
# ======================================================================

def main():
    st.set_page_config(
        page_title="Atlas de Rotas — Ticket to Ride",
        page_icon="🚂",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    with st.sidebar:
        st.markdown("### 🎟️ Bilheteria")
        board_key = st.selectbox(
            "Tabuleiro",
            options=list(BOARDS.keys()),
            format_func=lambda k: BOARDS[k]["label"],
        )
        theme = st.radio("Estilo do mapa", options=["dark", "light"],
                          format_func=lambda t: "Night Atlas 🌙" if t == "dark" else "Day Atlas ☀️",
                          horizontal=True)
        st.markdown("---")

    board_cfg = BOARDS[board_key]

    try:
        df = load_routes(board_cfg)
    except FileNotFoundError:
        st.error(
            f"Não encontrei **{board_cfg['csv']}**. Verifique se a pasta `data/` "
            "está no mesmo diretório do `app.py`, com o mesmo CSV usado no notebook original."
        )
        st.stop()

    G, pos, missing = build_graph(df, board_cfg)
    stats = compute_stats(G)

    with st.sidebar:
        all_colors = sorted(df["Cor"].unique())
        color_filter = st.multiselect("Cores de rota", options=all_colors, default=all_colors)
        show_cost_labels = st.checkbox("Mostrar custo nas rotas", value=True)
        st.markdown("---")
        city_options = ["— nenhuma —"] + sorted(n for n in G.nodes() if G.degree(n) > 0)
        highlight_choice = st.selectbox("Destacar cidade", options=city_options)
        highlight_city = None if highlight_choice == "— nenhuma —" else highlight_choice
        tile_style = "CartoDB dark_matter" if theme == "dark" else "CartoDB positron"
        st.markdown("---")
        st.caption(
            "Dica para o post: escolha uma cidade-hub em **Destacar cidade**, "
            "tire o print do mapa e conte, nos comentários, por que ela é tão "
            "estratégica no tabuleiro. 🚉"
        )

    inject_app_css(theme)

    st.markdown(f"""
    <div class="ttr-hero">
        <div class="ttr-eyebrow">Atlas Ferroviário · Ticket to Ride</div>
        <div class="ttr-title">{board_cfg['label']}</div>
        <div class="ttr-subtitle">
            Cada rota do tabuleiro, plotada sobre coordenadas geográficas reais —
            um jeito diferente de olhar para a malha do jogo e para a teoria dos grafos
            por trás dele.
        </div>
    </div>
    """, unsafe_allow_html=True)

    k1, k2, k3, k4 = st.columns(4)
    longest = stats["rota_mais_longa"]
    longest_txt = f"{longest[0]} → {longest[1]}" if longest else "—"
    longest_val = int(longest[2]["custo"]) if longest else 0

    for col, label, value, sub in [
        (k1, "Cidades ativas", stats["n_cidades"], "nós conectados no grafo"),
        (k2, "Rotas", stats["n_rotas"], f"{stats['n_cores']} cores em jogo"),
        (k3, "Vagões totais", stats["custo_total"], "soma de todos os custos"),
        (k4, "Rota mais longa", longest_val, longest_txt),
    ]:
        col.markdown(f"""
        <div class="ttr-kpi">
            <div class="label">{label}</div>
            <div class="value">{value}</div>
            <div class="sub">{sub}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    fmap = build_map(G, pos, board_cfg, theme, color_filter, show_cost_labels, highlight_city, tile_style)

    st.markdown('<div class="ttr-map-frame">', unsafe_allow_html=True)
    st_folium(fmap, width=None, height=680, returned_objects=[])
    st.markdown('</div>', unsafe_allow_html=True)

    if missing:
        st.caption(
            "⚠️ Cidades sem coordenada cadastrada (posicionadas aleatoriamente): "
            + ", ".join(missing)
        )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    with st.expander("📸 Exportar imagem em alta definição", expanded=False):
        st.caption(
            "Gera uma versão estática do mapa (com os mesmos filtros e destaque "
            "escolhidos ao lado) pronta para baixar e postar."
        )
        ec1, ec2, ec3 = st.columns([1.1, 1.3, 1])
        with ec1:
            export_format = st.radio(
                "Formato", options=["PNG", "SVG (vetorial)", "PDF (vetorial)"],
            )
        fmt_key = {"PNG": "png", "SVG (vetorial)": "svg", "PDF (vetorial)": "pdf"}[export_format]
        with ec2:
            if fmt_key == "png":
                res_label = st.select_slider(
                    "Resolução", options=list(RESOLUTION_PRESETS.keys()),
                    value="Alta definição — 3000 px (LinkedIn)",
                )
                width_px = RESOLUTION_PRESETS[res_label]
            else:
                width_px = 3000
                st.caption("Formato vetorial: resolução infinita, ideal para impressão.")
        with ec3:
            transparent_bg = st.checkbox("Fundo transparente", value=False)

        buf, filename = render_static_figure(
            G, pos, board_cfg, theme, color_filter, show_cost_labels,
            highlight_city, board_key, fmt=fmt_key, width_px=width_px,
            transparent=transparent_bg,
        )
        mime = {"png": "image/png", "svg": "image/svg+xml", "pdf": "application/pdf"}[fmt_key]
        img_bytes = buf.getvalue()

        st.download_button(
            "⬇️ Baixar imagem",
            data=img_bytes,
            file_name=filename,
            mime=mime,
            width="stretch",
        )
        if fmt_key == "png":
            st.image(img_bytes, caption="Pré-visualização", width="stretch")

    with st.expander("📊 Ver hub de conexões e tabela de rotas"):
        degrees = sorted(
            ((n, d) for n, d in G.degree() if d > 0), key=lambda x: -x[1]
        )[:8]
        deg_df = pd.DataFrame(degrees, columns=["Cidade", "Conexões"])
        c1, c2 = st.columns([1, 2])
        with c1:
            st.markdown("**Top cidades mais conectadas**")
            st.dataframe(deg_df, hide_index=True, width="stretch")
        with c2:
            st.markdown("**Todas as rotas**")
            st.dataframe(
                df[["Origem", "Destino", "Cor", "Custo"]],
                hide_index=True, width="stretch", height=280,
            )

    st.markdown(f"""
    <div class="ttr-footer">
        FEITO COM STREAMLIT + FOLIUM &nbsp;·&nbsp; DADOS: {board_cfg['csv']}
        &nbsp;·&nbsp; #TicketToRide #DataViz #TeoriaDosGrafos
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()

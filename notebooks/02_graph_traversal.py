import marimo

__generated_with = "0.23.16"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    import networkx as nx
    import matplotlib.pyplot as plt
    import numpy as np
    from collections import defaultdict

    return defaultdict, mo, np, nx, pd, plt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Visualização de Malhas

    Este notebook se destina a visualização das malhas ferroviárias dos tabuleiros de Ticket to Ride Alemanha e América do Norte.
    """)
    return


@app.cell
def _(defaultdict, np, nx, pd, plt):
    # --- Carregamento e Preparação ---

    try:
        df = pd.read_csv("./data/ticket_to_ride_germany.csv")
        print("Colunas encontradas no arquivo:", df.columns)
    except FileNotFoundError:
        print("Erro: O arquivo 'ticket_to_ride_germany.csv' não foi encontrado.")
        exit()

    # Mapeamento de cores
    color_map = {
        "Todos": "gray", "Verde": "green", "Preto": "black", "Preta": "black",
        "Rosa": "pink", "Amarela": "gold", "Laranja": "orange", "Branca": "lightgray",
        "Vermelha": "red", "Vermelho": "red", "Azul": "blue",
    }

    # --- COORDENADAS GEOGRÁFICAS (x=lon, y=lat) ---
    city_coordinates = {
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
        'Austria': (12.8, 47.8), 'Holanda': (5.9, 51.8)
    }

    # --- Criação do Grafo ---
    G = nx.MultiGraph()

    for city in city_coordinates.keys():
        G.add_node(city)

    # Adiciona rotas do CSV
    for _, row in df.iterrows():
        origem = row["Origem"].strip()
        destino = row["Destino"].strip()
        cor = color_map.get(str(row["Cor"]).strip(), "gray")
        custo = row["Custo"]

        if origem not in G: G.add_node(origem)
        if destino not in G: G.add_node(destino)

        G.add_edge(origem, destino, custo=custo, cor=cor)

    pos = city_coordinates.copy()
    for node in G.nodes():
        if node not in pos:
            print(f"Aviso: Coordenadas não encontradas para '{node}'. Posicionando aleatoriamente.")
            pos[node] = (np.random.uniform(6, 14), np.random.uniform(47, 55))

    # --- Visualização ---
    plt.figure(figsize=(18, 24))

    country_names = ['Dinamarca', 'França', 'Suiça', 'Áustria', 'Holanda']
    german_cities = [n for n in G.nodes if n not in country_names]
    country_nodes = [n for n in country_names if n in G.nodes]

    nx.draw_networkx_nodes(G, pos, nodelist=german_cities, node_size=600, node_color="lightyellow", edgecolors="black", linewidths=1.0)
    nx.draw_networkx_nodes(G, pos, nodelist=country_nodes, node_size=900, node_color="#aaffaa", edgecolors="black", linewidths=1.2)

    nx.draw_networkx_labels(G, pos, font_size=11, font_weight="bold", font_color="black",
                           bbox=dict(facecolor="white", alpha=0.7, edgecolor="none", boxstyle="round,pad=0.2"))

    parallel_edges = defaultdict(list)
    for u, v, data in G.edges(data=True):
        parallel_edges[tuple(sorted((u, v)))].append((u, v, data))

    edge_labels = {}
    for edge_group in parallel_edges.values():
        if len(edge_group) == 1:
            u, v, data = edge_group[0]
            nx.draw_networkx_edges(G, pos, edgelist=[(u, v)], width=2.5, edge_color=data["cor"], alpha=0.8)
            edge_labels[(u, v)] = data.get("custo", "")
        else:
            rads = np.linspace(-0.15, 0.15, len(edge_group))
            for rad, (u, v, data) in zip(rads, edge_group):
                nx.draw_networkx_edges(G, pos, edgelist=[(u, v)], width=2.5, edge_color=data["cor"], alpha=0.8,
                                       connectionstyle=f"arc3,rad={rad}")
            u_label, v_label, data_label = edge_group[0]
            edge_labels[(u_label, v_label)] = data_label.get("custo", "")

    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=9, font_color="black",
                                 bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", boxstyle="round,pad=0.2"))

    plt.gca().set_aspect("equal", adjustable="box")
    plt.axis("off")
    plt.tight_layout()
    plt.savefig("mapa_ticket_to_ride_alemanha_final.png", format='png', bbox_inches="tight")
    plt.show()
 
    return G, city_coordinates


@app.cell
def _(defaultdict, np, nx, pd, plt):
    # --- 1. Leitura e Preparação dos Dados ---
    try:
        dados_rotas = pd.read_csv("./data/ticket_to_ride_north_america.csv")
    except FileNotFoundError:
        print("Erro: O arquivo 'ticket_to_ride_north_america.csv' não foi encontrado.")
        print("Por favor, certifique-se de que o nome está correto e o arquivo está na mesma pasta.")
        exit()

    # CORREÇÃO DE DADOS: "Saint Pauls" é um erro de digitação comum para "Saint Louis"
    dados_rotas.replace("Saint Pauls", "Saint Louis", inplace=True)

    # Mapeamento de cores
    mapeamento_paleta = {
        "Todos": "gray", "Verde": "green", "Preto": "black", "Branca": "lightgray",
        "Rosa": "pink", "Amarela": "gold", "Laranja": "orange", "Azul": "blue",
        "Vermelha": "red", "Roxa": "purple", "Branco": "lightgray"
    }

    # --- 2. COORDENADAS GEOGRÁFICAS (x=lon, y=lat) ---
    coords_cidades = {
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
        'Miami': (-80.19, 25.76)
    }

    # --- 3. Criação do Grafo ---
    grafo_mapa = nx.MultiGraph()

    for nome_cidade in coords_cidades.keys():
        grafo_mapa.add_node(nome_cidade)

    for _, linha_dados in dados_rotas.iterrows():
        cidade_origem = linha_dados["Origem"].strip()
        cidade_destino = linha_dados["Destino"].strip()
        cor_aresta = mapeamento_paleta.get(str(linha_dados["Cor"]).strip(), "gray")
        peso_custo = linha_dados["Custo"]

        if cidade_origem not in grafo_mapa: grafo_mapa.add_node(cidade_origem)
        if cidade_destino not in grafo_mapa: grafo_mapa.add_node(cidade_destino)
        grafo_mapa.add_edge(cidade_origem, cidade_destino, custo=peso_custo, cor=cor_aresta)

    posicoes_nos = coords_cidades

    # --- 4. Visualização Otimizada ---
    # AUMENTO DO TAMANHO da figura para dar mais espaço aos elementos
    plt.figure(figsize=(28, 19))

    # Nós (um pouco maiores para melhor legibilidade)
    nx.draw_networkx_nodes(grafo_mapa, posicoes_nos, nodelist=grafo_mapa.nodes(),
                           node_size=650, node_color="lightyellow",
                           edgecolors="black", linewidths=1.2)

    # Rótulos (fontes um pouco maiores)
    nx.draw_networkx_labels(grafo_mapa, posicoes_nos, font_size=11, font_weight="bold",
                           bbox=dict(facecolor="white", alpha=0.7, edgecolor="none", boxstyle="round,pad=0.2"))

    # Arestas
    arestas_paralelas = defaultdict(list)
    for no_origem, no_destino, atributos in grafo_mapa.edges(data=True):
        arestas_paralelas[tuple(sorted((no_origem, no_destino)))].append((no_origem, no_destino, atributos))

    rotulos_arestas = {}
    for grupo_arestas in arestas_paralelas.values():
        if len(grupo_arestas) == 1:
            no_origem, no_destino, atributos = grupo_arestas[0]
            nx.draw_networkx_edges(grafo_mapa, posicoes_nos, edgelist=[(no_origem, no_destino)], width=3.0,
                                   edge_color=atributos["cor"], alpha=0.8)
            rotulos_arestas[(no_origem, no_destino)] = atributos.get("custo", "")
        else:
            angulos_curvatura = np.linspace(-0.15, 0.15, len(grupo_arestas))
            for angulo, (no_origem, no_destino, atributos) in zip(angulos_curvatura, grupo_arestas):
                nx.draw_networkx_edges(grafo_mapa, posicoes_nos, edgelist=[(no_origem, no_destino)], width=3.0,
                                       edge_color=atributos["cor"], alpha=0.8,
                                       connectionstyle=f"arc3,rad={angulo}")
            origem_rotulo, destino_rotulo, atributos_rotulo = grupo_arestas[0]
            rotulos_arestas[(origem_rotulo, destino_rotulo)] = atributos_rotulo.get("custo", "")

    # Custos nas arestas
    nx.draw_networkx_edge_labels(grafo_mapa, posicoes_nos, edge_labels=rotulos_arestas,
                                 font_size=10, font_color="black",
                                 bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", boxstyle="round,pad=0.2"))

    # CORREÇÃO DA PROPORÇÃO para evitar o mapa "achatado"
    eixo_grafico = plt.gca()
    eixo_grafico.set_aspect(1.3, adjustable='box')
    eixo_grafico.axis("off")

    plt.tight_layout()
    # AUMENTO DA RESOLUÇÃO da imagem salva
    plt.savefig("mapa_ticket_to_ride_america_final.pdf", format='pdf', bbox_inches="tight")
    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## GIFs: DFS e BFS de Freiburg até Rostock

    Animações mostrando a exploração da malha alemã via busca em profundidade (DFS) e busca em largura (BFS), partindo de Freiburg até alcançar Rostock.
    """)
    return


@app.cell
def _(G, city_coordinates, mo, nx, plt):
    import imageio.v2 as imageio
    import io as _io

    origem_busca = "Freiburg"
    destino_busca = "Rostock"

    def _gerar_gif_busca(grafo, pos, origem, destino, metodo, caminho_saida):
        # --- Registra a ordem de visitação de nós e arestas ---
        visited_nodes_order = []
        visited_edges_order = []

        if metodo == "dfs":
            edges_iter = list(nx.dfs_edges(nx.Graph(grafo), source=origem))
        else:
            edges_iter = list(nx.bfs_edges(nx.Graph(grafo), source=origem))

        visited_nodes_order.append(origem)
        found = origem == destino
        for u, v in edges_iter:
            visited_edges_order.append((u, v))
            visited_nodes_order.append(v)
            if v == destino:
                found = True
                break

        # --- Gera os frames ---
        frames = []
        all_nodes = list(grafo.nodes())
        base_edges = [(u, v) for u, v, _ in grafo.edges(data=True)]

        for i in range(len(visited_nodes_order) + 1):
            nodes_so_far = set(visited_nodes_order[:i])
            edges_so_far = visited_edges_order[:max(0, i - 1)]

            fig, ax = plt.subplots(figsize=(12, 15))

            # todas as arestas em cinza claro, de fundo
            nx.draw_networkx_edges(grafo, pos, edgelist=base_edges, ax=ax,
                                    edge_color="lightgray", width=1.2, alpha=0.6)

            # arestas já percorridas, destacadas
            cor_destaque = "crimson" if metodo == "dfs" else "royalblue"
            nx.draw_networkx_edges(grafo, pos, edgelist=edges_so_far, ax=ax,
                                    edge_color=cor_destaque, width=3.0, alpha=0.9)

            # todos os nós, cinza claro de fundo
            nx.draw_networkx_nodes(grafo, pos, nodelist=all_nodes, ax=ax,
                                    node_size=350, node_color="whitesmoke",
                                    edgecolors="gray", linewidths=0.8)

            # nós já visitados
            nx.draw_networkx_nodes(grafo, pos, nodelist=list(nodes_so_far), ax=ax,
                                    node_size=450, node_color=cor_destaque,
                                    edgecolors="black", linewidths=1.0)

            # origem e destino sempre em destaque
            nx.draw_networkx_nodes(grafo, pos, nodelist=[origem], ax=ax,
                                    node_size=550, node_color="limegreen",
                                    edgecolors="black", linewidths=1.5)
            if destino in nodes_so_far:
                nx.draw_networkx_nodes(grafo, pos, nodelist=[destino], ax=ax,
                                        node_size=550, node_color="gold",
                                        edgecolors="black", linewidths=1.5)

            nx.draw_networkx_labels(grafo, pos, ax=ax, font_size=8, font_weight="bold")

            titulo = "DFS" if metodo == "dfs" else "BFS"
            ax.set_title(f"{titulo}: {origem} → {destino}  (passo {i}/{len(visited_nodes_order)})",
                         fontsize=14, fontweight="bold")
            ax.set_aspect("equal", adjustable="box")
            ax.axis("off")
            plt.tight_layout()

            buf = _io.BytesIO()
            fig.savefig(buf, format="png", dpi=100)
            plt.close(fig)
            buf.seek(0)
            frames.append(imageio.imread(buf))

        # segura alguns frames extra no final, mostrando o resultado
        for _ in range(8):
            frames.append(frames[-1])

        imageio.mimsave(caminho_saida, frames, duration=0.6)
        return caminho_saida, found

    caminho_dfs, achou_dfs = _gerar_gif_busca(G, city_coordinates, origem_busca, destino_busca, "dfs", "./data/gold/dfs_freiburg_rostock.gif")
    caminho_bfs, achou_bfs = _gerar_gif_busca(G, city_coordinates, origem_busca, destino_busca, "bfs", "./data/gold/bfs_freiburg_rostock.gif")

    print(f"DFS salvo em {caminho_dfs} (destino alcançado: {achou_dfs})")
    print(f"BFS salvo em {caminho_bfs} (destino alcançado: {achou_bfs})")

    mo.hstack([mo.image(caminho_dfs, caption="DFS: Freiburg → Rostock"),
               mo.image(caminho_bfs, caption="BFS: Freiburg → Rostock")])
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()

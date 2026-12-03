"""
Analisis de redes: grafo bipartito ponderado municipalidad-proveedor.

Modelo
------
    G = (V, E)
    V = V_M  U  V_P        (municipalidades y proveedores, conjuntos disjuntos)
    E = {(m, p)}           aristas solo entre M y P (grafo bipartito)

El peso de cada arista se define de dos formas complementarias:

  * peso monetario:  w(m,p) = suma de montos adjudicados del proveedor p
                     en la municipalidad m (S/).
  * peso de frecuencia: f(m,p) = numero de adjudicaciones (items) del
                     proveedor p en la municipalidad m.

Ambos miden cosas distintas: el monto refleja intensidad economica y la
frecuencia refleja recurrencia relacional. Se reportan por separado y nunca
se suman entre si.

Las metricas de centralidad se calculan sobre el grafo NO dirigido. La
intermediacion (betweenness) se calcula sin pesos para preservar la
interpretacion topologica clasica; se advierte que un valor alto indica una
posicion puente en la red, no una irregularidad.
"""
from __future__ import annotations

import itertools
from collections import defaultdict

import networkx as nx
import numpy as np
import pandas as pd
from networkx.algorithms import community as nx_comm

from .settings import SEED

PREFIJO_M = "M::"
PREFIJO_P = "P::"


# --------------------------------------------------------------------------
# Construccion
# --------------------------------------------------------------------------
def construir_grafo(df: pd.DataFrame, peso: str = "monto_adjudicado",
                    incluir_aislados: bool = False) -> nx.Graph:
    """Construye el grafo bipartito ponderado municipalidad-proveedor."""
    d = df.copy()
    d = d[d["monto_adjudicado"].notna()]
    G = nx.Graph()
    for ent in d["entidad"].dropna().unique():
        G.add_node(PREFIJO_M + str(ent), tipo="municipalidad", nombre=str(ent))
    for ruc in d["ruc_proveedor"].dropna().unique():
        sub = d[d["ruc_proveedor"] == ruc]
        G.add_node(PREFIJO_P + str(ruc), tipo="proveedor",
                   nombre=str(sub["proveedor"].iloc[0]), ruc=str(ruc))

    agg = (d.groupby(["entidad", "ruc_proveedor"])
           .agg(peso=("monto_adjudicado", "sum"),
                frecuencia=("id_registro", "count"),
                monto_max=("monto_adjudicado", "max"),
                anio_min=("anio", "min"), anio_max=("anio", "max"),
                objetos=("objeto_contractual", lambda s: "|".join(sorted(set(map(str, s))))))
           .reset_index())
    for _, r in agg.iterrows():
        m, p = PREFIJO_M + str(r["entidad"]), PREFIJO_P + str(r["ruc_proveedor"])
        if r["peso"] > 0:
            G.add_edge(m, p, weight=float(r["peso"]), frequency=int(r["frecuencia"]),
                       monto_max=float(r["monto_max"]), anio_min=r["anio_min"],
                       anio_max=r["anio_max"], objetos=r["objetos"])
    if incluir_aislados:
        return G
    return G


def particiones(G: nx.Graph) -> tuple[list, list]:
    m = [n for n, d in G.nodes(data=True) if d.get("tipo") == "municipalidad"]
    p = [n for n, d in G.nodes(data=True) if d.get("tipo") == "proveedor"]
    return m, p


# --------------------------------------------------------------------------
# Metricas globales
# --------------------------------------------------------------------------
def metricas_globales(G: nx.Graph, nombre: str = "global") -> dict:
    m, p = particiones(G)
    n_m, n_p = len(m), len(p)
    e = G.number_of_edges()
    dens_bip = e / (n_m * n_p) if n_m and n_p else 0.0
    comps = list(nx.connected_components(G))
    grande = max(comps, key=len) if comps else set()
    grados = [d for _, d in G.degree()]
    return {
        "red": nombre,
        "nodos": G.number_of_nodes(),
        "municipalidades": n_m,
        "proveedores": n_p,
        "aristas": e,
        "densidad_bipartita": round(dens_bip, 6),
        "componentes_conexas": len(comps),
        "componente_mayor_nodos": len(grande),
        "componente_mayor_pct": round(len(grande) / G.number_of_nodes() * 100, 2)
        if G.number_of_nodes() else 0.0,
        "grado_promedio": round(float(np.mean(grados)) if grados else 0, 3),
        "grado_maximo": int(max(grados)) if grados else 0,
        "grado_mediano": float(np.median(grados)) if grados else 0,
        "proveedores_compartidos": int(sum(1 for n in p if G.degree(n) >= 2)),
        "pct_proveedores_compartidos": round(
            sum(1 for n in p if G.degree(n) >= 2) / n_p * 100, 2) if n_p else 0.0,
    }


def metricas_nodos(G: nx.Graph) -> pd.DataFrame:
    """Tabla de nodos con grado, fuerza, centralidades y comunidad."""
    m, p = particiones(G)
    n_m, n_p = len(m), len(p)
    comps = list(nx.connected_components(G))
    grande = max(comps, key=len) if comps else set()
    H = G.subgraph(grande).copy()

    betweenness = nx.betweenness_centrality(H, normalized=True)
    try:
        closeness = nx.closeness_centrality(H)
    except Exception:
        closeness = {n: np.nan for n in H}

    comunidades = nx_comm.louvain_communities(G, weight="weight", seed=SEED)
    comunidad_id = {}
    for i, c in enumerate(sorted(comunidades, key=len, reverse=True)):
        for n in c:
            comunidad_id[n] = i

    rows = []
    for n, data in G.nodes(data=True):
        tipo = data.get("tipo")
        grado = G.degree(n)
        fuerza = sum(d.get("weight", 0.0) for _, _, d in G.edges(n, data=True))
        freq = sum(d.get("frequency", 0) for _, _, d in G.edges(n, data=True))
        opuesto = n_p if tipo == "municipalidad" else n_m
        rows.append({
            "nodo": n, "tipo": tipo, "nombre": data.get("nombre"),
            "ruc": data.get("ruc", ""),
            "grado": grado,
            "grado_centralidad": round(grado / opuesto, 6) if opuesto else 0.0,
            "fuerza_monto": round(float(fuerza), 2),
            "fuerza_frecuencia": int(freq),
            "betweenness": round(float(betweenness.get(n, 0.0)), 8),
            "closeness": round(float(closeness.get(n, np.nan)), 8)
            if n in closeness else np.nan,
            "comunidad": comunidad_id.get(n, -1),
            "en_componente_mayor": n in grande,
        })
    out = pd.DataFrame(rows)
    return out


def metricas_comunidades(G: nx.Graph) -> tuple[pd.DataFrame, float]:
    """Detecta comunidades (Louvain) y calcula la modularidad."""
    comunidades = nx_comm.louvain_communities(G, weight="weight", seed=SEED)
    Q = nx_comm.modularity(G, comunidades, weight="weight")
    m, p = particiones(G)
    rows = []
    for i, c in enumerate(sorted(comunidades, key=len, reverse=True)):
        sub = G.subgraph(c)
        n_m = sum(1 for n in c if G.nodes[n]["tipo"] == "municipalidad")
        n_p = sum(1 for n in c if G.nodes[n]["tipo"] == "proveedor")
        monto = sum(d.get("weight", 0.0) for *_, d in sub.edges(data=True))
        rows.append({
            "comunidad": i, "nodos": len(c), "municipalidades": n_m,
            "proveedores": n_p, "aristas_internas": sub.number_of_edges(),
            "monto_interno": round(float(monto), 2),
            "densidad_interna": round(
                sub.number_of_edges() / (n_m * n_p), 6) if n_m and n_p else 0.0,
        })
    return pd.DataFrame(rows), float(Q)


def tabla_aristas(G: nx.Graph, df: pd.DataFrame) -> pd.DataFrame:
    """Aristas con atributos y contexto geografico."""
    geo = (df.drop_duplicates("entidad")
           .set_index("entidad")[["provincia", "distrito", "clasificacion_rural"]])
    rows = []
    for u, v, d in G.edges(data=True):
        m = u if u.startswith(PREFIJO_M) else v
        p = v if u.startswith(PREFIJO_M) else u
        ent = m.replace(PREFIJO_M, "")
        ruc = p.replace(PREFIJO_P, "")
        prov = geo.loc[ent, "provincia"] if ent in geo.index else ""
        dist = geo.loc[ent, "distrito"] if ent in geo.index else ""
        rural = geo.loc[ent, "clasificacion_rural"] if ent in geo.index else ""
        rows.append({
            "entidad": ent, "provincia": prov, "distrito": dist,
            "clasificacion_rural": rural,
            "ruc_proveedor": ruc,
            "proveedor": G.nodes[p].get("nombre"),
            "peso_monto": round(float(d.get("weight", 0)), 2),
            "n_adjudicaciones": int(d.get("frequency", 0)),
            "monto_max": round(float(d.get("monto_max", 0)), 2),
            "anio_min": d.get("anio_min"), "anio_max": d.get("anio_max"),
        })
    out = pd.DataFrame(rows)
    if not out.empty:
        tot = out["peso_monto"].sum()
        out["pct_monto_global"] = (out["peso_monto"] / tot * 100).round(4) if tot else 0
        out = out.sort_values("peso_monto", ascending=False).reset_index(drop=True)
    return out


def proveedores_compartidos(df: pd.DataFrame, min_municipalidades: int = 2) -> pd.DataFrame:
    """Proveedores que contratan con dos o mas municipalidades."""
    g = (df.groupby(["ruc_proveedor", "proveedor"])
         .agg(municipalidades=("entidad", "nunique"),
              monto_total=("monto_adjudicado", "sum"),
              adjudicaciones=("id_registro", "count"),
              provincias=("provincia", "nunique"))
         .reset_index())
    g = g[g["municipalidades"] >= min_municipalidades]
    return g.sort_values(["municipalidades", "monto_total"],
                         ascending=False).reset_index(drop=True)


def proyeccion_municipalidades(G: nx.Graph, df: pd.DataFrame) -> pd.DataFrame:
    """Proyeccion municipalidad-municipalidad por proveedores compartidos."""
    m, p = particiones(G)
    pares: dict[tuple, dict] = defaultdict(lambda: {"proveedores": set(), "monto": 0.0})
    for prov in p:
        vecinos = list(G.neighbors(prov))
        for a, b in itertools.combinations(sorted(vecinos), 2):
            pares[(a, b)]["proveedores"].add(prov)
            pares[(a, b)]["monto"] += G[a][prov].get("weight", 0) + G[b][prov].get("weight", 0)
    rows = []
    for (a, b), v in pares.items():
        rows.append({
            "municipalidad_a": a.replace(PREFIJO_M, ""),
            "municipalidad_b": b.replace(PREFIJO_M, ""),
            "proveedores_compartidos": len(v["proveedores"]),
            "monto_conjunto": round(v["monto"], 2),
        })
    return pd.DataFrame(rows).sort_values("proveedores_compartidos",
                                          ascending=False).reset_index(drop=True)


# --------------------------------------------------------------------------
# Evolucion temporal
# --------------------------------------------------------------------------
def evolucion_anual(df: pd.DataFrame) -> pd.DataFrame:
    """Construye la red de cada anio y resume su topologia."""
    rows = []
    for anio, g in df.groupby("anio"):
        if pd.isna(anio):
            continue
        G = construir_grafo(g)
        if G.number_of_edges() == 0:
            continue
        met = metricas_globales(G, nombre=str(int(anio)))
        _, Q = metricas_comunidades(G)
        nodos = metricas_nodos(G)
        top_prov = (nodos[nodos["tipo"] == "proveedor"]
                    .sort_values("grado", ascending=False).head(1))
        met["modularidad"] = round(Q, 4)
        met["comunidades"] = len(set(nodos["comunidad"]))
        met["top_proveedor"] = top_prov["nombre"].iloc[0] if len(top_prov) else ""
        met["top_proveedor_grado"] = int(top_prov["grado"].iloc[0]) if len(top_prov) else 0
        met["grado_promedio_proveedor"] = round(
            nodos.loc[nodos["tipo"] == "proveedor", "grado"].mean(), 3)
        rows.append(met)
    return pd.DataFrame(rows).sort_values("red").reset_index(drop=True)


def centralidad_por_anio(df: pd.DataFrame, top: int = 10) -> pd.DataFrame:
    """Proveedores con mayor grado en cada anio."""
    rows = []
    for anio, g in df.groupby("anio"):
        if pd.isna(anio):
            continue
        G = construir_grafo(g)
        if G.number_of_edges() == 0:
            continue
        nodos = metricas_nodos(G)
        topn = (nodos[nodos["tipo"] == "proveedor"]
                .sort_values(["grado", "fuerza_monto"], ascending=False).head(top))
        for _, r in topn.iterrows():
            rows.append({"anio": int(anio), "proveedor": r["nombre"],
                         "ruc": r["ruc"], "grado": int(r["grado"]),
                         "fuerza_monto": r["fuerza_monto"]})
    return pd.DataFrame(rows)


def resumen_red(df: pd.DataFrame) -> dict:
    """Resumen completo de la red global para reportes y dashboard."""
    G = construir_grafo(df)
    met = metricas_globales(G)
    com, Q = metricas_comunidades(G)
    met["modularidad"] = round(Q, 4)
    met["comunidades"] = int(len(com))
    return met

"""
Generacion de las 20 figuras academicas del proyecto NAHO.

Cada figura se guarda en PNG a 300 dpi dentro de 05_GRAFICOS/<categoria>/.
Todas llevan titulo, fuente de datos y nota metodologica cuando corresponde.
Las figuras de anomalias incluyen la advertencia de que la atipicidad
estadistica NO es prueba de corrupcion ni de fraude.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from .settings import (DIR_GRAFICOS, FIG_DPI, HHI_BAJO, HHI_MEDIO, PALETA,
                       SEED)
from .utils import configure_matplotlib, fmt_int, fmt_soles, footer_fuente

FUENTE = ("Fuente: OSCE/OECE - SEACE, datos abiertos de contrataciones "
          "2021-2025. Elaboracion propia (NAHO).")
NOTA_ANOM = ("Nota: la atipicidad estadistica es una senal para revision; "
             "no constituye prueba de corrupcion ni de fraude.")

plt = configure_matplotlib()


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def _save(fig, ruta) -> str:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=FIG_DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return str(ruta)


def _titulo(ax, titulo: str, subtitulo: str | None = None):
    ax.set_title(titulo, loc="left", pad=14 if subtitulo else 8)
    if subtitulo:
        ax.text(0, 1.02, subtitulo, transform=ax.transAxes, fontsize=9,
                color="#555555", ha="left", va="bottom")


def _pesos(n: int = 20) -> np.ndarray:
    """Barras de ancho decreciente para listas largas."""
    return np.linspace(0.85, 0.45, n)


def _vacio(ax, msg="Sin datos suficientes"):
    ax.text(0.5, 0.5, msg, ha="center", va="center", transform=ax.transAxes,
            fontsize=11, color="#888888")
    ax.set_axis_off()


# --------------------------------------------------------------------------
# 1-6. Descriptivos
# --------------------------------------------------------------------------
def fig01_evolucion_anual(R: dict, out) -> str:
    d = R["por_anio"].copy()
    fig, ax = plt.subplots(figsize=(9, 4.6))
    x = np.arange(len(d))
    ax.bar(x, d["monto_total"] / 1e6, color=PALETA[0], width=0.62,
           label="Monto adjudicado (millones S/)")
    ax.set_xticks(x)
    ax.set_xticklabels(d["anio"].astype(int))
    ax.set_ylabel("Millones de S/")
    ax.set_xlabel("Anio de convocatoria")
    for xi, v in zip(x, d["monto_total"] / 1e6):
        ax.text(xi, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=8,
                color=PALETA[0])
    ax2 = ax.twinx()
    ax2.plot(x, d["registros"], color=PALETA[1], marker="o", linewidth=2,
             label="Registros (items adjudicados)")
    ax2.set_ylabel("Registros", color=PALETA[1])
    ax2.tick_params(axis="y", colors=PALETA[1])
    ax2.grid(False)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)
    _titulo(ax, "Evolucion anual de las contrataciones municipales en Puno",
            "Monto adjudicado y numero de items, 2021-2025")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig02_distribucion_montos(R: dict, out) -> str:
    df = R["df"]
    v = pd.to_numeric(df["monto_adjudicado"], errors="coerce")
    v = v[(v > 0) & v.notna()]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.hist(np.log10(v), bins=45, color=PALETA[4], edgecolor="white",
            linewidth=0.4)
    ax.axvline(np.log10(v.median()), color=PALETA[1], linewidth=1.6,
               linestyle="--", label=f"Mediana = {fmt_soles(v.median())}")
    ax.axvline(np.log10(v.mean()), color=PALETA[2], linewidth=1.6,
               linestyle=":", label=f"Media = {fmt_soles(v.mean())}")
    ax.set_xlabel("log10 del monto adjudicado (S/)")
    ax.set_ylabel("Frecuencia")
    ax.legend(fontsize=8)
    _titulo(ax, "Distribucion de los montos adjudicados",
            f"n = {fmt_int(len(v))} items con monto valido")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig03_top_municipalidades(R: dict, out, top: int = 15) -> str:
    d = R["ranking_municipalidades"].head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    colores = [PALETA[1] if r == "Rural" else PALETA[0]
               for r in d["clasificacion_rural"]]
    ax.barh(d["entidad"].str.replace("MUNICIPALIDAD DISTRITAL DE ", "", regex=False),
            d["monto_total"] / 1e6, color=colores, height=0.7)
    ax.set_xlabel("Monto adjudicado (millones S/)")
    for y, v in enumerate(d["monto_total"] / 1e6):
        ax.text(v, y, f" {v:,.1f}", va="center", fontsize=7.8)
    ax.legend(handles=[Patch(color=PALETA[0], label="Urbano"),
                       Patch(color=PALETA[1], label="Rural")],
              loc="lower right", fontsize=8)
    _titulo(ax, f"Top {top} municipalidades por monto adjudicado",
            "Periodo 2021-2025")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig04_top_proveedores(R: dict, out, top: int = 15) -> str:
    d = R["ranking_proveedores"].head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(d["proveedor"].str.slice(0, 45), d["monto_total"] / 1e6,
            color=PALETA[2], height=0.7)
    ax.set_xlabel("Monto adjudicado (millones S/)")
    for y, (v, m) in enumerate(zip(d["monto_total"] / 1e6,
                                   d["municipalidades"])):
        ax.text(v, y, f" {v:,.1f}  ({int(m)} mun.)", va="center", fontsize=7.5)
    _titulo(ax, f"Top {top} proveedores por monto adjudicado",
            "Numero entre parentesis: municipalidades atendidas")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig05_por_objeto(R: dict, out) -> str:
    d = R["por_objeto"].copy()
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    colores = PALETA[: len(d)]
    ax.bar(range(len(d)), d["pct_monto"], color=colores, width=0.55)
    ax.set_xticks(range(len(d)))
    ax.set_xticklabels([str(x).capitalize() for x in d["objeto_contractual"]])
    ax.set_ylabel("Participacion en el monto total (%)")
    for i, (p, n) in enumerate(zip(d["pct_monto"], d["registros"])):
        ax.text(i, p, f"{p:.1f}%\n(n={fmt_int(n)})", ha="center",
                va="bottom", fontsize=8)
    ax.set_ylim(0, max(d["pct_monto"]) * 1.22)
    _titulo(ax, "Distribucion del monto por objeto contractual",
            "Participacion porcentual del monto adjudicado")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig06_tipo_proceso(R: dict, out) -> str:
    d = R["por_tipo_proceso"].copy()
    fig, ax = plt.subplots(figsize=(9, 4.8))
    etiquetas = [str(x).capitalize() for x in d["tipo_proceso"]]
    ax.barh(etiquetas[::-1], (d["pct_monto"]).iloc[::-1], color=PALETA[3],
            height=0.65)
    ax.set_xlabel("Participacion en el monto total (%)")
    for y, v in enumerate(d["pct_monto"].iloc[::-1]):
        ax.text(v, y, f" {v:.1f}%", va="center", fontsize=8)
    _titulo(ax, "Monto adjudicado segun tipo de proceso de seleccion",
            "Participacion porcentual, 2021-2025")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


# --------------------------------------------------------------------------
# 7-9. Benford
# --------------------------------------------------------------------------
def fig07_benford_primer_digito(R: dict, out) -> str:
    d = R["benford_tabla_1"].copy()
    x = np.arange(len(d))
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True,
                                  gridspec_kw={"height_ratios": [3, 1.2]})
    ax.bar(x - 0.2, d["pct_observado"], width=0.4, color=PALETA[0],
           label="Observado")
    ax.bar(x + 0.2, d["pct_esperado"], width=0.4, color=PALETA[1],
           label="Benford esperado")
    ax.set_ylabel("Frecuencia (%)")
    ax.legend(fontsize=8)
    b = R["benford_global_1"]
    ax.text(0.99, 0.95,
            f"MAD = {b['mad']:.4f}\nChi2 = {b['chi2']:.1f} (p = {b['p_valor']:.4g})\n"
            f"n = {fmt_int(b['n'])}",
            transform=ax.transAxes, ha="right", va="top", fontsize=8,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#cccccc"))
    ax2.bar(x, d["desviacion_pct"], color=[PALETA[1] if v >= 0 else PALETA[4]
                                           for v in d["desviacion_pct"]])
    ax2.axhline(0, color="#555555", linewidth=0.8)
    ax2.set_ylabel("Desviacion\n(puntos %)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(d["digito"].astype(int))
    ax2.set_xlabel("Primer digito")
    _titulo(ax, "Ley de Benford: primer digito de los montos adjudicados",
            "Comparacion entre frecuencias observadas y teoricas")
    footer_fuente(fig, "Fuente: OSCE/OECE - SEACE. Metodo: Nigrini (2012). "
                       "Desviacion estadistica, no prueba de fraude.")
    return _save(fig, out)


def fig08_benford_dos_digitos(R: dict, out) -> str:
    d = R["benford_tabla_2"].copy()
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot(d["digito"].astype(int), d["pct_observado"], color=PALETA[0],
            linewidth=1.2, label="Observado")
    ax.plot(d["digito"].astype(int), d["pct_esperado"], color=PALETA[1],
            linewidth=1.4, linestyle="--", label="Benford esperado")
    ax.set_xlabel("Dos primeros digitos")
    ax.set_ylabel("Frecuencia (%)")
    ax.legend(fontsize=8)
    ax.set_xlim(9, 100)
    b = R["benford_global_2"]
    ax.text(0.02, 0.95,
            f"MAD = {b['mad']:.5f}\nChi2 = {b['chi2']:.1f} (p = {b['p_valor']:.4g})\n"
            f"n = {fmt_int(b['n'])}",
            transform=ax.transAxes, ha="left", va="top", fontsize=8,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#cccccc"))
    _titulo(ax, "Ley de Benford: dos primeros digitos",
            "Distribucion observada frente a la esperada (10-99)")
    footer_fuente(fig, "Fuente: OSCE/OECE - SEACE. Desviacion estadistica, "
                       "no prueba de fraude.")
    return _save(fig, out)


def fig09_benford_anual(R: dict, out) -> str:
    d = R["benford_anual"].copy()
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    ax.plot(d["anio"].astype(int), d["mad"], marker="o", color=PALETA[0],
            linewidth=2, label="MAD observado")
    for y, etiqueta, estilo in [(0.006, "Conformidad", ":"),
                                (0.012, "Aceptable", "--"),
                                (0.015, "No conformidad", "-.")]:
        ax.axhline(y, color="#999999", linestyle=estilo, linewidth=0.9)
        ax.text(d["anio"].astype(int).min(), y, f" {y:.3f} ({estilo})",
                va="bottom", fontsize=7, color="#777777")
    ax.set_xlabel("Anio")
    ax.set_ylabel("MAD del primer digito")
    ax.set_xticks(d["anio"].astype(int))
    ax.legend(fontsize=8)
    _titulo(ax, "Desviacion de Benford por anio",
            "Desviacion absoluta media (MAD) y umbrales de referencia")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


# --------------------------------------------------------------------------
# 10-12. HHI
# --------------------------------------------------------------------------
def fig10_hhi_distribucion(R: dict, out) -> str:
    d = R["hhi_muni"].dropna(subset=["hhi"])
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.hist(d["hhi"], bins=30, color=PALETA[5], edgecolor="white",
            linewidth=0.4)
    for x, lab, c in [(HHI_BAJO, "1 500", PALETA[1]),
                      (HHI_MEDIO, "2 500", PALETA[4])]:
        ax.axvline(x, color=c, linestyle="--", linewidth=1.3)
        ax.text(x, ax.get_ylim()[1] * 0.92, f" {lab}", color=c, fontsize=8)
    ax.set_xlabel("HHI por municipalidad (escala 0-10 000)")
    ax.set_ylabel("Numero de municipalidades")
    _titulo(ax, "Distribucion del indice de concentracion (HHI)",
            f"{len(d)} municipalidades; umbrales DOJ/FTC como referencia")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig11_hhi_evolucion(R: dict, out) -> str:
    d = R["hhi_anio_muni"].dropna(subset=["hhi"])
    g = d.groupby("anio")["hhi"]
    est = g.agg(mediana="median",
                p25=lambda s: s.quantile(0.25),
                p75=lambda s: s.quantile(0.75)).reset_index()
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    ax.fill_between(est["anio"].astype(int), est["p25"], est["p75"],
                    color=PALETA[0], alpha=0.18, label="Rango intercuartil")
    ax.plot(est["anio"].astype(int), est["mediana"], marker="o",
            color=PALETA[0], linewidth=2, label="Mediana")
    ax.set_xlabel("Anio")
    ax.set_ylabel("HHI municipal")
    ax.set_xticks(est["anio"].astype(int))
    ax.legend(fontsize=8)
    _titulo(ax, "Evolucion anual de la concentracion municipal",
            "Mediana y rango intercuartil del HHI por municipalidad")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig12_hhi_top(R: dict, out, top: int = 20) -> str:
    d = R["hhi_muni"].dropna(subset=["hhi"]).head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6.2))
    colores = [PALETA[1] if r == "Rural" else PALETA[0]
               for r in d["clasificacion_rural"]]
    ax.barh(d["entidad"].str.replace("MUNICIPALIDAD DISTRITAL DE ", "",
                                     regex=False),
            d["hhi"], color=colores, height=0.7)
    ax.axvline(HHI_MEDIO, color="#666666", linestyle="--", linewidth=1)
    ax.set_xlabel("HHI")
    for y, (v, n) in enumerate(zip(d["hhi"], d["n_proveedores"])):
        ax.text(v, y, f" {v:,.0f} (n={int(n)})", va="center", fontsize=7.5)
    ax.legend(handles=[Patch(color=PALETA[0], label="Urbano"),
                       Patch(color=PALETA[1], label="Rural")],
              loc="lower right", fontsize=8)
    _titulo(ax, f"Top {top} municipalidades con mayor HHI",
            "HHI alto con pocos proveedores puede ser estructural; "
            "leer junto a n")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


# --------------------------------------------------------------------------
# 13-16. Redes
# --------------------------------------------------------------------------
def fig13_red_bipartita(R: dict, out) -> str:
    import networkx as nx
    from .networks import PREFIJO_M, PREFIJO_P, construir_grafo

    df = R["df"]
    top_m = (df.groupby("entidad")["monto_adjudicado"].sum()
             .nlargest(22).index)
    sub = df[df["entidad"].isin(top_m)]
    G = construir_grafo(sub)
    if G.number_of_edges() == 0:
        fig, ax = plt.subplots(figsize=(8, 6))
        _vacio(ax)
        return _save(fig, out)

    # limitar a proveedores con mayor peso para legibilidad
    provs = sorted([n for n, a in G.nodes(data=True)
                    if a.get("tipo") == "proveedor"],
                   key=lambda n: sum(d.get("weight", 0)
                                     for _, _, d in G.edges(n, data=True)),
                   reverse=True)[:110]
    keep = set(top_m) | {p.replace(PREFIJO_P, "") for p in provs}
    G2 = G.subgraph([n for n in G if n.replace(PREFIJO_M, "").replace(PREFIJO_P, "") in keep])
    pos = nx.spring_layout(G2, seed=SEED, k=0.55, iterations=90, weight="weight")

    fig, ax = plt.subplots(figsize=(10, 8))
    nm = [n for n in G2 if n.startswith(PREFIJO_M)]
    npv = [n for n in G2 if n.startswith(PREFIJO_P)]
    em = [(u, v) for u, v, d in G2.edges(data=True)]
    pesos = [G2[u][v].get("weight", 1) for u, v in em]
    wmax = max(pesos) if pesos else 1
    nx.draw_networkx_edges(G2, pos, edgelist=em, ax=ax, alpha=0.25,
                           width=[0.4 + 2.4 * (w / wmax) ** 0.5 for w in pesos],
                           edge_color="#7a7a7a")
    grados_m = [G2.degree(n) for n in nm]
    grados_p = [G2.degree(n) for n in npv]
    nx.draw_networkx_nodes(G2, pos, nodelist=nm, ax=ax, node_color=PALETA[0],
                           node_size=[90 + 20 * g for g in grados_m],
                           alpha=0.92, linewidths=0.6, edgecolors="white",
                           label="Municipalidades")
    nx.draw_networkx_nodes(G2, pos, nodelist=npv, ax=ax, node_color=PALETA[1],
                           node_size=[18 + 8 * g for g in grados_p],
                           alpha=0.55, linewidths=0.3, edgecolors="white",
                           label="Proveedores")
    ax.legend(loc="lower left", fontsize=9, markerscale=1.2)
    ax.set_axis_off()
    _titulo(ax, "Red bipartita municipalidad-proveedor (subconjunto)",
            "22 municipalidades con mayor monto y sus proveedores principales")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig14_distribucion_grados(R: dict, out) -> str:
    nodos = R["nodos"]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    for tipo, color, lab in [("municipalidad", PALETA[0], "Municipalidades"),
                             ("proveedor", PALETA[1], "Proveedores")]:
        g = nodos.loc[nodos["tipo"] == tipo, "grado"]
        if g.empty:
            continue
        vals, counts = np.unique(g, return_counts=True)
        ax.scatter(vals, counts, s=22, color=color, alpha=0.75, label=lab)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Grado (numero de contrapartes)")
    ax.set_ylabel("Numero de nodos")
    ax.legend(fontsize=8)
    _titulo(ax, "Distribucion de grados de la red bipartita",
            "Escala log-log; colas largas indican nodos altamente conectados")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig15_comunidades(R: dict, out, top: int = 10) -> str:
    d = R["comunidades"].head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    y = np.arange(len(d))
    ax.barh(y, d["proveedores"], color=PALETA[1], height=0.6,
            label="Proveedores")
    ax.barh(y, d["municipalidades"], left=d["proveedores"], color=PALETA[0],
            height=0.6, label="Municipalidades")
    ax.set_yticks(y)
    ax.set_yticklabels([f"C{int(c)}" for c in d["comunidad"]])
    ax.set_xlabel("Nodos en la comunidad")
    ax.legend(fontsize=8, loc="lower right")
    q = R["red_global"].get("modularidad")
    _titulo(ax, "Comunidades detectadas por el algoritmo de Louvain",
            f"Top {top} comunidades por tamano; modularidad Q = {q}")
    footer_fuente(fig, "Fuente: OSCE/OECE - SEACE. Metodo: Louvain "
                       "(Blondel et al., 2008).")
    return _save(fig, out)


def fig16_centralidad_top(R: dict, out, top: int = 15) -> str:
    n = R["nodos"]
    p = (n[n["tipo"] == "proveedor"]
         .sort_values(["grado", "fuerza_monto"], ascending=False)
         .head(top).iloc[::-1])
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(p["nombre"].str.slice(0, 45), p["grado"], color=PALETA[2],
            height=0.7)
    ax.set_xlabel("Grado (numero de municipalidades atendidas)")
    for y, (g, m) in enumerate(zip(p["grado"], p["fuerza_monto"])):
        ax.text(g, y, f" {int(g)}  ({fmt_soles(m)})", va="center", fontsize=7.5)
    _titulo(ax, f"Top {top} proveedores por centralidad de grado",
            "Un grado alto indica cobertura territorial, no irregularidad")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


# --------------------------------------------------------------------------
# 17-18. Anomalias
# --------------------------------------------------------------------------
def fig17_indice_atipicidad(R: dict, out, top: int = 25) -> str:
    d = R["anom_muni"].head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9.5, 6.4))
    mapa = {"Muy alto": PALETA[4], "Alto": PALETA[1], "Medio": PALETA[5],
            "Bajo": PALETA[2]}
    colores = [mapa.get(x, PALETA[6]) for x in d["nivel_atipicidad"]]
    ax.barh(d["entidad"].str.replace("MUNICIPALIDAD DISTRITAL DE ", "",
                                     regex=False),
            d["indice_atipicidad"], color=colores, height=0.72)
    ax.set_xlabel("Indice compuesto de atipicidad (0-100)")
    ax.set_xlim(0, 105)
    for y, (v, nm) in enumerate(zip(d["indice_atipicidad"], d["n_metodos"])):
        ax.text(v, y, f" {v:.1f}  ({int(nm)} metodos)", va="center", fontsize=7.5)
    _titulo(ax, f"Municipalidades con mayor indice de atipicidad (top {top})",
            "Indice compuesto: 40% Isolation Forest, 30% LOF, 30% z robusto")
    ax.text(0.99, 0.01, NOTA_ANOM, transform=ax.transAxes, ha="right",
            va="bottom", fontsize=7.2, style="italic", color="#555555")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


def fig18_metodos_anomalias(R: dict, out) -> str:
    res = R["anom_muni"]
    counts = {
        "Isolation Forest": int(res["anomalia_if"].sum()),
        "LOF": int(res["anomalia_lof"].sum()),
        "z robusto": int(res["anomalia_robusta"].sum()),
        "Consenso >= 2": int((res["n_metodos"] >= 2).sum()),
        "Consenso = 3": int((res["n_metodos"] >= 3).sum()),
    }
    fig, ax = plt.subplots(figsize=(8, 4.4))
    colores = [PALETA[0], PALETA[1], PALETA[4], PALETA[2], PALETA[3]]
    ax.bar(list(counts), list(counts.values()), color=colores, width=0.6)
    for i, v in enumerate(counts.values()):
        ax.text(i, v, str(v), ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Municipalidades marcadas")
    ax.set_ylim(0, max(counts.values()) * 1.2)
    _titulo(ax, "Coincidencia entre los metodos de deteccion",
            f"Sobre {len(res)} municipalidades evaluadas")
    ax.text(0.99, 0.95, NOTA_ANOM, transform=ax.transAxes, ha="right",
            va="top", fontsize=7.2, style="italic", color="#555555")
    footer_fuente(fig, FUENTE)
    return _save(fig, out)


# --------------------------------------------------------------------------
# 19-20. Mapas
# --------------------------------------------------------------------------
def _puntos_municipios(R: dict) -> pd.DataFrame:
    df = R["df"]
    d = (df.drop_duplicates("entidad")
         .set_index("entidad")[["provincia", "distrito", "latitud", "longitud",
                                "clasificacion_rural"]])
    monto = df.groupby("entidad")["monto_adjudicado"].sum()
    d["monto_total"] = monto.reindex(d.index)
    d = d.dropna(subset=["latitud", "longitud"])
    return d.reset_index()


def fig19_mapa_hhi(R: dict, out) -> str:
    pts = _puntos_municipios(R)
    h = R["hhi_muni"].set_index("entidad")["hhi"]
    pts["hhi"] = pts["entidad"].map(h)
    pts = pts.dropna(subset=["hhi"])
    fig, ax = plt.subplots(figsize=(9, 7))
    sc = ax.scatter(pts["longitud"], pts["latitud"],
                    c=pts["hhi"], s=np.sqrt(pts["monto_total"]) / 90 + 22,
                    cmap="YlOrRd", edgecolors="#555555", linewidths=0.5,
                    alpha=0.88, vmin=0, vmax=max(HHI_MEDIO, pts["hhi"].max()))
    cb = fig.colorbar(sc, ax=ax, shrink=0.75)
    cb.set_label("HHI municipal")
    ax.set_xlabel("Longitud")
    ax.set_ylabel("Latitud")
    ax.set_aspect("equal", adjustable="datalim")
    _titulo(ax, "Distribucion espacial del HHI en la region Puno",
            "Tamano del punto proporcional al monto adjudicado")
    footer_fuente(fig, "Fuente: OSCE/OECE - SEACE; coordenadas distritales "
                       "INEI/RENIEC. Elaboracion propia.")
    return _save(fig, out)


def fig20_mapa_atipicidad(R: dict, out) -> str:
    pts = _puntos_municipios(R)
    idx = R["anom_muni"].set_index("entidad")["indice_atipicidad"]
    pts["indice"] = pts["entidad"].map(idx)
    pts = pts.dropna(subset=["indice"])
    fig, ax = plt.subplots(figsize=(9, 7))
    sc = ax.scatter(pts["longitud"], pts["latitud"], c=pts["indice"],
                    s=np.sqrt(pts["monto_total"]) / 90 + 22, cmap="RdYlBu_r",
                    edgecolors="#555555", linewidths=0.5, alpha=0.9,
                    vmin=0, vmax=100)
    cb = fig.colorbar(sc, ax=ax, shrink=0.75)
    cb.set_label("Indice de atipicidad (0-100)")
    ax.set_xlabel("Longitud")
    ax.set_ylabel("Latitud")
    ax.set_aspect("equal", adjustable="datalim")
    _titulo(ax, "Distribucion espacial de la atipicidad estadistica",
            "Municipalidades distritales de Puno, 2021-2025")
    ax.text(0.01, 0.01, NOTA_ANOM, transform=ax.transAxes, ha="left",
            va="bottom", fontsize=7.2, style="italic", color="#555555")
    footer_fuente(fig, "Fuente: OSCE/OECE - SEACE; coordenadas INEI/RENIEC. "
                       "Elaboracion propia.")
    return _save(fig, out)


# --------------------------------------------------------------------------
# Orquestador
# --------------------------------------------------------------------------
FIGURAS = [
    ("descriptivos", "fig01_evolucion_anual.png", fig01_evolucion_anual),
    ("descriptivos", "fig02_distribucion_montos.png", fig02_distribucion_montos),
    ("descriptivos", "fig03_top_municipalidades.png", fig03_top_municipalidades),
    ("descriptivos", "fig04_top_proveedores.png", fig04_top_proveedores),
    ("descriptivos", "fig05_por_objeto.png", fig05_por_objeto),
    ("descriptivos", "fig06_tipo_proceso.png", fig06_tipo_proceso),
    ("benford", "fig07_benford_primer_digito.png", fig07_benford_primer_digito),
    ("benford", "fig08_benford_dos_digitos.png", fig08_benford_dos_digitos),
    ("benford", "fig09_benford_anual.png", fig09_benford_anual),
    ("hhi", "fig10_hhi_distribucion.png", fig10_hhi_distribucion),
    ("hhi", "fig11_hhi_evolucion.png", fig11_hhi_evolucion),
    ("hhi", "fig12_hhi_top.png", fig12_hhi_top),
    ("redes", "fig13_red_bipartita.png", fig13_red_bipartita),
    ("redes", "fig14_distribucion_grados.png", fig14_distribucion_grados),
    ("redes", "fig15_comunidades.png", fig15_comunidades),
    ("redes", "fig16_centralidad_top.png", fig16_centralidad_top),
    ("anomalias", "fig17_indice_atipicidad.png", fig17_indice_atipicidad),
    ("anomalias", "fig18_metodos_anomalias.png", fig18_metodos_anomalias),
    ("mapas", "fig19_mapa_hhi.png", fig19_mapa_hhi),
    ("mapas", "fig20_mapa_atipicidad.png", fig20_mapa_atipicidad),
]


def generar_todos(R: dict, categorias: list[str] | None = None) -> list[str]:
    """Genera las 20 figuras y devuelve las rutas creadas."""
    rutas: list[str] = []
    for cat, nombre, fn in FIGURAS:
        if categorias and cat not in categorias:
            continue
        destino = DIR_GRAFICOS / cat / nombre
        try:
            rutas.append(fn(R, destino))
            print(f"  [fig] {cat}/{nombre}")
        except Exception as exc:  # una figura no debe detener el pipeline
            print(f"  [fig][ERROR] {nombre}: {exc}")
    return rutas


def indice_figuras() -> pd.DataFrame:
    return pd.DataFrame([
        {"numero": i + 1, "categoria": c, "archivo": n,
         "ruta": str(DIR_GRAFICOS / c / n)}
        for i, (c, n, _) in enumerate(FIGURAS)
    ])

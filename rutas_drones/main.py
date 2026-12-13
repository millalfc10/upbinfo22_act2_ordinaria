import argparse
import json
import os
import time
import tracemalloc
import matplotlib.pyplot as plt

from exact_bb.solver import resolver_bb
from geo_heuristic.solver import resolver_geometrico
from metaheuristic.solver import resolver_sa
from utils.evaluator import evaluar_ruta
from utils.metrics import calcular_diversidad, calcular_hipervolumen

def cargar_instancia(ruta_json):
    with open(ruta_json, "r", encoding="utf-8") as f:
        return json.load(f)

# Ejecuta un algoritmo midiendo tiempo y pico de memoria RAM
def medir_ejecucion(funcion, instancia):
    tracemalloc.start()
    t0 = time.perf_counter()
    frontera = funcion(instancia)
    t1 = time.perf_counter()
    _, pico_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    tiempo_seg = t1 - t0
    memoria_kb = pico_bytes / 1024.0
    return frontera, tiempo_seg, memoria_kb

def ejecutar_instancia_unica(ruta_json):
    inst = cargar_instancia(ruta_json)
    print(f"\n--- Ejecutando sobre {ruta_json} (N={inst['n_destinos']}) ---")

    algoritmos = [
        ("Branch & Bound", resolver_bb),
        ("Heuristica Geometrica", resolver_geometrico),
        ("Simulated Annealing", resolver_sa),
    ]

    for nombre, func in algoritmos:
        frontera, t, mem = medir_ejecucion(func, inst)
        print(f"\n[{nombre}] Tiempo: {t:.4f} s | Memoria pico: {mem:.1f} KB | Soluciones Pareto: {len(frontera)}")
        for sol in frontera:
            ok, _, msg = evaluar_ruta(sol["ruta"], inst)
            d, r, c = sol["objetivos"]
            print(f"   -> Dist: {d} | Riesgo: {r} | Recargas: {c} | Valida: {ok} ({msg})")

def lanzar_experimentos(replicas=5):
    if not os.path.exists("results"):
        os.makedirs("results")

    tamanos = [10, 15, 20, 25]
    nombres_alg = ["Branch & Bound", "Heuristica Geometrica", "Simulated Annealing"]
    resultados = {alg: {"tiempos": [], "memorias": [], "hv": [], "div": []} for alg in nombres_alg}
    datos_n15 = {}

    for n in tamanos:
        ruta_json = os.path.join("data", f"instancia_N{n}.json")
        inst = cargar_instancia(ruta_json)
        print(f"\nEvaluando instancia N={n} ({replicas} replicas)...")

        fronteras_por_alg = {alg: [] for alg in nombres_alg}
        tiempos_rep = {alg: [] for alg in nombres_alg}
        mems_rep = {alg: [] for alg in nombres_alg}

        for rep in range(replicas):
            # 1. Exacto (B&B)
            f_bb, t_bb, m_bb = medir_ejecucion(resolver_bb, inst)
            tiempos_rep["Branch & Bound"].append(t_bb)
            mems_rep["Branch & Bound"].append(m_bb)
            if rep == 0:
                fronteras_por_alg["Branch & Bound"] = f_bb

            # 2. Geometrico
            f_geo, t_geo, m_geo = medir_ejecucion(resolver_geometrico, inst)
            tiempos_rep["Heuristica Geometrica"].append(t_geo)
            mems_rep["Heuristica Geometrica"].append(m_geo)
            if rep == 0:
                fronteras_por_alg["Heuristica Geometrica"] = f_geo

            # 3. Simulated Annealing (con semilla distinta en cada replica)
            f_sa, t_sa, m_sa = medir_ejecucion(lambda x: resolver_sa(x, seed=100 + rep), inst)
            tiempos_rep["Simulated Annealing"].append(t_sa)
            mems_rep["Simulated Annealing"].append(m_sa)
            if rep == 0:
                fronteras_por_alg["Simulated Annealing"] = f_sa

        # Punto de referencia comun para el hipervolumen de este N
        todas_sols = []
        for alg in nombres_alg:
            todas_sols.extend(fronteras_por_alg[alg])

        if todas_sols:
            max_d = max(s["objetivos"][0] for s in todas_sols) * 1.15
            max_r = max(s["objetivos"][1] for s in todas_sols) * 1.15
            max_c = max(s["objetivos"][2] for s in todas_sols) + 1
            ref = (max_d, max_r, max_c)
        else:
            ref = (2000.0, 2000.0, 10)

        for alg in nombres_alg:
            t_medio = sum(tiempos_rep[alg]) / replicas
            m_pico = max(mems_rep[alg])
            hv = calcular_hipervolumen(fronteras_por_alg[alg], ref)
            div = calcular_diversidad(fronteras_por_alg[alg], ref)

            resultados[alg]["tiempos"].append(round(t_medio, 5))
            resultados[alg]["memorias"].append(round(m_pico, 1))
            resultados[alg]["hv"].append(hv)
            resultados[alg]["div"].append(div)

            print(f"  {alg:22s} -> T_medio: {t_medio:.4f}s | Mem: {m_pico:.1f}KB | HV: {hv} | Div: {div} | Pts: {len(fronteras_por_alg[alg])}")

        if n == 15:
            datos_n15 = {"instancia": inst, "fronteras": fronteras_por_alg}

    with open("results/resumen_experimentos.json", "w", encoding="utf-8") as f:
        json.dump({"N": tamanos, "resultados": resultados}, f, indent=2)

    generar_graficas(tamanos, resultados, datos_n15)
    print("\nExperimentos terminados. Graficas y resumen guardados en results/")

def generar_graficas(tamanos, resultados, datos_n15):
    colores = {
        "Branch & Bound": "#d9534f",
        "Heuristica Geometrica": "#0275d8",
        "Simulated Annealing": "#5cb85c"
    }

    # Grafica 1: Tiempo vs N en escala logaritmica
    plt.figure(figsize=(7, 4.5))
    for alg, datos in resultados.items():
        plt.plot(tamanos, datos["tiempos"], marker="o", linewidth=2, label=alg, color=colores[alg])
    plt.yscale("log")
    plt.xticks(tamanos)
    plt.xlabel("Numero de destinos (N)")
    plt.ylabel("Tiempo medio de ejecucion (s) [escala log]")
    plt.title("Escalabilidad temporal por algoritmo")
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig("results/tiempo_vs_n.png", dpi=200)
    plt.close()

    # Grafica 2: Hipervolumen dominado
    plt.figure(figsize=(7, 4.5))
    x = range(len(tamanos))
    ancho = 0.25
    for idx, (alg, datos) in enumerate(resultados.items()):
        pos = [i + (idx - 1) * ancho for i in x]
        plt.bar(pos, datos["hv"], width=ancho, label=alg, color=colores[alg])
    plt.xticks(list(x), [f"N={n}" for n in tamanos])
    plt.xlabel("Tamano de instancia")
    plt.ylabel("Hipervolumen dominado")
    plt.title("Calidad de la frontera de Pareto (Hipervolumen)")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig("results/hipervolumen.png", dpi=200)
    plt.close()

    # Grafica 3: Diversidad de la frontera
    plt.figure(figsize=(7, 4.5))
    for idx, (alg, datos) in enumerate(resultados.items()):
        pos = [i + (idx - 1) * ancho for i in x]
        plt.bar(pos, datos["div"], width=ancho, label=alg, color=colores[alg])
    plt.xticks(list(x), [f"N={n}" for n in tamanos])
    plt.xlabel("Tamano de instancia")
    plt.ylabel("Distancia media normalizada")
    plt.title("Diversidad de soluciones en la frontera de Pareto")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig("results/diversidad.png", dpi=200)
    plt.close()

    # Grafica 4: Mapa de rutas y frontera en N=15
    if datos_n15:
        inst = datos_n15["instancia"]
        fronteras = datos_n15["fronteras"]
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))

        for alg, sols in fronteras.items():
            if not sols:
                continue
            ds = [s["objetivos"][0] for s in sols]
            rs = [s["objetivos"][1] for s in sols]
            ax1.scatter(ds, rs, label=alg, color=colores[alg], s=55, alpha=0.85)
        ax1.set_xlabel("Distancia total")
        ax1.set_ylabel("Riesgo acumulado")
        ax1.set_title("Frontera de Pareto aproximada (N=15)")
        ax1.grid(True, linestyle="--", alpha=0.5)
        ax1.legend()

        for poly in inst["zonas_nofly"]:
            xs = [p[0] for p in poly] + [poly[0][0]]
            ys = [p[1] for p in poly] + [poly[0][1]]
            ax2.fill(xs, ys, color="#ffcccc", edgecolor="#cc0000", alpha=0.7)

        coords = {n["id"]: n["coords"] for n in inst["nodos"]}
        for n in inst["nodos"]:
            cx, cy = n["coords"]
            if n["tipo"] == "hub":
                ax2.scatter(cx, cy, color="black", marker="s", s=80, zorder=5, label="Hub")
            elif n["tipo"] == "recarga":
                ax2.scatter(cx, cy, color="orange", marker="^", s=70, zorder=5, label="Recarga")
            else:
                ax2.scatter(cx, cy, color="#0275d8", s=35, zorder=4)

        sols_sa = fronteras.get("Simulated Annealing", [])
        if sols_sa:
            mejor = min(sols_sa, key=lambda s: s["objetivos"][0])
            ruta = mejor["ruta"]
            rx, ry = [], []
            for idx in range(len(ruta) - 1):
                u_str = str(ruta[idx])
                v_str = str(ruta[idx + 1])
                pts = inst["aristas"][u_str][v_str].get("puntos", [coords[ruta[idx]], coords[ruta[idx + 1]]])
                for px, py in pts:
                    rx.append(px)
                    ry.append(py)
            ax2.plot(rx, ry, color="#2b8a3e", linewidth=1.5, linestyle="-", zorder=3, label="Ruta SA")

        handles, labels = ax2.get_legend_handles_labels()
        by_label = dict(zip(labels, handles))
        ax2.legend(by_label.values(), by_label.keys(), loc="best", fontsize=8)
        ax2.set_title("Mapa urbano y ruta factible (N=15)")
        ax2.set_xlim(0, 100)
        ax2.set_ylim(0, 100)

        plt.tight_layout()
        plt.savefig("results/mapa_y_pareto_N15.png", dpi=200)
        plt.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Planificacion multiobjetivo de rutas de drones")
    parser.add_argument("instancia", nargs="?", help="Ruta a archivo .json de instancia")
    parser.add_argument("--benchmark", action="store_true", help="Ejecuta el experimento completo (5 replicas)")
    args = parser.parse_args()

    if args.benchmark or not args.instancia:
        lanzar_experimentos(replicas=5)
    else:
        ejecutar_instancia_unica(args.instancia)
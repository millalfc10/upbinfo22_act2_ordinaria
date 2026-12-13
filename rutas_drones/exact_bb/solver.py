import time
from utils.evaluator import domina, filtrar_pareto
from geo_heuristic.solver import construir_ruta_geometrica

def calcular_cotas_minimas(instancia):
    n_dest = instancia["n_destinos"]
    aristas = instancia["aristas"]
    
    min_dist = {}
    min_riesgo = {}
    
    for d in range(1, n_dest + 1):
        md = 999999.0
        mr = 999999.0
        for u_str, vecinos in aristas.items():
            if str(d) in vecinos:
                if vecinos[str(d)]["distancia"] < md:
                    md = vecinos[str(d)]["distancia"]
                if vecinos[str(d)]["riesgo"] < mr:
                    mr = vecinos[str(d)]["riesgo"]
        min_dist[d] = md if md < 999999.0 else 0.0
        min_riesgo[d] = mr if mr < 999999.0 else 0.0

    md_hub = 999999.0
    mr_hub = 999999.0
    for u_str, vecinos in aristas.items():
        if "0" in vecinos:
            if vecinos["0"]["distancia"] < md_hub:
                md_hub = vecinos["0"]["distancia"]
            if vecinos["0"]["riesgo"] < mr_hub:
                mr_hub = vecinos["0"]["riesgo"]
                
    min_dist[0] = md_hub if md_hub < 999999.0 else 0.0
    min_riesgo[0] = mr_hub if mr_hub < 999999.0 else 0.0
    
    return min_dist, min_riesgo

def resolver_bb(instancia, tiempo_max=5.0):
    n_dest = instancia["n_destinos"]
    bat_max = instancia["capacidad_bateria"]
    aristas = instancia["aristas"]
    
    estaciones = []
    for n in instancia["nodos"]:
        if n["tipo"] == "recarga":
            estaciones.append(n["id"])
            
    min_dist, min_riesgo = calcular_cotas_minimas(instancia)
    soluciones_pareto = []

    # Arrancamos con una cota inicial valida para poder podar desde el principio
    sol_inicial = construir_ruta_geometrica(instancia, 0.5, 0.5, 0.0)
    if sol_inicial is not None:
        soluciones_pareto.append(sol_inicial)

    t_inicio = time.perf_counter()
    
    vecinos_ordenados = {}
    for u_str, ady in aristas.items():
        lista = []
        for v_str, datos in ady.items():
            lista.append((int(v_str), datos))
        lista.sort(key=lambda x: x[1]["distancia"])
        vecinos_ordenados[int(u_str)] = lista

    def esta_dominado_por_archivo(cota):
        for sol in soluciones_pareto:
            if domina(sol["objetivos"], cota):
                return True
        return False

    def backtrack(actual, visitados, bat, dist, riesgo, recargas, ruta, recarga_seguida):
        if time.perf_counter() - t_inicio > tiempo_max:
            return

        if len(visitados) == n_dest:
            ady_actual = aristas.get(str(actual), {})
            if "0" in ady_actual and bat >= ady_actual["0"]["bateria"]:
                d_fin = round(dist + ady_actual["0"]["distancia"], 3)
                r_fin = round(riesgo + ady_actual["0"]["riesgo"], 3)
                obj = (d_fin, r_fin, recargas)
                
                if not esta_dominado_por_archivo(obj):
                    soluciones_pareto.append({
                        "ruta": ruta + [0],
                        "objetivos": obj
                    })
                    nueva_frontera = filtrar_pareto(soluciones_pareto)
                    soluciones_pareto.clear()
                    soluciones_pareto.extend(nueva_frontera)
            return

        cota_d = dist + min_dist[0]
        cota_r = riesgo + min_riesgo[0]
        for d in range(1, n_dest + 1):
            if d not in visitados:
                cota_d += min_dist[d]
                cota_r += min_riesgo[d]
                
        if esta_dominado_por_archivo((cota_d, cota_r, recargas)):
            return

        for sig, datos in vecinos_ordenados.get(actual, []):
            if sig == 0:
                continue
            if bat < datos["bateria"]:
                continue

            if 1 <= sig <= n_dest and sig not in visitados:
                visitados.add(sig)
                ruta.append(sig)
                backtrack(
                    sig,
                    visitados,
                    bat - datos["bateria"],
                    dist + datos["distancia"],
                    riesgo + datos["riesgo"],
                    recargas,
                    ruta,
                    False
                )
                ruta.pop()
                visitados.remove(sig)

            elif sig in estaciones and not recarga_seguida and bat < bat_max * 0.65:
                ruta.append(sig)
                backtrack(
                    sig,
                    visitados,
                    bat_max,
                    dist + datos["distancia"],
                    riesgo + datos["riesgo"],
                    recargas + 1,
                    ruta,
                    True
                )
                ruta.pop()

    backtrack(0, set(), bat_max, 0.0, 0.0, 0, [0], False)
    return filtrar_pareto(soluciones_pareto)
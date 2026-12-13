import math
from utils.geometry import distancia_euclidea
from utils.evaluator import filtrar_pareto

# Busca la estacion de recarga mas cercana a un nodo a la que lleguemos con la bateria actual
def buscar_recarga_cercana(actual, bat_actual, estaciones, aristas):
    mejor_est = None
    mejor_dist = 999999.0
    ady = aristas.get(str(actual), {})
    
    for est in estaciones:
        if str(est) in ady:
            datos = ady[str(est)]
            if bat_actual >= datos["bateria"] and datos["distancia"] < mejor_dist:
                mejor_dist = datos["distancia"]
                mejor_est = est
                
    return mejor_est

# Comprueba si desde 'nodo' queda bateria para ir al hub o a alguna recarga
def tiene_margen_seguridad(nodo, bat_restante, estaciones, aristas):
    ady = aristas.get(str(nodo), {})
    if "0" in ady and bat_restante >= ady["0"]["bateria"]:
        return True
    for est in estaciones:
        if str(est) in ady and bat_restante >= ady[str(est)]["bateria"]:
            return True
    return False

def construir_ruta_geometrica(instancia, peso_dist, peso_riesgo, angulo_inicio=0.0):
    n_dest = instancia["n_destinos"]
    bat_max = instancia["capacidad_bateria"]
    aristas = instancia["aristas"]
    
    coords = {}
    estaciones = []
    for n in instancia["nodos"]:
        coords[n["id"]] = n["coords"]
        if n["tipo"] == "recarga":
            estaciones.append(n["id"])
            
    hub_xy = coords[0]
    
    # Precalculamos el angulo polar de cada destino respecto al hub
    angulos = {}
    for d in range(1, n_dest + 1):
        dx = coords[d][0] - hub_xy[0]
        dy = coords[d][1] - hub_xy[1]
        ang = math.atan2(dy, dx) - angulo_inicio
        if ang < 0:
            ang += 2 * math.pi
        angulos[d] = ang

    actual = 0
    bat = bat_max
    visitados = set()
    ruta = [0]
    dist_total = 0.0
    riesgo_total = 0.0
    recargas = 0
    pasos_sin_progreso = 0

    while len(visitados) < n_dest and pasos_sin_progreso < n_dest * 3:
        pasos_sin_progreso += 1
        ady = aristas.get(str(actual), {})
        
        mejor_sig = None
        mejor_score = 999999.0
        
        for d in range(1, n_dest + 1):
            if d in visitados or str(d) not in ady:
                continue
                
            datos = ady[str(d)]
            bat_tras_ir = bat - datos["bateria"]
            
            # Miramos si llegamos y ademas tenemos escapatoria hacia recarga o hub
            if bat_tras_ir >= 0 and tiene_margen_seguridad(d, bat_tras_ir, estaciones, aristas):
                # Combinamos distancia, riesgo y barrido angular geometrico
                score = (peso_dist * datos["distancia"] + 
                         peso_riesgo * datos["riesgo"] + 
                         2.5 * angulos[d])
                if score < mejor_score:
                    mejor_score = score
                    mejor_sig = d

        if mejor_sig is not None:
            datos = ady[str(mejor_sig)]
            ruta.append(mejor_sig)
            visitados.add(mejor_sig)
            bat -= datos["bateria"]
            dist_total += datos["distancia"]
            riesgo_total += datos["riesgo"]
            actual = mejor_sig
            pasos_sin_progreso = 0
        else:
            # Si no llegamos directo o hay un poligono en medio, saltamos a una recarga visible
            est = buscar_recarga_cercana(actual, bat, estaciones, aristas)
            if est is None or est == actual:
                return None
            datos = ady[str(est)]
            ruta.append(est)
            bat = bat_max
            dist_total += datos["distancia"]
            riesgo_total += datos["riesgo"]
            recargas += 1
            actual = est

    if len(visitados) < n_dest:
        return None

    # Volvemos al hub (pasando por recarga si hace falta)
    ady_fin = aristas.get(str(actual), {})
    if "0" in ady_fin and bat >= ady_fin["0"]["bateria"]:
        datos = ady_fin["0"]
        ruta.append(0)
        dist_total += datos["distancia"]
        riesgo_total += datos["riesgo"]
    else:
        est = buscar_recarga_cercana(actual, bat, estaciones, aristas)
        if est is None:
            return None
        datos1 = ady_fin[str(est)]
        ady_est = aristas.get(str(est), {})
        if "0" not in ady_est:
            return None
        datos2 = ady_est["0"]
        ruta.extend([est, 0])
        dist_total += datos1["distancia"] + datos2["distancia"]
        riesgo_total += datos1["riesgo"] + datos2["riesgo"]
        recargas += 1

    return {
        "ruta": ruta,
        "objetivos": (round(dist_total, 3), round(riesgo_total, 3), recargas)
    }

def resolver_geometrico(instancia):
    candidatos = []
    # Lanzamos varias combinaciones de pesos y angulos de barrido
    pesos = [(1.0, 0.0), (0.75, 0.25), (0.5, 0.5), (0.25, 0.75), (0.0, 1.0)]
    angulos = [0.0, math.pi / 2, math.pi, 3 * math.pi / 2]
    
    for pd, pr in pesos:
        for ang in angulos:
            sol = construir_ruta_geometrica(instancia, pd, pr, ang)
            if sol is not None:
                candidatos.append(sol)
                
    return filtrar_pareto(candidatos)
import math
import random
from utils.evaluator import filtrar_pareto

# Convierte un orden de destinos en ruta completa metiendo recargas si hace falta
def decodificar_ruta(orden_destinos, instancia):
    bat_max = instancia["capacidad_bateria"]
    aristas = instancia["aristas"]
    
    estaciones = []
    for n in instancia["nodos"]:
        if n["tipo"] == "recarga":
            estaciones.append(n["id"])

    secuencia = orden_destinos + [0]
    actual = 0
    bat = bat_max
    ruta = [0]
    dist_total = 0.0
    riesgo_total = 0.0
    recargas = 0

    for sig in secuencia:
        ady = aristas.get(str(actual), {})
        necesita_recarga = False
        
        if str(sig) not in ady:
            necesita_recarga = True
        else:
            consumo = ady[str(sig)]["bateria"]
            if bat < consumo:
                necesita_recarga = True
            elif sig != 0:
                # Miramos si despues de llegar a 'sig' tendremos bateria para ir a alguna recarga o al hub
                bat_despues = bat - consumo
                ady_sig = aristas.get(str(sig), {})
                tiene_salida = ("0" in ady_sig and bat_despues >= ady_sig["0"]["bateria"])
                if not tiene_salida:
                    for e in estaciones:
                        if str(e) in ady_sig and bat_despues >= ady_sig[str(e)]["bateria"]:
                            tiene_salida = True
                            break
                if not tiene_salida:
                    necesita_recarga = True

        if not necesita_recarga:
            datos = ady[str(sig)]
            ruta.append(sig)
            bat -= datos["bateria"]
            dist_total += datos["distancia"]
            riesgo_total += datos["riesgo"]
            actual = sig
        else:
            # Buscamos la mejor estacion puente que conecte 'actual' -> 'est' -> 'sig'
            mejor_est = None
            mejor_coste = 999999.0
            for e in estaciones:
                if str(e) in ady and bat >= ady[str(e)]["bateria"]:
                    ady_e = aristas.get(str(e), {})
                    if str(sig) in ady_e and bat_max >= ady_e[str(sig)]["bateria"]:
                        coste = ady[str(e)]["distancia"] + ady_e[str(sig)]["distancia"]
                        if coste < mejor_coste:
                            mejor_coste = coste
                            mejor_est = e
                            
            if mejor_est is None:
                return None

            d1 = ady[str(mejor_est)]
            d2 = aristas[str(mejor_est)][str(sig)]
            ruta.extend([mejor_est, sig])
            bat = bat_max - d2["bateria"]
            dist_total += d1["distancia"] + d2["distancia"]
            riesgo_total += d1["riesgo"] + d2["riesgo"]
            recargas += 1
            actual = sig

    return {
        "ruta": ruta,
        "objetivos": (round(dist_total, 3), round(riesgo_total, 3), recargas)
    }

def generar_vecino(orden):
    vecino = orden[:]
    n = len(vecino)
    if n < 2:
        return vecino
        
    # Mitad de las veces hacemos swap, la otra mitad invertimos un tramo (2-opt)
    if random.random() < 0.5:
        i, j = random.sample(range(n), 2)
        vecino[i], vecino[j] = vecino[j], vecino[i]
    else:
        i, j = sorted(random.sample(range(n), 2))
        vecino[i:j+1] = reversed(vecino[i:j+1])
        
    return vecino

def resolver_sa(instancia, seed=None):
    if seed is not None:
        random.seed(seed)
        
    n_dest = instancia["n_destinos"]
    base = list(range(1, n_dest + 1))
    todas_validas = []

    # Ejecutamos 3 pasadas con distintos pesos para cubrir toda la frontera de Pareto
    configuraciones = [(0.85, 0.15), (0.5, 0.5), (0.15, 0.85)]
    
    for w_dist, w_riesgo in configuraciones:
        actual_orden = base[:]
        random.shuffle(actual_orden)
        sol_actual = decodificar_ruta(actual_orden, instancia)
        
        # Intentamos encontrar una solucion inicial valida
        intentos = 0
        while sol_actual is None and intentos < 100:
            random.shuffle(actual_orden)
            sol_actual = decodificar_ruta(actual_orden, instancia)
            intentos += 1
            
        if sol_actual is None:
            continue
            
        todas_validas.append(sol_actual)
        
        def energia(sol):
            d, r, c = sol["objetivos"]
            return w_dist * d + w_riesgo * r + 25.0 * c

        e_actual = energia(sol_actual)
        temp = 80.0
        temp_min = 0.5
        enfriamiento = 0.96
        
        while temp > temp_min:
            for _ in range(25):
                cand_orden = generar_vecino(actual_orden)
                sol_cand = decodificar_ruta(cand_orden, instancia)
                
                if sol_cand is None:
                    continue
                    
                todas_validas.append(sol_cand)
                e_cand = energia(sol_cand)
                delta = e_cand - e_actual
                
                if delta < 0 or random.random() < math.exp(-delta / temp):
                    actual_orden = cand_orden
                    sol_actual = sol_cand
                    e_actual = e_cand
                    
            temp *= enfriamiento

    return filtrar_pareto(todas_validas)
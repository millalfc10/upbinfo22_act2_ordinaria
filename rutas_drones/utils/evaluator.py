# Evalua una ruta completa y devuelve si es valida junto con sus 3 metricas
def evaluar_ruta(ruta, instancia):
    if not ruta or ruta[0] != 0 or ruta[-1] != 0:
        return False, None, "No empieza o acaba en el hub"

    n_destinos = instancia["n_destinos"]
    bat_max = instancia["capacidad_bateria"]
    
    tipos = {}
    for n in instancia["nodos"]:
        tipos[n["id"]] = n["tipo"]
        
    aristas = instancia["aristas"]

    visitados = []
    bat_actual = bat_max
    dist_total = 0.0
    riesgo_total = 0.0
    num_recargas = 0

    for i in range(len(ruta) - 1):
        u = str(ruta[i])
        v = str(ruta[i + 1])

        if u not in aristas or v not in aristas[u]:
            return False, None, f"Tramo no permitido {u}->{v}"

        datos_tramo = aristas[u][v]
        bat_actual -= datos_tramo["bateria"]
        
        if bat_actual < -1e-6:
            return False, None, f"Sin bateria en {u}->{v}"

        dist_total += datos_tramo["distancia"]
        riesgo_total += datos_tramo["riesgo"]

        nodo_sig = ruta[i + 1]
        if tipos[nodo_sig] == "destino":
            visitados.append(nodo_sig)
        elif tipos[nodo_sig] == "recarga":
            bat_actual = bat_max
            num_recargas += 1

    if len(visitados) != n_destinos or len(set(visitados)) != n_destinos:
        return False, None, "Faltan destinos por visitar o hay repetidos"

    res = (round(dist_total, 3), round(riesgo_total, 3), num_recargas)
    return True, res, "OK"

# Comprueba si el vector obj_a domina a obj_b (queremos minimizar todo)
def domina(obj_a, obj_b):
    al_menos_igual = True
    mejor_en_algo = False
    
    for a, b in zip(obj_a, obj_b):
        if a > b:
            al_menos_igual = False
            break
        if a < b:
            mejor_en_algo = True
            
    return al_menos_igual and mejor_en_algo

# Filtra la lista de soluciones para quedarse solo con la frontera de Pareto
def filtrar_pareto(soluciones):
    frontera = []
    vistos = set()
    
    for sol in soluciones:
        obj = sol["objetivos"]
        if obj in vistos:
            continue
            
        es_dominada = False
        for otra in soluciones:
            if domina(otra["objetivos"], obj):
                es_dominada = True
                break
                
        if not es_dominada:
            frontera.append(sol)
            vistos.add(obj)
            
    return frontera
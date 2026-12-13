import json
import os
import random
from utils.geometry import (
    camino_visibilidad,
    distancia_euclidea,
    punto_en_poligono,
)

def crear_zonas_nofly(num_poligonos=4, tam_mapa=100.0, hub=(50.0, 50.0)):
    poligonos = []
    intentos = 0
    
    while len(poligonos) < num_poligonos and intentos < 500:
        intentos += 1
        cx = random.uniform(15, tam_mapa - 15)
        cy = random.uniform(15, tam_mapa - 15)
        radio = random.uniform(6, 11)

        if distancia_euclidea((cx, cy), hub) < radio + 8:
            continue

        verts = [
            [round(cx - radio * random.uniform(0.8, 1.15), 2), round(cy - radio * random.uniform(0.8, 1.15), 2)],
            [round(cx + radio * random.uniform(0.8, 1.15), 2), round(cy - radio * random.uniform(0.8, 1.15), 2)],
            [round(cx + radio * random.uniform(0.8, 1.15), 2), round(cy + radio * random.uniform(0.8, 1.15), 2)],
            [round(cx - radio * random.uniform(0.8, 1.15), 2), round(cy + radio * random.uniform(0.8, 1.15), 2)],
        ]

        choca = False
        for p in poligonos:
            for v in verts:
                if punto_en_poligono(v, p):
                    choca = True
                    break
            if choca:
                break
                
        if not choca:
            poligonos.append(verts)

    return poligonos

def punto_valido(pt, poligonos):
    for poly in poligonos:
        if punto_en_poligono(pt, poly):
            return False
    return True

def generar_instancia(n_destinos, seed=42, tam_mapa=100.0):
    random.seed(seed + n_destinos)
    hub = [50.0, 50.0]
    nofly = crear_zonas_nofly(num_poligonos=4, tam_mapa=tam_mapa, hub=hub)

    base_estaciones = [[25.0, 25.0], [75.0, 25.0], [25.0, 75.0], [75.0, 75.0]]
    estaciones = []
    for c in base_estaciones:
        pt = [c[0], c[1]]
        while not punto_valido(pt, nofly):
            pt[0] += random.uniform(-5, 5)
            pt[1] += random.uniform(-5, 5)
        estaciones.append([round(pt[0], 2), round(pt[1], 2)])

    destinos = []
    while len(destinos) < n_destinos:
        pt = [round(random.uniform(5, tam_mapa - 5), 2), round(random.uniform(5, tam_mapa - 5), 2)]
        
        if distancia_euclidea(pt, hub) < 5:
            continue
        if not punto_valido(pt, nofly):
            continue
            
        muy_cerca = False
        for d in destinos:
            if distancia_euclidea(pt, d) < 4:
                muy_cerca = True
                break
        if muy_cerca:
            continue
            
        destinos.append(pt)

    nodos = [{"id": 0, "tipo": "hub", "coords": hub}]
    for i, d in enumerate(destinos, start=1):
        nodos.append({"id": i, "tipo": "destino", "coords": d})
    for j, e in enumerate(estaciones, start=n_destinos + 1):
        nodos.append({"id": j, "tipo": "recarga", "coords": e})

    # Calculamos las rutas libres de obstaculos mediante grafo de visibilidad
    total_nodos = len(nodos)
    aristas = {}
    for i in range(total_nodos):
        aristas[str(i)] = {}
        for j in range(total_nodos):
            if i == j:
                continue
                
            p1 = nodos[i]["coords"]
            p2 = nodos[j]["coords"]
            
            puntos_camino, dist = camino_visibilidad(p1, p2, nofly)
            if puntos_camino is None:
                continue

            dist = round(dist, 3)
            riesgo = round(dist * random.uniform(0.4, 1.2), 3)
            consumo = round(dist * 1.15, 3)

            aristas[str(i)][str(j)] = {
                "distancia": dist,
                "riesgo": riesgo,
                "bateria": consumo,
                "puntos": puntos_camino
            }

    return {
        "n_destinos": n_destinos,
        "capacidad_bateria": 180.0,
        "nodos": nodos,
        "zonas_nofly": nofly,
        "aristas": aristas
    }

def generar_dataset(carpeta="data"):
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)
        
    for n in [10, 15, 20, 25]:
        datos = generar_instancia(n)
        ruta = os.path.join(carpeta, f"instancia_N{n}.json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=2)
        print("Archivo creado:", ruta)

if __name__ == "__main__":
    generar_dataset()
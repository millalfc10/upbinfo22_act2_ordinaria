import heapq
import math

# Devuelve 0 si son colineales, 1 si va en sentido horario y 2 antihorario
def orientacion(p, q, r):
    val = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
    if abs(val) < 1e-9:
        return 0
    if val > 0:
        return 1
    return 2

# Mira si el punto q cae justo encima del segmento pr
def en_segmento(p, q, r):
    if (min(p[0], r[0]) - 1e-9 <= q[0] <= max(p[0], r[0]) + 1e-9 and
        min(p[1], r[1]) - 1e-9 <= q[1] <= max(p[1], r[1]) + 1e-9):
        return True
    return False

# Comprueba si se cortan los segmentos p1-q1 y p2-q2 (tema 7)
def segmentos_se_cruzan(p1, q1, p2, q2):
    o1 = orientacion(p1, q1, p2)
    o2 = orientacion(p1, q1, q2)
    o3 = orientacion(p2, q2, p1)
    o4 = orientacion(p2, q2, q1)

    if o1 != o2 and o3 != o4:
        return True

    if o1 == 0 and en_segmento(p1, p2, q1):
        return True
    if o2 == 0 and en_segmento(p1, q2, q1):
        return True
    if o3 == 0 and en_segmento(p2, p1, q2):
        return True
    if o4 == 0 and en_segmento(p2, q1, q2):
        return True

    return False

# Ray-casting para ver si un punto queda dentro de un poligono
def punto_en_poligono(punto, poligono):
    x, y = punto
    dentro = False
    n = len(poligono)
    p1x, p1y = poligono[0]
    
    for i in range(1, n + 1):
        p2x, p2y = poligono[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        dentro = not dentro
        p1x, p1y = p2x, p2y
        
    return dentro

# Comprueba si el tramo p1-p2 toca o atraviesa alguna zona no-fly
def segmento_cruza_poligono(p1, p2, poligono):
    if punto_en_poligono(p1, poligono) or punto_en_poligono(p2, poligono):
        return True
        
    n = len(poligono)
    for i in range(n):
        v1 = poligono[i]
        v2 = poligono[(i + 1) % n]
        if segmentos_se_cruzan(p1, p2, v1, v2):
            return True
            
    return False

def distancia_euclidea(p1, p2):
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

def tramo_libre(p1, p2, poligonos):
    for poly in poligonos:
        if segmento_cruza_poligono(p1, p2, poly):
            return False
    return True

# Calcula el camino mas corto entre p1 y p2 rodeando las esquinas de los poligonos
def camino_visibilidad(p1, p2, poligonos):
    if tramo_libre(p1, p2, poligonos):
        return [p1, p2], distancia_euclidea(p1, p2)

    # Sacamos las esquinas de los poligonos un poco hacia afuera como puntos de paso
    esquinas = []
    for poly in poligonos:
        cx = sum(v[0] for v in poly) / len(poly)
        cy = sum(v[1] for v in poly) / len(poly)
        for vx, vy in poly:
            dx = vx - cx
            dy = vy - cy
            norma = math.hypot(dx, dy)
            if norma > 0:
                px = round(vx + 0.6 * (dx / norma), 3)
                py = round(vy + 0.6 * (dy / norma), 3)
                if 0 <= px <= 100 and 0 <= py <= 100:
                    esquinas.append([px, py])

    nodos = [p1, p2] + esquinas
    total = len(nodos)

    # Dijkstra sencillo sobre el grafo de visibilidad
    dist = [999999.0] * total
    previo = [-1] * total
    dist[0] = 0.0
    cola = [(0.0, 0)]

    while cola:
        d_act, u = heapq.heappop(cola)
        if u == 1:
            break
        if d_act > dist[u]:
            continue

        for v in range(total):
            if u == v:
                continue
            if tramo_libre(nodos[u], nodos[v], poligonos):
                peso = distancia_euclidea(nodos[u], nodos[v])
                if dist[u] + peso < dist[v]:
                    dist[v] = dist[u] + peso
                    previo[v] = u
                    heapq.heappush(cola, (dist[v], v))

    if dist[1] >= 999999.0:
        return None, None

    # Reconstruimos los puntos del recorrido
    camino = []
    curr = 1
    while curr != -1:
        camino.append(nodos[curr])
        curr = previo[curr]
    camino.reverse()

    return camino, dist[1]
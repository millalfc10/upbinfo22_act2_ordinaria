import math

# Calcula el hipervolumen dominado en 3D (distancia, riesgo, recargas)
# Como las recargas son enteros, sumamos el area 2D por cada nivel de recarga
def calcular_hipervolumen(frontera, ref):
    if not frontera:
        return 0.0

    ref_d, ref_r, ref_c = ref
    validos = []
    for sol in frontera:
        d, r, c = sol["objetivos"]
        if d < ref_d and r < ref_r and c < ref_c:
            validos.append((d, r, c))

    if not validos:
        return 0.0

    min_c = min(p[2] for p in validos)
    hv_total = 0.0

    for nivel_c in range(min_c, ref_c):
        puntos_2d = []
        for d, r, c in validos:
            if c <= nivel_c:
                puntos_2d.append((d, r))

        # Ordenamos por distancia ascendente y riesgo ascendente
        puntos_2d.sort(key=lambda x: (x[0], x[1]))

        area_capa = 0.0
        techo_r = ref_r
        for d, r in puntos_2d:
            if r < techo_r:
                area_capa += (ref_d - d) * (techo_r - r)
                techo_r = r

        hv_total += area_capa

    return round(hv_total, 2)

# Distancia euclidea media entre los puntos de la frontera (normalizados)
def calcular_diversidad(frontera, ref):
    k = len(frontera)
    if k < 2:
        return 0.0

    ref_d, ref_r, ref_c = ref
    norm = []
    for sol in frontera:
        d, r, c = sol["objetivos"]
        norm.append((d / ref_d, r / ref_r, c / ref_c))

    suma_dist = 0.0
    pares = 0
    for i in range(k):
        for j in range(i + 1, k):
            dx = norm[i][0] - norm[j][0]
            dy = norm[i][1] - norm[j][1]
            dz = norm[i][2] - norm[j][2]
            suma_dist += math.sqrt(dx * dx + dy * dy + dz * dz)
            pares += 1

    return round(suma_dist / pares, 4)
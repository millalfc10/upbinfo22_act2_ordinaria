# Planificación multiobjetivo de rutas de drones en entornos urbanos

Proyecto para la Actividad 2 de Algoritmia / Optimización. Resuelve el cálculo de rutas Hamiltonianas para un dron de reparto partiendo y regresando a un hub central, minimizando simultáneamente distancia, riesgo acumulado y paradas de recarga, respetando la autonomía de batería y evitando zonas *no-fly* poligonales.

## Estructura del repositorio

- `exact_bb/`: Algoritmo exacto Branch & Bound con poda guiada por cotas inferiores.
- `geo_heuristic/`: Heurística geométrica basada en grafo de visibilidad (intersección de segmentos) y barrido angular.
- `metaheuristic/`: Metaheurística *Simulated Annealing* multiobjetivo con operadores *swap* y *2-opt*.
- `utils/`: Tests geométricos (orientación, intersección de segmentos, *ray-casting*), generador de instancias, evaluador y métricas de Pareto.
- `data/`: Instancias `.json` generadas para $N \in \{10, 15, 20, 25\}$ destinos y 4 zonas restringidas.
- `results/`: Gráficas y resumen numérico obtenido tras las 5 réplicas experimentales.

## Requisitos y ejecución

Solo requiere Python 3.10+ y `matplotlib` para generar las gráficas:

```bash
pip install matplotlib
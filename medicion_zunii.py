import os
import random
import time
import psutil
from codecarbon import EmissionsTracker

# Eliminar emissions.csv previo si existe para evitar duplicados al re-ejecutar
if os.path.exists("emissions.csv"):
    os.remove("emissions.csv")


def generar_catalogo_zunii(cantidad_prendas=1200):
    """Genera el inventario sintético de jeans vintage de Zunii en memoria."""
    random.seed(42)
    cortes = ["bootcut", "flare", "straight", "baggy", "wide", "slim"]
    marcas = [
        "Levi's 505", "SilverTab", "True Religion", "Miss Me",
        "Carhartt", "Dickies", "BKE", "JNCO", "Wrangler", "Marithé + François Girbaud"
    ]
    catalogo = []
    for i in range(1, cantidad_prendas + 1):
        tiro_cm = random.randint(18, 25)
        precio_compra = random.randint(1500, 6000)
        precio_venta = random.randint(14000, 32000)
        catalogo.append({
            "id": f"J{i:04d}",
            "marca": random.choice(marcas),
            "corte": random.choice(cortes),
            "tiro_cm": tiro_cm,
            "categoria_tiro": "low_rise" if tiro_cm <= 21 else ("mid_rise" if tiro_cm <= 24 else "high_rise"),
            "talla": random.choice([34, 36, 38, 40, 42]),
            "precio_compra": precio_compra,
            "precio_venta": precio_venta,
            "ganancia_neta": precio_venta - precio_compra
        })
    return catalogo


def ejecutar_escenario(nombre_proyecto, funcion_proceso, *args):
    """Envuelve la ejecución con CodeCarbon y registra métricas adicionales de hardware."""
    proceso_actual = psutil.Process(os.getpid())
    proceso_actual.cpu_percent(interval=None)  # Inicializa lectura base CPU

    tracker = EmissionsTracker(
        project_name=nombre_proyecto,
        output_dir=".",
        output_file="emissions.csv",
        save_to_file=True,
        log_level="error"  # Mantiene la consola limpia mostrando solo el resumen final
    )

    inicio = time.perf_counter()
    tracker.start()

    resultado = funcion_proceso(*args)

    emisiones_kg = tracker.stop()
    duracion_seg = time.perf_counter() - inicio
    uso_cpu = proceso_actual.cpu_percent(interval=None)
    ram_mb = proceso_actual.memory_info().rss / (1024 * 1024)

    # Obtener energía consumida en kWh desde el objeto final del tracker
    energia_kwh = tracker.final_emissions_data.energy_consumed
    energia_wh = energia_kwh * 1000
    energia_joules = energia_wh * 3600
    emisiones_gco2 = emisiones_kg * 1000

    print(f"[{nombre_proyecto}]")
    print(f"  Tiempo: {duracion_seg:.4f} s | Energía: {energia_wh:.6f} Wh ({energia_joules:.2f} J)")
    print(f"  Emisiones: {emisiones_gco2:.6f} gCO2eq | CPU: {uso_cpu:.1f}% | RAM: {ram_mb:.1f} MB")
    print("-" * 70)
    return resultado


# --- LÓGICA DE NEGOCIO ZUNII ---

def simular_operacion_normal(catalogo, num_visitas, num_ventas):
    """Filtra catálogo por medidas de tiro y consolida ganancias de ventas."""
    resultados_busqueda = 0
    for v in range(num_visitas):
        tiro_buscado = "low_rise" if v % 2 == 0 else "mid_rise"
        filtrados = [p for p in catalogo if p["categoria_tiro"] == tiro_buscado]
        resultados_busqueda += len(filtrados)

    ventas_muestra = catalogo[:num_ventas]
    ganancia_total = sum(p["ganancia_neta"] for p in ventas_muestra)
    return resultados_busqueda, ganancia_total


def stress_test_sin_optimizar(catalogo, total_consultas):
    """Pico 10x (50.000 consultas): Búsqueda iterativa lineal O(n) sin indexar."""
    total_encontrados = 0
    for i in range(total_consultas):
        tiro_objetivo = 18 + (i % 7)  # Busca medidas exactas entre 18 y 24 cm
        corte_objetivo = "bootcut" if i % 2 == 0 else "flare"
        # Fuerza bruta: recorre toda la lista en cada request
        coincidencias = [
            p for p in catalogo
            if p["tiro_cm"] == tiro_objetivo and p["corte"] == corte_objetivo
        ]
        total_encontrados += len(coincidencias)
    return total_encontrados


def stress_test_optimizado(catalogo, total_consultas):
    """Pico 10x (50.000 consultas): Búsqueda indexada en memoria O(1) con caché."""
    # Pre-indexación en diccionario (se construye 1 sola vez)
    indice_cache = {}
    for p in catalogo:
        clave = (p["tiro_cm"], p["corte"])
        if clave not in indice_cache:
            indice_cache[clave] = []
        indice_cache[clave].append(p)

    total_encontrados = 0
    for i in range(total_consultas):
        tiro_objetivo = 18 + (i % 7)
        corte_objetivo = "bootcut" if i % 2 == 0 else "flare"
        coincidencias = indice_cache.get((tiro_objetivo, corte_objetivo), [])
        total_encontrados += len(coincidencias)
    return total_encontrados


if __name__ == "__main__":
    print("Iniciando auditoría energética Green Software — Plataforma Zunii...\n")
    catalogo_zunii = generar_catalogo_zunii(1200)

    # 1. Operación Diaria Base (165 visitas, 17 ventas)
    ejecutar_escenario("Operacion_Diaria_Base", simular_operacion_normal, catalogo_zunii, 165, 17)

    # 2. Cierre Mensual Base (5.000 MAU, 500 ventas)
    ejecutar_escenario("Cierre_Mensual_Base", simular_operacion_normal, catalogo_zunii, 5000, 500)

    # 3. Drop Y2K Stress Test Sin Optimizar (50.000 consultas O(n))
    ejecutar_escenario("Drop_Y2K_Sin_Optimizar", stress_test_sin_optimizar, catalogo_zunii, 50000)

    # 4. Drop Y2K Stress Test Optimizado (50.000 consultas O(1))
    ejecutar_escenario("Drop_Y2K_Optimizado", stress_test_optimizado, catalogo_zunii, 50000)

    print("Medición completada. Datos guardados en 'emissions.csv'.")
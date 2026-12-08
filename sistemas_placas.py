"""
Sistema de medición en línea del ancho de la placa de yeso
Fundamentos de Programación 1 (1FIS0274) - UPC EPE

Programa de consola con menú interactivo que:
  - Registra mediciones (manuales o simuladas desde la cámara/sensor).
  - Guarda las últimas 15 lecturas en arreglos (la más reciente primero).
  - Clasifica cada placa según la tolerancia (121 cm a 123 cm).
  - Activa alarmas de rango, de límite crítico y de sensor congelado.
  - Calcula estadísticas: media, mediana, moda, desviación estándar, Cp y Cpk.
  - Guarda un histórico en CSV y genera gráficos con matplotlib.

Uso:
    pip install matplotlib
    python sistema_placas.py
"""

import csv
import os
import random
from datetime import datetime

try:
    import matplotlib.pyplot as plt
    MATPLOTLIB_DISPONIBLE = True
except ImportError:
    MATPLOTLIB_DISPONIBLE = False


# =====================================================================
# 1. CONSTANTES DEL PROCESO
# =====================================================================
ANCHO_NOMINAL = 122.0          # cm (placa estándar de 1.22 m)
TOLERANCIA_MIN = 121.0         # cm, límite inferior de especificación
TOLERANCIA_MAX = 123.0         # cm, límite superior de especificación
LIMITE_CRITICO = 120.0         # cm, por debajo se detiene la línea
RATIO_CM_PIXEL = 0.1           # cada pixel de la cámara equivale a 0.1 cm
DESVIACION_SENSOR = 8          # variación simulada de la cámara, en pixeles
PROBABILIDAD_DEFECTO = 0.05    # 5 % de placas simuladas con un defecto

MAX_DATOS = 15                 # lecturas que se muestran en pantalla
LECTURAS_FUERA_SEGUIDAS = 3    # placas fuera de rango seguidas => alarma de rango
LECTURAS_IGUALES_MAX = 4       # lecturas idénticas seguidas => sensor congelado

ARCHIVO_HISTORICO = "historico_placas.csv"
CARPETA_GRAFICOS = "graficos"

ESTADO_NORMAL = "NORMAL"
ESTADO_BAJO = "BAJO_TOLERANCIA"
ESTADO_ALTO = "SOBRE_TOLERANCIA"
ESTADO_CRITICO = "CRITICO_INFERIOR"


# =====================================================================
# 2. FUNCIONES DE ENTRADA (validación de datos del usuario)
# =====================================================================
def pedir_decimal(mensaje, minimo, maximo):
    """Pide un número decimal hasta que el usuario escriba uno válido."""
    while True:
        texto = input(mensaje).strip().replace(",", ".")
        try:
            valor = float(texto)
            if minimo <= valor <= maximo:
                return valor
            print(f"  [!] El valor debe estar entre {minimo} y {maximo}.")
        except ValueError:
            print("  [!] Escribe un número válido (ejemplo: 122.3).")


def pedir_entero(mensaje, minimo, maximo):
    """Pide un número entero hasta que el usuario escriba uno válido."""
    while True:
        texto = input(mensaje).strip()
        if texto.isdigit() and minimo <= int(texto) <= maximo:
            return int(texto)
        print(f"  [!] Escribe un número entero entre {minimo} y {maximo}.")


def confirmar(mensaje):
    """Devuelve True si el usuario responde 's'."""
    respuesta = input(mensaje + " (s/n): ").strip().lower()
    return respuesta == "s"


# =====================================================================
# 3. FUNCIONES DE PROCESO: medición y clasificación
# =====================================================================
def lectura_valida(pixeles):
    """Una lectura de la cámara es válida solo si es un número positivo."""
    return (type(pixeles) == int or type(pixeles) == float) and pixeles > 0


def convertir_pixeles_a_cm(pixeles):
    """La cámara entrega el ancho en pixeles; se convierte a centímetros."""
    return round(pixeles * RATIO_CM_PIXEL, 1)


def simular_lectura_camara():
    """Simula la cantidad de pixeles que mide la cámara para una placa."""
    pixeles = random.gauss(ANCHO_NOMINAL / RATIO_CM_PIXEL, DESVIACION_SENSOR)
    if random.random() < PROBABILIDAD_DEFECTO:          # placa con defecto
        pixeles += random.choice([-1, 1]) * random.uniform(20, 35)
    return int(pixeles)


def clasificar_placa(ancho):
    """Devuelve el estado de la placa según la tolerancia."""
    if ancho < LIMITE_CRITICO:
        return ESTADO_CRITICO
    elif ancho < TOLERANCIA_MIN:
        return ESTADO_BAJO
    elif ancho > TOLERANCIA_MAX:
        return ESTADO_ALTO
    else:
        return ESTADO_NORMAL


def insertar_al_inicio(arreglo, valor):
    """
    Desplaza el arreglo una posición a la derecha y escribe el valor
    en la posición 0 (la lectura más reciente queda primero y la más
    antigua se descarta).
    """
    n = len(arreglo)
    for i in range(n - 1, 0, -1):
        arreglo[i] = arreglo[i - 1]
    arreglo[0] = valor


def registrar_medicion(arreglo_ancho, arreglo_fechas, cantidad, ancho):
    """Guarda una medición en los arreglos y en el histórico CSV."""
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    estado = clasificar_placa(ancho)

    insertar_al_inicio(arreglo_ancho, ancho)
    insertar_al_inicio(arreglo_fechas, fecha)
    guardar_historico(fecha, ancho, estado)

    if cantidad < MAX_DATOS:
        cantidad += 1
    return cantidad, estado


# =====================================================================
# 4. FUNCIONES DE ESTADÍSTICA (implementadas con estructuras repetitivas)
# =====================================================================
def ordenar_insercion(datos):
    """Devuelve una copia ordenada de menor a mayor (método de inserción)."""
    ordenados = datos[:]
    for i in range(1, len(ordenados)):
        actual = ordenados[i]
        j = i - 1
        while j >= 0 and ordenados[j] > actual:
            ordenados[j + 1] = ordenados[j]
            j -= 1
        ordenados[j + 1] = actual
    return ordenados


def calcular_media(datos):
    suma = 0.0
    for valor in datos:
        suma += valor
    return suma / len(datos)


def calcular_mediana(datos):
    ordenados = ordenar_insercion(datos)
    n = len(ordenados)
    mitad = n // 2
    if n % 2 == 0:
        return (ordenados[mitad - 1] + ordenados[mitad]) / 2
    return ordenados[mitad]


def calcular_modas(datos):
    """
    Devuelve un arreglo con los valores que más se repiten (puede haber
    más de una moda). Si ningún valor se repite, devuelve un arreglo vacío.
    """
    repeticiones_mayor = 1
    modas = []
    for i in range(len(datos)):
        repeticiones = 0
        for j in range(len(datos)):
            if datos[i] == datos[j]:
                repeticiones += 1
        if repeticiones > repeticiones_mayor:
            repeticiones_mayor = repeticiones
            modas = [datos[i]]
        elif repeticiones == repeticiones_mayor and repeticiones > 1 and datos[i] not in modas:
            modas.append(datos[i])
    return ordenar_insercion(modas)


def calcular_desviacion(datos):
    """Desviación estándar muestral."""
    n = len(datos)
    if n < 2:
        return 0.0
    media = calcular_media(datos)
    suma_cuadrados = 0.0
    for valor in datos:
        suma_cuadrados += (valor - media) ** 2
    return (suma_cuadrados / (n - 1)) ** 0.5


def calcular_capacidad(datos):
    """
    Índices de capacidad del proceso:
      Cp  = (LSE - LIE) / (6 * desviación)   -> ¿el proceso cabe en la tolerancia?
      Cpk = min(LSE - media, media - LIE) / (3 * desviación) -> ¿está centrado?
    Un proceso se considera capaz cuando Cp y Cpk son >= 1.33.
    """
    desviacion = calcular_desviacion(datos)
    if desviacion == 0:
        return None, None
    media = calcular_media(datos)
    cp = (TOLERANCIA_MAX - TOLERANCIA_MIN) / (6 * desviacion)
    cpk = min(TOLERANCIA_MAX - media, media - TOLERANCIA_MIN) / (3 * desviacion)
    return cp, cpk


def contar_estados(estados):
    """Cuenta cuántas placas hay en cada estado."""
    conteo = {ESTADO_NORMAL: 0, ESTADO_BAJO: 0, ESTADO_ALTO: 0, ESTADO_CRITICO: 0}
    for estado in estados:
        if estado in conteo:
            conteo[estado] += 1
    return conteo


# =====================================================================
# 5. FUNCIONES DE ALARMA
#    (las lecturas llegan de la más reciente a la más antigua)
# =====================================================================
def alarma_limite_critico(lecturas):
    """Se activa si alguna placa está por debajo del límite crítico."""
    i = 0
    while i < len(lecturas):
        if lecturas[i] < LIMITE_CRITICO:
            return True
        i += 1
    return False


def alarma_rango(lecturas):
    """Se activa si las últimas N placas seguidas están fuera de tolerancia."""
    if len(lecturas) < LECTURAS_FUERA_SEGUIDAS:
        return False
    for i in range(LECTURAS_FUERA_SEGUIDAS):
        if clasificar_placa(lecturas[i]) == ESTADO_NORMAL:
            return False
    return True


def alarma_sensor_congelado(lecturas):
    """Se activa si la cámara repite el mismo valor N veces seguidas."""
    iguales = 1
    for i in range(1, len(lecturas)):
        if lecturas[i] == lecturas[i - 1]:
            iguales += 1
            if iguales >= LECTURAS_IGUALES_MAX:
                return True
        else:
            iguales = 1
    return False


def revisar_alarmas(lecturas):
    """Devuelve una lista de textos con las alarmas activas."""
    alarmas = []
    if alarma_limite_critico(lecturas):
        alarmas.append(f"LÍMITE CRÍTICO: hay placas por debajo de {LIMITE_CRITICO} cm.")
    if alarma_rango(lecturas):
        alarmas.append(f"RANGO: {LECTURAS_FUERA_SEGUIDAS} placas seguidas fuera de "
                       f"{TOLERANCIA_MIN}-{TOLERANCIA_MAX} cm. Revisar la cortadora.")
    if alarma_sensor_congelado(lecturas):
        alarmas.append(f"SENSOR: {LECTURAS_IGUALES_MAX} lecturas idénticas seguidas. "
                       "Posible cámara congelada.")
    return alarmas


# =====================================================================
# 6. FUNCIONES DE ARCHIVO (histórico CSV)
# =====================================================================
def guardar_historico(fecha, ancho, estado):
    archivo_nuevo = not os.path.exists(ARCHIVO_HISTORICO)
    with open(ARCHIVO_HISTORICO, mode="a", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        if archivo_nuevo:
            escritor.writerow(["Fecha_Hora", "Ancho_cm", "Estado"])
        escritor.writerow([fecha, ancho, estado])


def leer_historico():
    """Devuelve tres arreglos (fechas, anchos, estados) en orden cronológico."""
    fechas, anchos, estados = [], [], []
    if not os.path.exists(ARCHIVO_HISTORICO):
        return fechas, anchos, estados
    with open(ARCHIVO_HISTORICO, mode="r", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            fechas.append(fila["Fecha_Hora"])
            anchos.append(float(fila["Ancho_cm"]))
            estados.append(fila["Estado"])
    return fechas, anchos, estados


# =====================================================================
# 7. FUNCIONES DE SALIDA (pantalla)
# =====================================================================
def mostrar_ultimas(arreglo_ancho, arreglo_fechas, cantidad):
    if cantidad == 0:
        print("\n  Aún no hay mediciones registradas.")
        return
    print(f"\n=== ÚLTIMAS {cantidad} MEDICIONES (la más reciente primero) ===")
    print(f"{'N°':>3}  {'Fecha y hora':<20} {'Ancho (cm)':>10}  Estado")
    print("-" * 55)
    for i in range(cantidad):
        ancho = arreglo_ancho[i]
        print(f"{i + 1:>3}  {arreglo_fechas[i]:<20} {ancho:>10.1f}  {clasificar_placa(ancho)}")


def mostrar_estadisticas(datos, titulo):
    if len(datos) == 0:
        print("\n  No hay datos para calcular estadísticas.")
        return
    conteo = contar_estados([clasificar_placa(a) for a in datos])
    total = len(datos)
    conformes = conteo[ESTADO_NORMAL]
    modas = calcular_modas(datos)
    if len(modas) == 0:
        texto_moda = "sin moda"
    else:
        texto_moda = ""
        for i in range(len(modas)):
            if i > 0:
                texto_moda += ", "
            texto_moda += f"{modas[i]:.1f}"
        texto_moda += " cm"
    cp, cpk = calcular_capacidad(datos)

    print(f"\n=== ESTADÍSTICAS: {titulo} ===")
    print(f"Placas analizadas        : {total}")
    print(f"Media                    : {calcular_media(datos):.2f} cm")
    print(f"Mediana                  : {calcular_mediana(datos):.2f} cm")
    print(f"Moda                     : {texto_moda}")
    print(f"Desviación estándar      : {calcular_desviacion(datos):.3f} cm")
    print(f"Mínimo / Máximo          : {min(datos):.1f} / {max(datos):.1f} cm")
    print(f"Placas conformes         : {conformes} ({conformes / total * 100:.1f} %)")
    print(f"Bajo tolerancia          : {conteo[ESTADO_BAJO]}")
    print(f"Sobre tolerancia         : {conteo[ESTADO_ALTO]}")
    print(f"Críticas (< {LIMITE_CRITICO} cm)    : {conteo[ESTADO_CRITICO]}")
    if cp is not None:
        veredicto = "proceso CAPAZ" if cpk >= 1.33 else "proceso NO capaz, requiere ajuste"
        print(f"Cp / Cpk                 : {cp:.2f} / {cpk:.2f}  -> {veredicto}")


def mostrar_alarmas(lecturas):
    alarmas = revisar_alarmas(lecturas)
    if len(alarmas) == 0:
        print("\n  [OK] Sin alarmas activas.")
    else:
        print("\n  *** ALARMAS ACTIVAS ***")
        for texto in alarmas:
            print("  [ALARMA] " + texto)


# =====================================================================
# 8. GRÁFICOS (matplotlib)
# =====================================================================
COLORES_ESTADO = {
    ESTADO_NORMAL: "#2e7d32",
    ESTADO_BAJO: "#f9a825",
    ESTADO_ALTO: "#ef6c00",
    ESTADO_CRITICO: "#c62828",
}


NOMBRES_ESTADO = {
    ESTADO_NORMAL: "Conforme",
    ESTADO_BAJO: "Bajo tolerancia",
    ESTADO_ALTO: "Sobre tolerancia",
    ESTADO_CRITICO: "Crítico inferior",
}


def dibujar_tendencia(eje, anchos, estados):
    x = list(range(1, len(anchos) + 1))
    eje.plot(x, anchos, color="#607d8b", linewidth=1, zorder=1)
    colores = [COLORES_ESTADO[e] for e in estados]
    eje.scatter(x, anchos, c=colores, s=25, zorder=2)
    eje.axhspan(TOLERANCIA_MIN, TOLERANCIA_MAX, color="#2e7d32", alpha=0.08)
    eje.axhline(ANCHO_NOMINAL, color="#2e7d32", linestyle="--", linewidth=1,
                label=f"Nominal {ANCHO_NOMINAL} cm")
    eje.axhline(TOLERANCIA_MIN, color="#f9a825", linestyle=":", label="Tolerancia")
    eje.axhline(TOLERANCIA_MAX, color="#f9a825", linestyle=":")
    eje.axhline(LIMITE_CRITICO, color="#c62828", linestyle="--", linewidth=1,
                label=f"Crítico {LIMITE_CRITICO} cm")
    eje.set_title("Tendencia del ancho por placa")
    eje.set_xlabel("N° de placa")
    eje.set_ylabel("Ancho (cm)")
    eje.legend(fontsize=8, loc="lower right")


def dibujar_histograma(eje, anchos):
    eje.hist(anchos, bins=15, color="#546e7a", edgecolor="white")
    eje.axvline(TOLERANCIA_MIN, color="#f9a825", linestyle=":", label="Tolerancia")
    eje.axvline(TOLERANCIA_MAX, color="#f9a825", linestyle=":")
    eje.axvline(calcular_media(anchos), color="#1565c0", linestyle="--",
                label=f"Media {calcular_media(anchos):.2f} cm")
    eje.set_title("Distribución del ancho")
    eje.set_xlabel("Ancho (cm)")
    eje.set_ylabel("Cantidad de placas")
    eje.legend(fontsize=8)


def dibujar_conformidad(eje, estados):
    conteo = contar_estados(estados)
    etiquetas, valores, colores = [], [], []
    for estado in conteo:
        if conteo[estado] > 0:
            total = len(estados)
            porcentaje = conteo[estado] / total * 100
            etiquetas.append(f"{NOMBRES_ESTADO[estado]}: {conteo[estado]} ({porcentaje:.1f} %)")
            valores.append(conteo[estado])
            colores.append(COLORES_ESTADO[estado])
    eje.pie(valores, colors=colores, startangle=90,
            wedgeprops={"edgecolor": "white"})
    eje.legend(etiquetas, loc="center left", bbox_to_anchor=(0.9, 0.5), fontsize=8)
    eje.set_title("Conformidad de placas")


def dibujar_indicadores(eje, anchos, estados):
    conteo = contar_estados(estados)
    cp, cpk = calcular_capacidad(anchos)
    texto = (
        f"Placas: {len(anchos)}\n"
        f"Media: {calcular_media(anchos):.2f} cm\n"
        f"Desv. estándar: {calcular_desviacion(anchos):.3f} cm\n"
        f"Conformes: {conteo[ESTADO_NORMAL] / len(anchos) * 100:.1f} %\n"
    )
    if cp is not None:
        texto += f"Cp: {cp:.2f}   Cpk: {cpk:.2f}"
    eje.axis("off")
    eje.text(0.05, 0.5, texto, fontsize=11, va="center", family="monospace")
    eje.set_title("Indicadores")


def guardar_y_mostrar(figura, nombre):
    os.makedirs(CARPETA_GRAFICOS, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta = os.path.join(CARPETA_GRAFICOS, f"{nombre}_{marca}.png")
    figura.tight_layout()
    figura.savefig(ruta, dpi=150)
    print(f"  [OK] Gráfico guardado en: {ruta}")
    plt.show()
    plt.close(figura)


def menu_graficos():
    if not MATPLOTLIB_DISPONIBLE:
        print("\n  [!] matplotlib no está instalado. Ejecuta: pip install matplotlib")
        return
    _, anchos, estados = leer_historico()
    if len(anchos) < 2:
        print("\n  [!] Se necesitan al menos 2 mediciones en el histórico.")
        return

    print("\n--- GRÁFICOS (datos del histórico) ---")
    print("1. Tendencia del ancho")
    print("2. Histograma de distribución")
    print("3. Conformidad (gráfico circular)")
    print("4. Panel completo (los tres + indicadores)")
    print("0. Volver")
    opcion = pedir_entero("Elige una opción: ", 0, 4)

    if opcion == 1:
        figura, eje = plt.subplots(figsize=(9, 4.5))
        dibujar_tendencia(eje, anchos, estados)
        guardar_y_mostrar(figura, "tendencia")
    elif opcion == 2:
        figura, eje = plt.subplots(figsize=(7, 4.5))
        dibujar_histograma(eje, anchos)
        guardar_y_mostrar(figura, "histograma")
    elif opcion == 3:
        figura, eje = plt.subplots(figsize=(6, 5))
        dibujar_conformidad(eje, estados)
        guardar_y_mostrar(figura, "conformidad")
    elif opcion == 4:
        figura, ejes = plt.subplots(2, 2, figsize=(12, 8))
        dibujar_tendencia(ejes[0][0], anchos, estados)
        dibujar_histograma(ejes[0][1], anchos)
        dibujar_conformidad(ejes[1][0], estados)
        dibujar_indicadores(ejes[1][1], anchos, estados)
        figura.suptitle("Control de calidad del ancho de placas de yeso", fontsize=14)
        guardar_y_mostrar(figura, "panel")


# =====================================================================
# 9. MENÚ PRINCIPAL
# =====================================================================
def mostrar_menu():
    print("\n" + "=" * 55)
    print("  SISTEMA DE MEDICIÓN DEL ANCHO DE PLACAS DE YESO")
    print(f"  Tolerancia: {TOLERANCIA_MIN} a {TOLERANCIA_MAX} cm")
    print("=" * 55)
    print("1. Registrar medición manual")
    print("2. Simular lecturas de la cámara")
    print("3. Ver últimas mediciones")
    print("4. Ver estadísticas de las últimas mediciones")
    print("5. Revisar alarmas")
    print("6. Reporte del histórico completo")
    print("7. Gráficos")
    print("8. Reiniciar histórico")
    print("0. Salir")


def cargar_ultimas_del_historico(arreglo_ancho, arreglo_fechas):
    """Al iniciar, llena los arreglos con las últimas lecturas del CSV."""
    fechas, anchos, _ = leer_historico()
    cantidad = 0
    for i in range(len(anchos)):                 # del más antiguo al más reciente
        insertar_al_inicio(arreglo_ancho, anchos[i])
        insertar_al_inicio(arreglo_fechas, fechas[i])
        if cantidad < MAX_DATOS:
            cantidad += 1
    return cantidad


def principal():
    arreglo_ancho = [0.0] * MAX_DATOS
    arreglo_fechas = [""] * MAX_DATOS
    cantidad = cargar_ultimas_del_historico(arreglo_ancho, arreglo_fechas)
    opcion = -1
    if cantidad > 0:
        print(f"Se cargaron las últimas {cantidad} mediciones de {ARCHIVO_HISTORICO}.")

    while opcion != 0:
        mostrar_menu()
        opcion = pedir_entero("Elige una opción: ", 0, 8)

        if opcion == 1:
            ancho = pedir_decimal("Ancho de la placa (cm): ", 100, 140)
            cantidad, estado = registrar_medicion(arreglo_ancho, arreglo_fechas,
                                                  cantidad, round(ancho, 1))
            print(f"  Registrada: {ancho:.1f} cm -> {estado}")
            mostrar_alarmas(arreglo_ancho[:cantidad])

        elif opcion == 2:
            n = pedir_entero("¿Cuántas placas simular? (1-500): ", 1, 500)
            texto = input("Semilla para repetir la misma simulación "
                          "(Enter = aleatoria): ").strip()
            if texto.isdigit():
                random.seed(int(texto))
            descartadas = 0
            for numero in range(1, n + 1):
                pixeles = simular_lectura_camara()
                if not lectura_valida(pixeles):
                    print(f"  Placa {numero}: lectura descartada ({pixeles} px)")
                    descartadas += 1
                else:
                    ancho = convertir_pixeles_a_cm(pixeles)
                    cantidad, _ = registrar_medicion(arreglo_ancho, arreglo_fechas,
                                                     cantidad, ancho)
            print(f"  [OK] {n - descartadas} placas simuladas y guardadas en "
                  f"{ARCHIVO_HISTORICO} ({descartadas} descartadas).")
            mostrar_alarmas(arreglo_ancho[:cantidad])

        elif opcion == 3:
            mostrar_ultimas(arreglo_ancho, arreglo_fechas, cantidad)

        elif opcion == 4:
            mostrar_estadisticas(arreglo_ancho[:cantidad], f"últimas {cantidad} placas")

        elif opcion == 5:
            mostrar_alarmas(arreglo_ancho[:cantidad])

        elif opcion == 6:
            _, anchos, _ = leer_historico()
            mostrar_estadisticas(anchos, "histórico completo")

        elif opcion == 7:
            menu_graficos()

        elif opcion == 8:
            if confirmar("¿Seguro que quieres borrar el histórico?"):
                if os.path.exists(ARCHIVO_HISTORICO):
                    os.remove(ARCHIVO_HISTORICO)
                arreglo_ancho = [0.0] * MAX_DATOS
                arreglo_fechas = [""] * MAX_DATOS
                cantidad = 0
                print("  [OK] Histórico reiniciado.")

    print("\nPrograma finalizado. ¡Hasta luego!")


if __name__ == "__main__":
    principal()

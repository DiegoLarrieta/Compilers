"""
main.py - Compila y ejecuta un programa BabyDuck.

Uso:
    python main.py programas/factorial.bd                 # compila y ejecuta
    python main.py programas/factorial.bd --cuadruplos    # además, constantes y cuádruplos
    python main.py programas/factorial.bd --tablas        # además, el directorio con direcciones
    python main.py programas/factorial.bd --traza         # además, las pilas del compilador
    python main.py programas/factorial.bd --memoria       # además, la memoria al terminar

Primero compila (léxico, sintaxis, semántica y cuádruplos). Si no hay errores,
la máquina virtual ejecuta los cuádruplos y lo que imprime el programa sale aquí.
"""

import sys

from maquina_virtual.maquina import MaquinaVirtual
from parser import compilar
from semantica.errores import ErrorBabyDuck


def main(argumentos):
    if not argumentos:
        print(__doc__)
        return 2

    ruta = argumentos[0]
    with open(ruta, encoding="utf-8") as archivo:
        codigo = archivo.read()

    try:
        compilacion = compilar(codigo, con_traza="--traza" in argumentos)
    except ErrorBabyDuck as error:
        print(f"{ruta}: {error}")
        return 1

    if "--tablas" in argumentos:
        print("DIRECTORIO DE FUNCIONES Y TABLAS DE VARIABLES (con direcciones)")
        print(compilacion.directorio.como_texto())
        print()

    if "--traza" in argumentos:
        print("PILAS PASO A PASO")
        print(compilacion.generador.traza_como_texto())
        print()

    if "--cuadruplos" in argumentos:
        print("TABLA DE CONSTANTES")
        print(compilacion.direcciones.tabla_constantes.como_texto() or "  (vacía)")
        print()
        print("FILA DE CUÁDRUPLOS (direcciones | nombres)")
        print(compilacion.generador.como_texto() or "(vacía)")
        print()

    print("SALIDA DEL PROGRAMA")
    maquina = MaquinaVirtual(compilacion)
    try:
        maquina.ejecutar()
    except ErrorBabyDuck as error:
        print(f"{ruta}: {error}")
        return 1

    if "--memoria" in argumentos:
        print()
        print("MEMORIA AL TERMINAR")
        print(maquina.memoria_como_texto())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

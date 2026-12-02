"""
legible.py - Solo para las pruebas: traduce los cuádruplos de direcciones a nombres.

    (+, 1001, 5000, 5001)    ->    ("+", "b", "t1", "t2")

El generador solo guarda direcciones. Aquí los nombres se sacan de:
  - el directorio: variables globales, locales/parámetros de cada función y buzones;
  - la tabla de constantes: su valor ("hola" se muestra entre comillas);
  - los temporales: t1, t2, ... en el orden en que aparecen, desde t1 en cada
    función y en main.
"""

from semantica.direcciones import CONSTANTE, GLOBAL, LETRERO, LOCAL, TEMPORAL, segmento_y_tipo
from semantica.directorio import TIPO_PROGRAMA

SALTOS = ("GOTO", "GOTOF", "GOSUB")   # su resultado es un número de cuádruplo, no una dirección


def legibles(compilacion):
    """Lista de tuplas (operador, izq, der, resultado) con nombres."""
    directorio = compilacion.directorio
    constantes = compilacion.direcciones.tabla_constantes
    funciones = [f for f in directorio.funciones.values() if f.tipo != TIPO_PROGRAMA]
    cuadruplos = compilacion.cuadruplos

    globales = {}
    for funcion in directorio.funciones.values():
        if funcion.tipo == TIPO_PROGRAMA:
            globales.update({v.direccion: v.nombre for v in funcion.variables})
        elif funcion.direccion_retorno is not None:
            globales[funcion.direccion_retorno] = funcion.nombre

    def locales_de(funcion):
        return {v.direccion: v.nombre for v in funcion.variables} if funcion else {}

    def funcion_en(numero):
        """La función cuyo cuerpo contiene el cuádruplo `numero` (None = main)."""
        actual = None
        for funcion in funciones:
            if funcion.inicio is not None and funcion.inicio <= numero:
                if actual is None or funcion.inicio > actual.inicio:
                    actual = funcion
        inicio_main = cuadruplos[0].resultado
        return None if inicio_main is not None and numero >= inicio_main else actual

    resultado = []
    temporales, region = {}, "inicio"
    llamadas = []   # funciones con ERA abierto, para nombrar el parámetro de PARAM
    for numero, c in enumerate(cuadruplos, start=1):
        funcion = funcion_en(numero)
        if funcion is not region:
            region, temporales = funcion, {}
        locales = locales_de(funcion)

        def nombre(direccion, locales=locales):
            if direccion is None or isinstance(direccion, str):
                return direccion
            segmento, tipo = segmento_y_tipo(direccion)
            if segmento == TEMPORAL:
                if direccion not in temporales:
                    temporales[direccion] = f"t{len(temporales) + 1}"
                return temporales[direccion]
            if segmento == CONSTANTE:
                valor = constantes.valor_de(direccion)
                return f'"{valor}"' if tipo == LETRERO else valor
            if segmento == LOCAL:
                return locales.get(direccion, direccion)
            if segmento == GLOBAL:
                return globales.get(direccion, direccion)
            return direccion

        if c.operador == "ERA":
            llamadas.append(directorio.funciones[c.resultado])
        if c.operador == "PARAM":
            final = nombre(c.resultado, locales_de(llamadas[-1]))
        elif c.operador in SALTOS:
            final = c.resultado
        else:
            final = nombre(c.resultado)
        if c.operador == "GOSUB":
            llamadas.pop()
        resultado.append((c.operador, nombre(c.izquierdo), nombre(c.derecho), final))
    return resultado


def texto(tupla):
    """("+", "a", None, "t1") -> "(+, a, _, t1)" """
    return "(" + ", ".join("_" if campo is None else str(campo) for campo in tupla) + ")"

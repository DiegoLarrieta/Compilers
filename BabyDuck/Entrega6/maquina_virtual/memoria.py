"""
memoria.py - La memoria de ejecución de la máquina virtual.

Mapa de memoria de ejecución
----------------------------

    ┌──────────────────────────────────────────────┐
    │ MEMORIA GLOBAL       int[ ]  float[ ]        │  vive todo el programa
    ├──────────────────────────────────────────────┤
    │ MEMORIA CONSTANTE    int[ ]  float[ ]        │  se llena al empezar con la
    │                      letrero[ ]              │  tabla de constantes
    ├──────────────────────────────────────────────┤
    │ PILA DE EJECUCIÓN (registros de activación)  │
    │   ┌────────────────────────────────────────┐ │
    │   │ cuenta  local[ ] temporal[ ] regreso 9 │ │ <- tope: la memoria actual
    │   ├────────────────────────────────────────┤ │
    │   │ cuenta  local[ ] temporal[ ] regreso 9 │ │
    │   ├────────────────────────────────────────┤ │
    │   │ main    temporal[ ]                    │ │ <- siempre en el fondo
    │   └────────────────────────────────────────┘ │
    ├──────────────────────────────────────────────┤
    │ PENDIENTES: registros que creó ERA y que     │
    │ todavía no entran (PARAM escribe aquí)       │
    └──────────────────────────────────────────────┘
    IP: número del cuádruplo que se va a ejecutar

Cómo una dirección virtual encuentra su casilla
-----------------------------------------------
La dirección ya trae el segmento y el tipo (ver semantica/direcciones.py). Con eso:

    dirección 3001
      1. ¿en qué rango cae?   3000-3999 -> segmento local, tipo int
      2. ¿cuál memoria?       local -> la del registro que está en el tope
      3. desplazamiento       3001 - 3000 = 1
      4. casilla              registro_actual.local.int[1]

Es una resta y un acceso a un arreglo: no se buscan nombres ni tipos.

¿Por qué la recursión no se pisa? La dirección 3000 es la misma en todas las
llamadas a una función; lo que cambia es CUÁL registro está en el tope.
"""

from semantica.direcciones import BASES, LOCAL, TEMPORAL, segmento_y_tipo
from semantica.errores import ErrorEjecucion


class MemoriaEjecucion:
    """
    UN segmento de memoria en ejecución: un arreglo por cada tipo.

    El tamaño de cada arreglo es el que contó el compilador (los `recursos`
    del directorio), así que no se aparta ni una casilla de más.

        MemoriaEjecucion(LOCAL, {"int": 2, "float": 1})
            int   -> [None, None]      direcciones 3000 y 3001
            float -> [None]            dirección   4000
    """

    def __init__(self, segmento, conteo):
        self.segmento = segmento
        self.casillas = {tipo: [None] * cuantas for tipo, cuantas in conteo.items()}

    def _ubicar(self, direccion):
        """Dirección virtual -> (arreglo del tipo, desplazamiento)."""
        segmento, tipo = segmento_y_tipo(direccion)
        desplazamiento = direccion - BASES[(segmento, tipo)]
        arreglo = self.casillas.get(tipo, [])
        if segmento != self.segmento or desplazamiento >= len(arreglo):
            raise ErrorEjecucion(f"la dirección {direccion} no existe en la memoria {self.segmento}")
        return arreglo, desplazamiento

    def leer(self, direccion):
        arreglo, i = self._ubicar(direccion)
        if arreglo[i] is None:
            raise ErrorEjecucion(f"la dirección {direccion} se usó sin tener valor")
        return arreglo[i]

    def escribir(self, direccion, valor):
        arreglo, i = self._ubicar(direccion)
        arreglo[i] = valor

    def ocupadas(self):
        """{dirección: valor} de las casillas con valor (para mostrarlas)."""
        resultado = {}
        for tipo, arreglo in self.casillas.items():
            base = BASES[(self.segmento, tipo)]
            for i, valor in enumerate(arreglo):
                if valor is not None:
                    resultado[base + i] = valor
        return resultado


class RegistroActivacion:
    """La memoria de UNA llamada a función: sus locales, sus temporales y a dónde regresar."""

    def __init__(self, funcion, nombre=None):
        self.nombre = nombre or funcion.nombre
        self.local = MemoriaEjecucion(LOCAL, funcion.recursos.get(LOCAL, {}))
        self.temporal = MemoriaEjecucion(TEMPORAL, funcion.recursos.get(TEMPORAL, {}))
        self.regreso = None   # lo apunta GOSUB

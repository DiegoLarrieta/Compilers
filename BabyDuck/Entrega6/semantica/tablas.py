"""
tablas.py - Tabla de variables y tabla de constantes.

    TablaVariables    nombre -> Variable(nombre, tipo, es_parametro, direccion)
                      Hay una por alcance: la global y una por función.
                      (Viven dentro del directorio de funciones.)

    TablaConstantes   (tipo, valor) -> dirección
                      Hay una para todo el programa. Cada valor distinto
                      tiene UNA dirección y se reutiliza.

Las dos son `dict`: lo que más se hace es BUSCAR, y en un dict eso es O(1).
"""


class Variable:

    def __init__(self, nombre, tipo, es_parametro=False, direccion=None):
        self.nombre = nombre
        self.tipo = tipo
        self.es_parametro = es_parametro
        self.direccion = direccion

    def __repr__(self):
        return f"Variable({self.nombre!r}, {self.tipo!r}, {self.direccion})"


class TablaVariables:
    """Las variables de UN alcance (el global o el de una función)."""

    def __init__(self):
        self.variables = {}

    def existe(self, nombre):
        return nombre in self.variables

    def agregar(self, nombre, tipo, es_parametro=False, direccion=None):
        variable = Variable(nombre, tipo, es_parametro, direccion)
        self.variables[nombre] = variable
        return variable

    def buscar(self, nombre):
        """La Variable, o None si no está."""
        return self.variables.get(nombre)

    def __len__(self):
        return len(self.variables)

    def __iter__(self):
        return iter(self.variables.values())


class TablaConstantes:
    """
    Ejemplo: en `x = 2 + 2.0 * 2;` el 2 entero sale una vez (8000) y el
    2.0 es otra constante (9000). La llave lleva el tipo porque en Python 2 == 2.0.
    """

    def __init__(self):
        self.constantes = {}

    def buscar(self, valor, tipo):
        """La dirección de la constante, o None si todavía no está."""
        return self.constantes.get((tipo, valor))

    def agregar(self, valor, tipo, direccion):
        self.constantes[(tipo, valor)] = direccion

    def valor_de(self, direccion):
        """Al revés: qué valor tiene la constante de esa dirección."""
        for (_, valor), dir_constante in self.constantes.items():
            if dir_constante == direccion:
                return valor
        return None

    def valores(self):
        """(dirección, valor) de cada constante. La máquina virtual las carga con esto."""
        return [(direccion, valor) for (_, valor), direccion in self.constantes.items()]

    def como_texto(self):
        lineas = []
        for (tipo, valor), direccion in sorted(self.constantes.items(), key=lambda x: x[1]):
            mostrado = f'"{valor}"' if tipo == "letrero" else valor
            lineas.append(f"  {direccion:>6}  {tipo:<8} {mostrado}")
        return "\n".join(lineas)

    def __len__(self):
        return len(self.constantes)

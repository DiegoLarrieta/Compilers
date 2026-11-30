"""
direcciones.py - Direcciones virtuales: el número dice el segmento y el tipo.

    Segmento      int           float         bool          letrero
    -----------   -----------   -----------   -----------   -------------
    Global        1000 - 1999   2000 - 2999
    Local         3000 - 3999   4000 - 4999
    Temporal      5000 - 5999   6000 - 6999   7000 - 7999
    Constante     8000 - 8999   9000 - 9999                 10000 - 10999

  * Global: el `var` del programa.
  * Local: parámetros y variables de una función. Empiezan de cero en cada función.
  * Temporal: resultados intermedios (t1, t2...). También empiezan de cero en
    cada función y en main.
  * Constante: cada valor distinto tiene UNA dirección, y se reutiliza.

Así la máquina virtual sabe dónde está un valor con solo ver su dirección.
"""

from semantica.cubo_semantico import BOOL, FLOAT, INT
from semantica.errores import ErrorSemantico
from semantica.tablas import TablaConstantes

LETRERO = "letrero"
TAMANO = 1000

GLOBAL = "global"
LOCAL = "local"
TEMPORAL = "temporal"
CONSTANTE = "constante"

# (segmento, tipo) -> dirección base
BASES = {
    (GLOBAL, INT): 1000, (GLOBAL, FLOAT): 2000,
    (LOCAL, INT): 3000, (LOCAL, FLOAT): 4000,
    (TEMPORAL, INT): 5000, (TEMPORAL, FLOAT): 6000, (TEMPORAL, BOOL): 7000,
    (CONSTANTE, INT): 8000, (CONSTANTE, FLOAT): 9000, (CONSTANTE, LETRERO): 10000,
}


def segmento_y_tipo(direccion):
    """Inverso de BASES: dada una dirección, ¿de qué segmento y tipo es?"""
    for (segmento, tipo), base in BASES.items():
        if base <= direccion < base + TAMANO:
            return segmento, tipo
    raise ValueError(f"la dirección {direccion} no pertenece a ningún segmento")


class Segmento:
    """Contadores de UN segmento (uno por tipo). Reparte direcciones en orden."""

    def __init__(self, nombre):
        self.nombre = nombre
        self.tipos = [tipo for (segmento, tipo) in BASES if segmento == nombre]
        self.reiniciar()

    def reiniciar(self):
        self.usadas = {tipo: 0 for tipo in self.tipos}

    def asignar(self, tipo):
        """Regresa la siguiente dirección libre de ese tipo."""
        if self.usadas[tipo] >= TAMANO:
            raise ErrorSemantico(f"se acabó la memoria {self.nombre} para datos {tipo} "
                                 f"(máximo {TAMANO})")
        direccion = BASES[(self.nombre, tipo)] + self.usadas[tipo]
        self.usadas[tipo] += 1
        return direccion

    def conteo(self):
        """Cuántas direcciones de cada tipo se han usado (para ERA)."""
        return dict(self.usadas)


class Direcciones:
    """Reparte las direcciones de un programa: cuatro segmentos y la tabla de constantes."""

    def __init__(self):
        self.globales = Segmento(GLOBAL)
        self.locales = Segmento(LOCAL)
        self.temporales = Segmento(TEMPORAL)
        self.constantes = Segmento(CONSTANTE)
        self.tabla_constantes = TablaConstantes()

    def variable(self, tipo, es_global):
        """Dirección para una variable o parámetro recién declarado."""
        return (self.globales if es_global else self.locales).asignar(tipo)

    def temporal(self, tipo):
        return self.temporales.asignar(tipo)

    def constante(self, valor, tipo):
        """Dirección de una constante. Si el valor ya existía, se reutiliza."""
        direccion = self.tabla_constantes.buscar(valor, tipo)
        if direccion is None:
            direccion = self.constantes.asignar(tipo)
            self.tabla_constantes.agregar(valor, tipo, direccion)
        return direccion

    def nuevo_alcance(self):
        """Empieza una función (o main): locales y temporales vuelven a cero."""
        self.locales.reiniciar()
        self.temporales.reiniciar()

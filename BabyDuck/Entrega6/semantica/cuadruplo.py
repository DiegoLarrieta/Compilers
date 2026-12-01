"""
cuadruplo.py - Un cuádruplo: (operador, izquierdo, derecho, resultado).

Los campos son DIRECCIONES VIRTUALES (ver direcciones.py). Junto a cada
cuádruplo se guarda una versión con nombres, solo para leerlo:

    (+, 1001, 5000, 5001)    ->    (+, b, t1, t2)

Operadores:

    + - * / > < != = neg       aritméticos, relacionales, asignación, menos unario
    (print,   _,         _, valor)       agrega un valor al renglón
    (PRINTLN, _,         _, _)           imprime el renglón
    (READ,    _,         _, variable)    lee un valor del usuario y lo guarda
    (GOTO,    _,         _, destino)     salto
    (GOTOF,   condición, _, destino)     salto si la condición es falsa
    (ERA,     _,         _, función)     reserva la memoria de la función
    (PARAM,   argumento, _, parámetro)   copia el argumento al parámetro
    (GOSUB,   función,   _, inicio)      entra a la función
    (RETURN,  valor,     _, buzón)       deja el valor en el buzón global y sale
    (ENDFUNC, _,         _, _)           sale de la función
    (END,     _,         _, _)           fin del programa
"""


class Cuadruplo:
    """Una instrucción: con direcciones (lo que se ejecuta) y con nombres (para leerla)."""

    def __init__(self, operador, izquierdo, derecho, resultado, legible):
        self.operador = operador
        self.izquierdo = izquierdo
        self.derecho = derecho
        self.resultado = resultado
        self.legible = list(legible)

    def como_tupla(self):
        return (self.operador, self.izquierdo, self.derecho, self.resultado)

    def como_tupla_legible(self):
        return tuple(self.legible)

    def rellenar(self, destino):
        """Pone el destino de un salto que se generó pendiente."""
        self.resultado = destino
        self.legible[3] = destino

    @staticmethod
    def _texto(campos):
        return "(" + ", ".join("_" if campo is None else str(campo) for campo in campos) + ")"

    def __str__(self):
        return self._texto(self.como_tupla())

    def texto_legible(self):
        return self._texto(self.legible)

    __repr__ = __str__

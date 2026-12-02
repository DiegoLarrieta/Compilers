"""
cuadruplo.py - Un cuádruplo: (operador, izquierdo, derecho, resultado).

"""

VACIO = None   # para los espacios del cuádruplo que no se usan


class Cuadruplo:
    """
    operador:  la operación ('+', '=', 'GOTOF', 'PARAM', ...)
    izquierdo: dirección del operando izquierdo
    derecho:   dirección del operando derecho
    resultado: dirección donde se guarda el resultado (o el destino de un salto)
    """

    def __init__(self, operador, izquierdo=VACIO, derecho=VACIO, resultado=VACIO):
        self.operador = operador
        self.izquierdo = izquierdo
        self.derecho = derecho
        self.resultado = resultado

    def __str__(self):
        # (+, 1000, 1001, 5000)
        campos = (self.operador, self.izquierdo, self.derecho, self.resultado)
        return "(" + ", ".join("_" if campo is VACIO else str(campo) for campo in campos) + ")"

    __repr__ = __str__

"""
cuadruplo.py - Un cuádruplo: (operador, izquierdo, derecho, resultado).

Los campos son DIRECCIONES VIRTUALES (ver direcciones.py). Un campo que no se
usa vale VACIO (None) y se imprime como _.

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

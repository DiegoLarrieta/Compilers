# Operador | izquierdo | derecho | resultado = dirrecion donde se guarda el resultado


class Cuadruplo : 
    def __init__(self, operador, izquierdo, derecho , resultado, legible):
        self.operador = operador
        self.izquierdo = izquierdo
        self.derecho = derecho
        self.resultado = resultado 
        self.legible = list(legible)

    def como_tupla(self):
        return (self.operador, self.izquierdo, self.derecho, self.resultado)

    def como_tupla_legible(self):
        return tuple(self,self.legible)

    def rellenar(self, destino):
        'Pone el destino de un salto que se genero pendiente'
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
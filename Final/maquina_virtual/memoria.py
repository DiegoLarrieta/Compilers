from semantica.direcciones import BASES, LOCAL, TEMPORAL, segmento_y_tipo
from semantica.errores import ErrorEjecucion

class MemoriaEjecucion:
    '''
    Una memoria de ejecucion, la global , la de constantes , pila de ejecuccion 

    Llave : direecion virtual
    Valor : el valor que esta guardando en esa direccion 

    '''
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

    # Cuando se lee una casilla que nunca se escribio da error 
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

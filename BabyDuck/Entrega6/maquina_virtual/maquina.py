"""
maquina.py - Máquina virtual de BabyDuck.

Recibe lo que dejó el compilador (cuádruplos, tabla de constantes y
directorio de funciones) y EJECUTA los cuádruplos uno por uno, desde el 1:

    1. lee el cuádruplo número IP
    2. según su operador, hace una cosa
    3. si no fue un salto, IP = IP + 1
    ... hasta llegar a END.

La memoria donde guarda los valores está en memoria.py.
"""

from maquina_virtual.memoria import MemoriaEjecucion, RegistroActivacion
from semantica.cubo_semantico import BOOL, FLOAT, INT
from semantica.direcciones import CONSTANTE, GLOBAL, LETRERO, LOCAL, segmento_y_tipo
from semantica.errores import ErrorEjecucion

# Si la pila crece más que esto, casi seguro es una recursión que no termina.
LIMITE_LLAMADAS = 1000


class MaquinaVirtual:
    """Ejecuta los cuádruplos de un programa ya compilado."""

    def __init__(self, compilacion, imprimir=print, limite_pasos=None, leer_entrada=input):
        self.cuadruplos = compilacion.cuadruplos
        self.directorio = compilacion.directorio
        self.imprimir = imprimir            # a dónde va cada renglón de salida
        self.leer_entrada = leer_entrada    # de dónde sale lo que pide el read
        self.limite_pasos = limite_pasos    # para pruebas: corta un ciclo infinito

        programa = self.directorio.funciones[self.directorio.nombre_programa]
        self.memoria_global = MemoriaEjecucion(GLOBAL, programa.recursos.get(GLOBAL, {}))
        self.memoria_constante = MemoriaEjecucion(CONSTANTE, programa.recursos.get(CONSTANTE, {}))
        for direccion, valor in compilacion.direcciones.tabla_constantes.valores():
            self.memoria_constante.escribir(direccion, valor)

        # main no tiene locales, pero sí temporales: es el registro del fondo.
        self.pila = [RegistroActivacion(programa, "main")]
        self.pendientes = []    # registros creados por ERA que aún no entran
        self.renglon = []       # lo que lleva el print actual
        self.ip = 1             # los cuádruplos se numeran desde 1
        self.pasos = 0

    # ------------------------------------------------------------------
    # Acceso a memoria
    # ------------------------------------------------------------------
    def memoria_de(self, direccion, registro=None):
        """¿En qué memoria vive esta dirección? Lo dice su rango."""
        segmento, _ = segmento_y_tipo(direccion)
        if segmento == GLOBAL:
            return self.memoria_global
        if segmento == CONSTANTE:
            return self.memoria_constante
        registro = registro or self.pila[-1]
        return registro.local if segmento == LOCAL else registro.temporal

    def leer(self, direccion):
        return self.memoria_de(direccion).leer(direccion)

    def escribir(self, direccion, valor, registro=None):
        """Guarda el valor convertido al tipo de la dirección (un int en un float -> 3.0)."""
        segmento, tipo = segmento_y_tipo(direccion)
        if segmento == CONSTANTE:
            raise ErrorEjecucion(f"no se puede cambiar la constante {direccion}")
        if tipo == FLOAT:
            valor = float(valor)
        elif tipo == INT:
            valor = int(valor)
        self.memoria_de(direccion, registro).escribir(direccion, valor)

    # ------------------------------------------------------------------
    # Ejecución
    # ------------------------------------------------------------------
    def ejecutar(self):
        """Ciclo principal: toma el cuádruplo del IP, lo ejecuta y sigue, hasta END."""
        while True:
            cuadruplo = self.cuadruplos[self.ip - 1]
            self.pasos += 1
            if self.limite_pasos is not None and self.pasos > self.limite_pasos:
                raise ErrorEjecucion(f"se pasaron los {self.limite_pasos} pasos (¿ciclo infinito?)")
            try:
                if not self.ejecutar_cuadruplo(cuadruplo):
                    return
            except ErrorEjecucion as error:
                raise ErrorEjecucion(f"{error.mensaje}, en el cuádruplo {self.ip} "
                                     f"{cuadruplo}") from None

    def ejecutar_cuadruplo(self, cuadruplo):
        """Ejecuta UN cuádruplo y mueve el IP. Regresa False cuando llega a END."""
        op, izq, der, res = (cuadruplo.operador, cuadruplo.izquierdo,
                             cuadruplo.derecho, cuadruplo.resultado)

        if op in OPERACIONES:
            a, b = self.leer(izq), self.leer(der)
            if op == "/" and b == 0:
                raise ErrorEjecucion("división entre cero")
            valor = OPERACIONES[op](a, b)
            if op == "/" and segmento_y_tipo(res)[1] == INT:
                valor = division_entera(a, b)
            self.escribir(res, valor)
        elif op == "neg":
            self.escribir(res, -self.leer(izq))
        elif op == "=":
            self.escribir(res, self.leer(izq))
        elif op == "print":
            self.renglon.append(como_texto(self.leer(res), segmento_y_tipo(res)[1]))
        elif op == "PRINTLN":
            self.imprimir(" ".join(self.renglon))
            self.renglon = []
        elif op == "READ":
            # El usuario escribe un texto; se convierte al tipo de la variable.
            try:
                texto = self.leer_entrada().strip()
            except EOFError:
                raise ErrorEjecucion("read no tiene más datos que leer") from None
            tipo = segmento_y_tipo(res)[1]
            try:
                if tipo == INT:
                    valor = int(texto)
                else:
                    valor = float(texto)
            except ValueError:
                raise ErrorEjecucion(f"se esperaba un valor {tipo} y se leyó '{texto}'") from None
            self.escribir(res, valor)
        elif op == "GOTO":
            self.ip = res
            return True
        elif op == "GOTOF":
            if not self.leer(izq):
                self.ip = res
                return True
        elif op == "ERA":
            self.pendientes.append(RegistroActivacion(self.directorio.funciones[res]))
        elif op == "PARAM":
            # se LEE en la memoria actual y se ESCRIBE en la que se está preparando
            self.escribir(res, self.leer(izq), self.pendientes[-1])
        elif op == "GOSUB":
            if len(self.pila) >= LIMITE_LLAMADAS:
                raise ErrorEjecucion(f"más de {LIMITE_LLAMADAS} llamadas abiertas "
                                     f"(¿recursión que no termina?)")
            registro = self.pendientes.pop()
            registro.regreso = self.ip + 1
            self.pila.append(registro)
            self.ip = res
            return True
        elif op == "RETURN":
            # copia el valor al buzón global y sale de la función, como ENDFUNC
            self.escribir(res, self.leer(izq))
            self.ip = self.pila.pop().regreso
            return True
        elif op == "ENDFUNC":
            # llegar aquí en una función int/float = ningún return se ejecutó
            funcion = self.directorio.funciones[self.pila[-1].nombre]
            if funcion.tipo in (INT, FLOAT):
                raise ErrorEjecucion(f"la función '{funcion.nombre}' terminó sin ejecutar un return")
            self.ip = self.pila.pop().regreso
            return True
        elif op == "END":
            return False
        else:
            raise ErrorEjecucion(f"operador desconocido {op}")
        self.ip += 1
        return True

    # ------------------------------------------------------------------
    # Despliegue
    # ------------------------------------------------------------------
    def memoria_como_texto(self):
        """El mapa de memoria con lo que tiene en este momento."""
        def bloque(titulo, memoria):
            casillas = memoria.ocupadas()
            lineas = [f"  {titulo}"]
            lineas += [f"      {d:>6}  {como_texto(v, segmento_y_tipo(d)[1])}"
                       for d, v in sorted(casillas.items())] or ["      (vacía)"]
            return lineas

        lineas = bloque("GLOBAL", self.memoria_global) + bloque("CONSTANTE", self.memoria_constante)
        lineas.append(f"  PILA DE EJECUCIÓN ({len(self.pila)} registro{'s' if len(self.pila) != 1 else ''}, el tope arriba)")
        for registro in reversed(self.pila):
            regreso = f", regresa al {registro.regreso}" if registro.regreso else ""
            if registro is not self.pila[0]:       # main no tiene locales
                lineas += ["    " + x for x in bloque(f"{registro.nombre}{regreso} - local", registro.local)]
            lineas += ["    " + x for x in bloque(f"{registro.nombre} - temporal", registro.temporal)]
        return "\n".join(lineas)


OPERACIONES = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "/": lambda a, b: a / b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    "!=": lambda a, b: a != b,
}


def division_entera(a, b):
    """int / int trunca hacia el cero, como en C: 7 / 2 = 3 y -7 / 2 = -3."""
    cociente = abs(a) // abs(b)
    return cociente if (a < 0) == (b < 0) else -cociente


def como_texto(valor, tipo):
    """Cómo se ve un valor en la salida del print."""
    if tipo == BOOL:
        return "true" if valor else "false"
    if tipo == LETRERO:
        return valor
    return str(valor)


def ejecutar(compilacion, imprimir=print, limite_pasos=None, leer_entrada=input):
    """Atajo: crea la máquina, la corre y la regresa (para revisar su memoria)."""
    maquina = MaquinaVirtual(compilacion, imprimir, limite_pasos, leer_entrada)
    maquina.ejecutar()
    return maquina

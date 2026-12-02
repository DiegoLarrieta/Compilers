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

import sys

from maquina_virtual.memoria import MemoriaEjecucion, RegistroActivacion
from semantica.cubo_semantico import BOOL, FLOAT, INT
from semantica.direcciones import CONSTANTE, GLOBAL, LETRERO, LOCAL, segmento_y_tipo
from semantica.errores import ErrorEjecucion

# Si la pila crece más que esto, casi seguro es una recursión que no termina.
LIMITE_LLAMADAS = 100000

# Python no deja imprimir enteros de más de 4300 dígitos (fact(5000) tiene 16326).
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)


class MaquinaVirtual:
    """
    Mapa de memoria de ejecución:
    memoria_global:    variables globales y buzones de las funciones
    memoria_constante: las constantes del programa (solo se leen)
    pila:              un registro por cada llamada activa (locales y temporales);
                       el de hasta arriba es la memoria actual, main está al fondo
    pendientes:        los registros que crea ERA, "dormidos" hasta el GOSUB
    ip:                instruction pointer, el número del cuádruplo que toca
    """

    def __init__(self, compilacion, imprimir=print, limite_pasos=None, leer_entrada=input):
        self.cuadruplos = compilacion.cuadruplos
        self.directorio = compilacion.directorio
        self.imprimir = imprimir            # a dónde va cada renglón de salida
        self.leer_entrada = leer_entrada    # de dónde sale lo que pide el read
        self.limite_pasos = limite_pasos    # para pruebas: corta un ciclo infinito

        programa = self.directorio.funciones[self.directorio.nombre_programa]
        self.memoria_global = MemoriaEjecucion(GLOBAL, programa.recursos.get(GLOBAL, {}))
        self.memoria_constante = MemoriaEjecucion(CONSTANTE, programa.recursos.get(CONSTANTE, {}))
        # se pasa cada constante de la tabla de constantes a su memoria
        for direccion, valor in compilacion.direcciones.tabla_constantes.valores():
            self.memoria_constante.escribir(direccion, valor)

        self.pila = [RegistroActivacion(programa, "main")]   # main: sus temporales
        self.pendientes = []
        self.renglon = []       # lo que lleva el print actual
        self.ip = 1             # los cuádruplos se numeran desde 1

    # ----- Memoria -----

    def memoria_de(self, direccion, registro=None):
        # según el rango de la dirección se decide en qué memoria está
        segmento, _ = segmento_y_tipo(direccion)
        if segmento == GLOBAL:
            return self.memoria_global
        if segmento == CONSTANTE:
            return self.memoria_constante
        registro = registro or self.pila[-1]      # local o temporal: la llamada actual
        return registro.local if segmento == LOCAL else registro.temporal

    def leer(self, direccion):
        return self.memoria_de(direccion).leer(direccion)

    def escribir(self, direccion, valor, registro=None):
        # el valor se convierte al tipo de la dirección (3 en un float -> 3.0)
        segmento, tipo = segmento_y_tipo(direccion)
        if segmento == CONSTANTE:
            raise ErrorEjecucion(f"no se puede cambiar la constante {direccion}")
        if tipo == FLOAT:
            valor = float(valor)
        elif tipo == INT:
            valor = int(valor)
        self.memoria_de(direccion, registro).escribir(direccion, valor)

    # ----- Ejecución -----

    def ejecutar(self):
        # procesador: lee el cuádruplo del IP y hace lo que dice su operador, hasta END
        pasos = 0
        while True:
            cuadruplo = self.cuadruplos[self.ip - 1]
            pasos += 1
            if self.limite_pasos is not None and pasos > self.limite_pasos:
                raise ErrorEjecucion(f"se pasaron los {self.limite_pasos} pasos (¿ciclo infinito?)")
            if cuadruplo.operador == "END":
                return
            try:
                self.ejecutar_cuadruplo(cuadruplo)
            except ErrorEjecucion as error:
                # se agrega en qué cuádruplo falló
                raise ErrorEjecucion(f"{error.mensaje}, en el cuádruplo {self.ip} {cuadruplo}") from None

    def ejecutar_cuadruplo(self, cuadruplo):
        op = cuadruplo.operador
        izq = cuadruplo.izquierdo
        der = cuadruplo.derecho
        res = cuadruplo.resultado

        if op == "+":
            self.escribir(res, self.leer(izq) + self.leer(der))
            self.ip += 1

        elif op == "-":
            self.escribir(res, self.leer(izq) - self.leer(der))
            self.ip += 1

        elif op == "*":
            self.escribir(res, self.leer(izq) * self.leer(der))
            self.ip += 1

        elif op == "/":
            a = self.leer(izq)
            b = self.leer(der)
            if b == 0:
                raise ErrorEjecucion("división entre cero")
            if segmento_y_tipo(res)[1] == INT:
                self.escribir(res, division_entera(a, b))    # int / int: 7 / 2 = 3
            else:
                self.escribir(res, a / b)
            self.ip += 1

        elif op == ">":
            self.escribir(res, self.leer(izq) > self.leer(der))
            self.ip += 1

        elif op == "<":
            self.escribir(res, self.leer(izq) < self.leer(der))
            self.ip += 1

        elif op == "!=":
            self.escribir(res, self.leer(izq) != self.leer(der))
            self.ip += 1

        elif op == "neg":
            # (neg, a, _, t1): menos unario
            self.escribir(res, -self.leer(izq))
            self.ip += 1

        elif op == "=":
            self.escribir(res, self.leer(izq))
            self.ip += 1

        elif op == "print":
            # agrega el valor al renglón; se imprime todo junto en PRINTLN
            self.renglon.append(como_texto(self.leer(res), segmento_y_tipo(res)[1]))
            self.ip += 1

        elif op == "PRINTLN":
            self.imprimir(" ".join(self.renglon))
            self.renglon = []
            self.ip += 1

        elif op == "READ":
            # el usuario escribe un texto y se convierte al tipo de la variable
            try:
                texto = self.leer_entrada().strip()
            except EOFError:
                raise ErrorEjecucion("read no tiene más datos que leer") from None
            tipo = segmento_y_tipo(res)[1]
            try:
                valor = int(texto) if tipo == INT else float(texto)
            except ValueError:
                raise ErrorEjecucion(f"se esperaba un valor {tipo} y se leyó '{texto}'") from None
            self.escribir(res, valor)
            self.ip += 1

        elif op == "GOTO":
            self.ip = res

        elif op == "GOTOF":
            # si la condición es falsa se salta; si no, sigue
            if not self.leer(izq):
                self.ip = res
            else:
                self.ip += 1

        elif op == "ERA":
            # se crea la memoria nueva de la función, todavía "dormida"
            self.pendientes.append(RegistroActivacion(self.directorio.funciones[res]))
            self.ip += 1

        elif op == "PARAM":
            # el argumento se lee en la memoria actual y se escribe en la memoria nueva
            self.escribir(res, self.leer(izq), self.pendientes[-1])
            self.ip += 1

        elif op == "GOSUB":
            # la memoria nueva entra a la pila, se anota a dónde regresar y se salta
            if len(self.pila) >= LIMITE_LLAMADAS:
                raise ErrorEjecucion(f"más de {LIMITE_LLAMADAS} llamadas abiertas "
                                     f"(¿recursión que no termina?)")
            registro = self.pendientes.pop()
            registro.regreso = self.ip + 1
            self.pila.append(registro)
            self.ip = res

        elif op == "RETURN":
            # el valor va al buzón global, se saca la memoria de la función y se regresa
            self.escribir(res, self.leer(izq))
            self.ip = self.pila.pop().regreso

        elif op == "ENDFUNC":
            # si la función es int/float y llegó aquí, no pasó por ningún return
            funcion = self.directorio.funciones[self.pila[-1].nombre]
            if funcion.tipo in (INT, FLOAT):
                raise ErrorEjecucion(f"la función '{funcion.nombre}' terminó sin ejecutar un return")
            self.ip = self.pila.pop().regreso

        else:
            raise ErrorEjecucion(f"operador desconocido {op}")

    # ----- Para mostrar (opción --memoria) -----

    def memoria_como_texto(self):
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


def division_entera(a, b):
    # int / int trunca hacia el cero, como en C: 7 / 2 = 3 y -7 / 2 = -3
    cociente = abs(a) // abs(b)
    return cociente if (a < 0) == (b < 0) else -cociente


def como_texto(valor, tipo):
    # cómo se ve un valor en la salida del print
    if tipo == BOOL:
        return "true" if valor else "false"
    if tipo == LETRERO:
        return valor
    return str(valor)


def ejecutar(compilacion, imprimir=print, limite_pasos=None, leer_entrada=input):
    # atajo: crea la máquina, la corre y la regresa (para revisar su memoria)
    maquina = MaquinaVirtual(compilacion, imprimir, limite_pasos, leer_entrada)
    maquina.ejecutar()
    return maquina

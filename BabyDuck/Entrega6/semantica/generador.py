"""
generador.py - Generador de cuádruplos.

El parser llama a estos métodos desde sus puntos neurálgicos. El generador
acomoda las piezas en las pilas, revisa los tipos con el cubo y, cuando una
operación está completa, arma el cuádruplo y lo mete a la fila.

Ejemplo:  a = b + c * 2;   ->   (*, c, 2, t1)   (+, b, t1, t2)   (=, t2, _, a)
"""

from semantica.cuadruplo import Cuadruplo
from semantica.cubo_semantico import BOOL, ERROR, FLOAT, INT, tipo_resultante
from semantica.direcciones import CONSTANTE, LETRERO, Direcciones, segmento_y_tipo
from semantica.directorio import TIPO_PROGRAMA, TIPO_VOID
from semantica.errores import ErrorSemantico
from semantica.estructuras import Fila, Pila

FONDO_FALSO = "("

OPERADORES_MULTIPLICACION = ("*", "/")
OPERADORES_SUMA = ("+", "-")
OPERADORES_RELACIONALES = (">", "<", "!=")


class GeneradorCuadruplos:
    """
    POper:    operadores pendientes y fondos falsos "("
    PilaO:    operandos pendientes (sus direcciones)
    PTipos:   el tipo de cada operando de PilaO
    PSaltos:  cuádruplos con un destino pendiente de rellenar
    PLlamadas: la función que se está llamando y cuántos argumentos lleva
    fila:     los cuádruplos generados, en orden (se cuentan desde 1)
    """

    def __init__(self, direcciones=None):
        self.POper = Pila()
        self.PilaO = Pila()
        self.PTipos = Pila()
        self.PSaltos = Pila()
        self.PLlamadas = Pila()
        self.fila = Fila()
        self.direcciones = direcciones or Direcciones()

    @property
    def cuadruplos(self):
        return self.fila.como_lista()

    def cont(self):
        # número que tendrá el siguiente cuádruplo
        return len(self.fila) + 1

    def rellenar(self, numero, destino):
        # el salto pendiente del cuádruplo `numero` ahora va a `destino`
        self.fila[numero - 1].resultado = destino

    # ----- Expresiones -----

    def meter_operando(self, direccion, tipo):
        self.PilaO.meter(direccion)
        self.PTipos.meter(tipo)

    def meter_constante(self, valor, tipo):
        # una constante es un operando con su dirección de la tabla de constantes
        self.meter_operando(self.direcciones.constante(valor, tipo), tipo)

    def meter_operador(self, operador):
        self.POper.meter(operador)

    def abrir_parentesis(self):
        self.POper.meter(FONDO_FALSO)

    def cerrar_parentesis(self):
        self.POper.sacar()

    def resolver(self, operadores, linea=None):
        # a + b  ->  (+, a, b, t1)   y t1 entra a PilaO
        if self.POper.tope() not in operadores:
            return
        operador = self.POper.sacar()
        der = self.PilaO.sacar()
        tipo_der = self.PTipos.sacar()
        izq = self.PilaO.sacar()
        tipo_izq = self.PTipos.sacar()

        tipo = tipo_resultante(operador, tipo_izq, tipo_der)
        if tipo == ERROR:
            raise ErrorSemantico(f"tipos incompatibles: {tipo_izq} {operador} {tipo_der}", linea)

        temporal = self.direcciones.temporal(tipo)
        self.fila.encolar(Cuadruplo(operador, izq, der, temporal))
        self.meter_operando(temporal, tipo)

    def negar(self):
        # -5  ->  la constante -5 (sin cuádruplo)
        # -a  ->  (neg, a, _, t1)
        operando = self.PilaO.sacar()
        tipo = self.PTipos.sacar()
        if segmento_y_tipo(operando)[0] == CONSTANTE:
            valor = self.direcciones.tabla_constantes.valor_de(operando)
            self.meter_constante(-valor, tipo)
            return
        temporal = self.direcciones.temporal(tipo)
        self.fila.encolar(Cuadruplo("neg", operando, resultado=temporal))
        self.meter_operando(temporal, tipo)

    # ----- Asignación, print y read -----

    def generar_asignacion(self, variable, linea=None):
        # x = expresión  ->  (=, resultado de la expresión, _, x)
        valor = self.PilaO.sacar()
        tipo = self.PTipos.sacar()
        if tipo_resultante("=", variable.tipo, tipo) == ERROR:
            raise ErrorSemantico(f"no se puede asignar un valor {tipo} a '{variable.nombre}', "
                                 f"que es {variable.tipo}", linea)
        self.fila.encolar(Cuadruplo("=", valor, resultado=variable.direccion))

    def generar_print(self):
        # print(expresión)  ->  (print, _, _, resultado)
        valor = self.PilaO.sacar()
        self.PTipos.sacar()
        self.fila.encolar(Cuadruplo("print", resultado=valor))

    def generar_print_letrero(self, texto):
        # print("hola")  ->  (print, _, _, dirección de la constante "hola")
        direccion = self.direcciones.constante(texto, LETRERO)
        self.fila.encolar(Cuadruplo("print", resultado=direccion))

    def generar_println(self):
        # al terminar el print  ->  (PRINTLN, _, _, _)
        self.fila.encolar(Cuadruplo("PRINTLN"))

    def generar_read(self, variable):
        # read(x)  ->  (READ, _, _, x)
        self.fila.encolar(Cuadruplo("READ", resultado=variable.direccion))

    # ----- Saltos (if / else / while) -----

    def generar_gotof(self, estatuto, linea=None):
        # la condición debe ser bool; (GOTOF, condición, _, ???) y su número va a PSaltos
        condicion = self.PilaO.sacar()
        tipo = self.PTipos.sacar()
        if tipo != BOOL:
            raise ErrorSemantico(
                f"la condición del {estatuto} debe ser una comparación (se recibió {tipo})", linea)
        self.fila.encolar(Cuadruplo("GOTOF", condicion))
        self.PSaltos.meter(self.cont() - 1)

    def generar_else(self):
        # (GOTO, _, _, ???) para saltarse el else, y el GOTOF ya puede ir al else
        self.fila.encolar(Cuadruplo("GOTO"))
        falso = self.PSaltos.sacar()
        self.PSaltos.meter(self.cont() - 1)
        self.rellenar(falso, self.cont())

    def fin_if(self):
        # el salto pendiente (GOTOF, o el GOTO del else) va a lo que sigue del if
        self.rellenar(self.PSaltos.sacar(), self.cont())

    def inicio_while(self):
        # se guarda dónde empieza la condición, para regresar ahí en cada vuelta
        self.PSaltos.meter(self.cont())

    def fin_while(self):
        # (GOTO, _, _, inicio) y el GOTOF sale a lo que sigue del while
        fin = self.PSaltos.sacar()
        regreso = self.PSaltos.sacar()
        self.fila.encolar(Cuadruplo("GOTO", resultado=regreso))
        self.rellenar(fin, self.cont())

    # ----- Programa y funciones -----

    def generar_goto_main(self):
        # el primer cuádruplo salta a main: (GOTO, _, _, ???)
        self.fila.encolar(Cuadruplo("GOTO"))
        self.PSaltos.meter(self.cont() - 1)

    def inicio_main(self):
        # se rellena el GOTO del cuádruplo 1 con el inicio de main
        self.rellenar(self.PSaltos.sacar(), self.cont())

    def fin_programa(self):
        self.fila.encolar(Cuadruplo("END"))

    def inicio_funcion(self, funcion):
        # la función empieza en el cuádruplo que sigue
        funcion.inicio = self.cont()

    def fin_funcion(self):
        self.fila.encolar(Cuadruplo("ENDFUNC"))

    def generar_return(self, funcion, linea=None):
        # return expresión  ->  (RETURN, valor, _, buzón global de la función)
        valor = self.PilaO.sacar()
        tipo = self.PTipos.sacar()
        if funcion.tipo == TIPO_PROGRAMA:
            raise ErrorSemantico("return solo se puede usar dentro de una función", linea)
        if funcion.tipo == TIPO_VOID:
            raise ErrorSemantico(
                f"la función '{funcion.nombre}' es void y no puede regresar un valor", linea)
        if tipo_resultante("=", funcion.tipo, tipo) == ERROR:
            raise ErrorSemantico(f"la función '{funcion.nombre}' es {funcion.tipo} y se quiso "
                                 f"regresar un {tipo}", linea)
        funcion.tiene_return = True
        self.fila.encolar(Cuadruplo("RETURN", valor, resultado=funcion.direccion_retorno))

    # ----- Llamadas a función -----

    def generar_era(self, funcion):
        # (ERA, _, _, función) y se empiezan a contar los argumentos (k = 0)
        self.fila.encolar(Cuadruplo("ERA", resultado=funcion.nombre))
        self.PLlamadas.meter([funcion, 0])
        self.POper.meter(FONDO_FALSO)   # los argumentos no se mezclan con la expresión de afuera

    def generar_param(self, linea=None):
        # se valida el argumento contra el parámetro k: (PARAM, argumento, _, parámetro k)
        argumento = self.PilaO.sacar()
        tipo = self.PTipos.sacar()
        llamada = self.PLlamadas.tope()
        funcion, k = llamada
        llamada[1] += 1
        if k >= len(funcion.parametros):
            return   # sobran argumentos: el error lo da generar_gosub, ya con el total
        if tipo_resultante("=", funcion.parametros[k], tipo) == ERROR:
            raise ErrorSemantico(f"el argumento {k + 1} de '{funcion.nombre}' debe ser "
                                 f"{funcion.parametros[k]} (se recibió {tipo})", linea)
        self.fila.encolar(Cuadruplo("PARAM", argumento, resultado=funcion.direcciones_parametros[k]))

    def generar_gosub(self, linea=None):
        # se valida que no falten ni sobren argumentos: (GOSUB, función, _, inicio)
        funcion, recibidos = self.PLlamadas.sacar()
        esperados = len(funcion.parametros)
        if recibidos != esperados:
            raise ErrorSemantico(f"la función '{funcion.nombre}' espera {esperados} argumento"
                                 f"{'' if esperados == 1 else 's'} y recibió {recibidos}", linea)
        self.POper.sacar()   # el fondo falso de generar_era
        self.fila.encolar(Cuadruplo("GOSUB", funcion.nombre, resultado=funcion.inicio))
        return funcion

    def recibir_valor_de_regreso(self, funcion, linea=None):
        # x = f(1) * 3;  ->  (=, buzón, _, t1) y t1 entra a PilaO.
        # Se copia de inmediato porque otra llamada (recursión) pisaría el buzón.
        if funcion.tipo == TIPO_VOID:
            raise ErrorSemantico(f"la función '{funcion.nombre}' es void: no regresa un valor "
                                 f"y no se puede usar en una expresión", linea)
        temporal = self.direcciones.temporal(funcion.tipo)
        self.fila.encolar(Cuadruplo("=", funcion.direccion_retorno, resultado=temporal))
        self.meter_operando(temporal, funcion.tipo)

    # ----- Para revisar e imprimir -----

    def pilas_vacias(self):
        # al terminar de compilar no debe quedar nada en ninguna pila
        return all(pila.esta_vacia() for pila in
                   (self.PilaO, self.PTipos, self.POper, self.PSaltos, self.PLlamadas))

    def como_texto(self):
        return "\n".join(f"{numero:>3}: {cuadruplo}"
                         for numero, cuadruplo in enumerate(self.fila, start=1))


def tipo_de_constante(valor):
    return FLOAT if isinstance(valor, float) else INT

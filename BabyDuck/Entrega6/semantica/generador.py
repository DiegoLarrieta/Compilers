"""
generador.py - Generador de cuádruplos.

El parser llama a estos métodos desde sus puntos neurálgicos. El generador
usa estas pilas:

    pila_operandos   PilaO    direcciones de variables, constantes y temporales
    pila_tipos       PTipos   el tipo de cada operando (va a la par de PilaO)
    pila_operadores  POper    operadores pendientes y fondos falsos "("
    pila_saltos      PSaltos  cuádruplos con un destino pendiente de rellenar
    pila_llamadas             la función que se está llamando y cuántos
                              argumentos lleva
    fila             Fila     los cuádruplos generados, en orden

Ejemplo:  a = b + c * 2;   ->   (*, c, 2, t1)   (+, b, t1, t2)   (=, t2, _, a)
"""

from semantica.cuadruplo import Cuadruplo
from semantica.cubo_semantico import BOOL, ERROR, FLOAT, INT, tipo_resultante
from semantica.direcciones import CONSTANTE, LETRERO, Direcciones, segmento_y_tipo
from semantica.directorio import TIPO_PROGRAMA, TIPO_VOID
from semantica.errores import ErrorSemantico
from semantica.estructuras import Fila, Pila

FONDO_FALSO = "("
PENDIENTE = None   # destino de un salto que todavía no se conoce

OPERADORES_MULTIPLICACION = ("*", "/")
OPERADORES_SUMA = ("+", "-")
OPERADORES_RELACIONALES = (">", "<", "!=")


class GeneradorCuadruplos:

    def __init__(self, direcciones=None, con_traza=False):
        self.direcciones = direcciones or Direcciones()
        self.pila_operandos = Pila()
        self.pila_tipos = Pila()
        self.pila_operadores = Pila()
        self.pila_saltos = Pila()
        self.pila_llamadas = Pila()
        self.fila = Fila()
        self.nombres = {}       # dirección -> nombre, para la versión legible
        self.temporales = 0     # para nombrar t1, t2, ...
        self.traza = [] if con_traza else None   # foto de las pilas en cada paso

    # ------------------------------------------------------------------
    # Apoyo
    # ------------------------------------------------------------------
    @property
    def cuadruplos(self):
        return self.fila.como_lista()

    @property
    def siguiente(self):
        """Número que tendrá el próximo cuádruplo (se cuentan desde 1)."""
        return len(self.fila) + 1

    def nombre(self, direccion):
        return self.nombres.get(direccion, direccion)

    def _nuevo_temporal(self, tipo):
        direccion = self.direcciones.temporal(tipo)
        self.temporales += 1
        self.nombres[direccion] = f"t{self.temporales}"
        return direccion

    def _generar(self, operador, izquierdo, derecho, resultado, legible=None):
        """Crea el cuádruplo y lo agrega al final de la fila."""
        if legible is None:
            legible = (operador,) + tuple(
                None if campo is None else self.nombre(campo)
                for campo in (izquierdo, derecho, resultado)
            )
        cuadruplo = Cuadruplo(operador, izquierdo, derecho, resultado, legible)
        self.fila.encolar(cuadruplo)
        return cuadruplo

    def _rellenar(self, numero, destino):
        """El cuádruplo `numero` era un salto pendiente: ahora apunta a `destino`."""
        self.fila[numero - 1].rellenar(destino)

    def _sacar_operando(self):
        """Saca un operando y su tipo (PilaO y PTipos van juntas)."""
        return self.pila_operandos.sacar(), self.pila_tipos.sacar()

    def _anotar(self, accion, cuadruplo=None):
        """Si se pidió la traza, guarda cómo quedaron las pilas."""
        if self.traza is not None:
            self.traza.append({
                "accion": accion,
                "operandos": [self.nombre(d) for d in self.pila_operandos.como_lista()],
                "direcciones": self.pila_operandos.como_lista(),
                "tipos": self.pila_tipos.como_lista(),
                "operadores": self.pila_operadores.como_lista(),
                "saltos": self.pila_saltos.como_lista(),
                "cuadruplo": cuadruplo.texto_legible() if cuadruplo else "",
            })

    # ------------------------------------------------------------------
    # Expresiones
    # ------------------------------------------------------------------
    def meter_operando(self, direccion, tipo, nombre):
        self.nombres[direccion] = nombre
        self.pila_operandos.meter(direccion)
        self.pila_tipos.meter(tipo)
        self._anotar(f"meter operando {nombre}")

    def meter_constante(self, valor, tipo):
        direccion = self.direcciones.constante(valor, tipo)
        self.nombres[direccion] = valor
        self.pila_operandos.meter(direccion)
        self.pila_tipos.meter(tipo)
        self._anotar(f"meter constante {valor}")

    def meter_operador(self, operador):
        self.pila_operadores.meter(operador)
        self._anotar(f"meter operador {operador}")

    def abrir_parentesis(self):
        self.pila_operadores.meter(FONDO_FALSO)
        self._anotar("meter fondo falso")

    def cerrar_parentesis(self):
        self.pila_operadores.sacar()
        self._anotar("quitar fondo falso")

    def resolver(self, operadores, linea=None):
        """
        Si el operador que espera en POper es uno de `operadores`, genera su
        cuádruplo:
          1. saca el operador y sus dos operandos (con sus tipos),
          2. el cubo semántico dice el tipo del resultado (o si es error),
          3. pide un temporal de ese tipo y genera (op, izq, der, temporal),
          4. el temporal entra a PilaO: es el operando de lo que siga.
        """
        if self.pila_operadores.tope() not in operadores:
            return
        operador = self.pila_operadores.sacar()
        derecho, tipo_derecho = self._sacar_operando()
        izquierdo, tipo_izquierdo = self._sacar_operando()

        tipo = tipo_resultante(operador, tipo_izquierdo, tipo_derecho)
        if tipo == ERROR:
            raise ErrorSemantico(
                f"tipos incompatibles: {tipo_izquierdo} {operador} {tipo_derecho}", linea
            )

        temporal = self._nuevo_temporal(tipo)
        cuadruplo = self._generar(operador, izquierdo, derecho, temporal)
        self.pila_operandos.meter(temporal)
        self.pila_tipos.meter(tipo)
        self._anotar(f"resolver {operador}", cuadruplo)

    def negar(self):
        """Menos unario: a una constante le cambia el signo; a una variable le genera neg."""
        operando, tipo = self._sacar_operando()
        if segmento_y_tipo(operando)[0] == CONSTANTE:
            valor = -self.direcciones.tabla_constantes.valor_de(operando)
            self.meter_constante(valor, tipo)
            return
        temporal = self._nuevo_temporal(tipo)
        cuadruplo = self._generar("neg", operando, None, temporal)
        self.pila_operandos.meter(temporal)
        self.pila_tipos.meter(tipo)
        self._anotar("negar", cuadruplo)


    # Asignación y print y read

    def generar_asignacion(self, linea=None):
        """(=, valor, _, destino). El cubo dice si el tipo se puede asignar."""
        self.pila_operadores.sacar()   # el "="
        valor, tipo_valor = self._sacar_operando()
        destino, tipo_destino = self._sacar_operando()
        if tipo_resultante("=", tipo_destino, tipo_valor) == ERROR:
            raise ErrorSemantico(
                f"no se puede asignar un valor {tipo_valor} a '{self.nombre(destino)}', "
                f"que es {tipo_destino}", linea,
            )
        self._anotar("generar asignación", self._generar("=", valor, None, destino))

    def generar_print(self):
        valor, _ = self._sacar_operando()
        self._anotar("generar print", self._generar("print", None, None, valor))

    def generar_print_letrero(self, texto):
        direccion = self.direcciones.constante(texto, LETRERO)
        self.nombres[direccion] = f'"{texto}"'
        self._anotar("generar print", self._generar("print", None, None, direccion))

    def generar_println(self):
        self._anotar("fin de print", self._generar("PRINTLN", None, None, None))

    def generar_read(self):
        """(READ, _, _, variable). La variable está en el tope de PilaO."""
        variable, _ = self._sacar_operando()
        self._anotar("generar read", self._generar("READ", None, None, variable))

    # ------------------------------------------------------------------
    # if y while
    # ------------------------------------------------------------------
    def generar_gotof(self, estatuto, linea=None):
        """
        Fin de la condición. Genera (GOTOF, condición, _, ???) y guarda su
        número en PSaltos: el destino se sabrá al terminar el cuerpo.
        """
        condicion, tipo = self._sacar_operando()
        if tipo != BOOL:
            raise ErrorSemantico(
                f"la condición del {estatuto} debe ser una comparación (se recibió {tipo})", linea
            )
        cuadruplo = self._generar("GOTOF", condicion, None, PENDIENTE)
        self.pila_saltos.meter(self.siguiente - 1)
        self._anotar(f"GOTOF pendiente ({estatuto})", cuadruplo)

    def generar_else(self):
        """
        Se leyó else. Genera (GOTO, _, _, ???) para que la parte verdadera se
        salte el else, y el GOTOF ya puede apuntar aquí (inicio del else).
        """
        cuadruplo = self._generar("GOTO", None, None, PENDIENTE)
        gotof = self.pila_saltos.sacar()
        self._rellenar(gotof, self.siguiente)
        self.pila_saltos.meter(self.siguiente - 1)
        self._anotar(f"GOTO pendiente; rellenar {gotof} con {self.siguiente}", cuadruplo)

    def fin_if(self):
        """El salto pendiente (GOTOF, o el GOTO del else) brinca al cuádruplo que sigue."""
        pendiente = self.pila_saltos.sacar()
        self._rellenar(pendiente, self.siguiente)
        self._anotar(f"rellenar {pendiente} con {self.siguiente}")

    def inicio_while(self):
        """Guarda dónde empieza la condición: ahí se regresa en cada vuelta."""
        self.pila_saltos.meter(self.siguiente)
        self._anotar(f"guardar regreso {self.siguiente}")

    def fin_while(self):
        """Genera (GOTO, _, _, inicio) y el GOTOF apunta a lo que sigue del while."""
        gotof = self.pila_saltos.sacar()
        inicio = self.pila_saltos.sacar()
        cuadruplo = self._generar("GOTO", None, None, inicio)
        self._rellenar(gotof, self.siguiente)
        self._anotar(f"GOTO {inicio}; rellenar {gotof} con {self.siguiente}", cuadruplo)

    # ------------------------------------------------------------------
    # Programa y funciones
    # ------------------------------------------------------------------
    def generar_goto_main(self):
        """Cuádruplo 1: brincar las funciones e ir a main (destino pendiente)."""
        cuadruplo = self._generar("GOTO", None, None, PENDIENTE, ("GOTO", None, None, None))
        self.pila_saltos.meter(self.siguiente - 1)
        self._anotar("GOTO main pendiente", cuadruplo)

    def inicio_main(self):
        """El GOTO del cuádruplo 1 ya sabe a dónde ir: aquí."""
        self._rellenar(self.pila_saltos.sacar(), self.siguiente)
        self.temporales = 0
        self._anotar(f"rellenar GOTO main con {self.siguiente}")

    def fin_programa(self):
        self._anotar("fin", self._generar("END", None, None, None))

    def inicio_funcion(self, funcion):
        funcion.inicio = self.siguiente
        self.temporales = 0

    def fin_funcion(self):
        self._anotar("fin de función", self._generar("ENDFUNC", None, None, None))

    def generar_era(self, funcion):
        """
        (ERA, _, _, función). Empieza a contar los argumentos de esta llamada.
        Mete un fondo falso: si la llamada está a media expresión (`a + f(b)`),
        los argumentos no deben tocar los operadores que esperan afuera.
        """
        self.pila_llamadas.meter([funcion, 0])
        self.pila_operadores.meter(FONDO_FALSO)
        cuadruplo = self._generar("ERA", None, None, funcion.nombre)
        self._anotar(f"ERA {funcion.nombre}", cuadruplo)

    def generar_param(self, linea=None):
        """
        El argumento está en el tope de PilaO. Su tipo debe poder asignarse al
        del parámetro que le toca. Genera (PARAM, argumento, _, parámetro).
        """
        argumento, tipo = self._sacar_operando()
        llamada = self.pila_llamadas.tope()
        funcion, k = llamada
        llamada[1] += 1
        if k >= len(funcion.parametros):
            return   # sobran argumentos: el error lo da generar_gosub, ya con el total
        tipo_parametro = funcion.parametros[k]
        if tipo_resultante("=", tipo_parametro, tipo) == ERROR:
            raise ErrorSemantico(
                f"el argumento {k + 1} de '{funcion.nombre}' debe ser {tipo_parametro} "
                f"(se recibió {tipo})", linea,
            )
        parametro = funcion.direcciones_parametros[k]
        nombre_parametro = [v.nombre for v in funcion.variables if v.es_parametro][k]
        cuadruplo = self._generar(
            "PARAM", argumento, None, parametro,
            ("PARAM", self.nombre(argumento), None, nombre_parametro),
        )
        self._anotar(f"PARAM {k + 1}", cuadruplo)

    def generar_gosub(self, linea=None):
        """Revisa que lleguen tantos argumentos como parámetros y genera GOSUB."""
        funcion, recibidos = self.pila_llamadas.sacar()
        esperados = len(funcion.parametros)
        if recibidos != esperados:
            raise ErrorSemantico(
                f"la función '{funcion.nombre}' espera {esperados} argumento"
                f"{'' if esperados == 1 else 's'} y recibió {recibidos}", linea,
            )
        self.pila_operadores.sacar()   # el fondo falso de generar_era
        cuadruplo = self._generar("GOSUB", funcion.nombre, None, funcion.inicio)
        self._anotar(f"GOSUB {funcion.nombre}", cuadruplo)
        return funcion

    def generar_return(self, funcion, linea=None):
        """
        `return expresión;`: el valor está en el tope de PilaO. Genera
        (RETURN, valor, _, buzón): copia el valor al buzón global y sale.
        """
        valor, tipo_valor = self._sacar_operando()
        if funcion.tipo == TIPO_PROGRAMA:
            raise ErrorSemantico("return solo se puede usar dentro de una función", linea)
        if funcion.tipo == TIPO_VOID:
            raise ErrorSemantico(
                f"la función '{funcion.nombre}' es void y no puede regresar un valor", linea
            )
        if tipo_resultante("=", funcion.tipo, tipo_valor) == ERROR:
            raise ErrorSemantico(
                f"la función '{funcion.nombre}' es {funcion.tipo} y se quiso regresar "
                f"un {tipo_valor}", linea,
            )
        funcion.tiene_return = True
        self.nombres[funcion.direccion_retorno] = funcion.nombre
        cuadruplo = self._generar("RETURN", valor, None, funcion.direccion_retorno)
        self._anotar("generar return", cuadruplo)

    def recibir_valor_de_regreso(self, funcion, linea=None):
        """
        Una llamada a media expresión: `x = suma(1, 2) * 3;`. Justo después del
        GOSUB copia el buzón a un temporal, (=, buzón, _, t1), y el temporal
        entra a PilaO como cualquier operando. Se copia de inmediato porque
        otra llamada a la misma función (recursión) pisaría el buzón.
        """
        if funcion.tipo == TIPO_VOID:
            raise ErrorSemantico(
                f"la función '{funcion.nombre}' es void: no regresa un valor y no "
                f"se puede usar en una expresión", linea,
            )
        self.nombres[funcion.direccion_retorno] = funcion.nombre
        temporal = self._nuevo_temporal(funcion.tipo)
        cuadruplo = self._generar("=", funcion.direccion_retorno, None, temporal)
        self.pila_operandos.meter(temporal)
        self.pila_tipos.meter(funcion.tipo)
        self._anotar(f"valor de {funcion.nombre}", cuadruplo)

    # ------------------------------------------------------------------
    # Para mostrar
    # ------------------------------------------------------------------
    def pilas_vacias(self):
        """Al terminar de compilar no debe quedar nada en ninguna pila."""
        return all(pila.esta_vacia() for pila in (
            self.pila_operandos, self.pila_tipos, self.pila_operadores,
            self.pila_saltos, self.pila_llamadas))

    def como_texto(self, legible=True):
        """La fila numerada: con direcciones y, al lado, con nombres."""
        renglones = [(numero, str(c), c.texto_legible())
                     for numero, c in enumerate(self.fila, start=1)]
        if not renglones:
            return ""
        ancho = max(len(direcciones) for _, direcciones, _ in renglones)
        return "\n".join(
            f"{numero:>3}: {direcciones:<{ancho}}    {nombres}" if legible
            else f"{numero:>3}: {direcciones}"
            for numero, direcciones, nombres in renglones
        )

    def traza_como_texto(self):
        """Tabla con las pilas después de cada paso (opción --traza)."""
        def celda(valores):
            return " ".join(str(valor) for valor in valores) or "-"

        renglones = [("ACCIÓN", "PilaO", "PTipos", "POper", "PSaltos", "CUÁDRUPLO")]
        for paso in self.traza or []:
            renglones.append((paso["accion"], celda(paso["operandos"]), celda(paso["tipos"]),
                              celda(paso["operadores"]), celda(paso["saltos"]), paso["cuadruplo"]))
        anchos = [max(len(renglon[i]) for renglon in renglones) for i in range(6)]
        return "\n".join(
            "  ".join(campo.ljust(ancho) for campo, ancho in zip(renglon, anchos)).rstrip()
            for renglon in renglones
        )


def tipo_de_constante(valor):
    return FLOAT if isinstance(valor, float) else INT

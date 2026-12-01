"""
test_read_y_return.py - Pruebas de read, de las funciones con tipo y de return.

Se corren todas desde la carpeta Entrega6 con:
    python -m unittest discover pruebas -v

o solo estas con:
    python -m unittest pruebas.test_read_y_return -v
"""

import os
import unittest

from maquina_virtual.maquina import ejecutar
from parser import compilar
from semantica.errores import ErrorEjecucion, ErrorSemantico

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "programas")


def leer(nombre):
    with open(os.path.join(CARPETA, nombre), encoding="utf-8") as archivo:
        return archivo.read()


def programa(cuerpo, funciones=""):
    """Arma un programa completo alrededor de los estatutos de main."""
    return (f"program prueba; var a, b : int; x : float; {funciones} "
            f"main {{ {cuerpo} }} end")


def correr(codigo, entradas=()):
    """
    Compila y ejecuta. `entradas` es lo que "teclearía" el usuario, en orden;
    cada read toma la siguiente. Regresa los renglones que imprimió el programa.
    """
    salida = []
    pendientes = list(entradas)

    def leer_entrada():
        if not pendientes:
            raise EOFError
        return pendientes.pop(0)

    ejecutar(compilar(codigo), salida.append, 10000, leer_entrada)
    return salida


def cuadruplos(codigo):
    """Los cuádruplos con nombres, para leerlos fácil."""
    return [cuadruplo.como_tupla_legible() for cuadruplo in compilar(codigo).cuadruplos]


# ---------------------------------------------------------------------------
# read
# ---------------------------------------------------------------------------
class PruebasRead(unittest.TestCase):

    def test_genera_el_cuadruplo_read(self):
        self.assertIn(("READ", None, None, "a"), cuadruplos(programa("read(a);")))

    def test_read_int(self):
        self.assertEqual(correr(programa("read(a); print(a);"), ["7"]), ["7"])

    def test_read_float(self):
        self.assertEqual(correr(programa("read(x); print(x);"), ["2.5"]), ["2.5"])

    def test_un_int_leido_en_un_float_se_convierte(self):
        self.assertEqual(correr(programa("read(x); print(x);"), ["3"]), ["3.0"])

    def test_varios_reads_en_orden(self):
        salida = correr(programa("read(a); read(b); print(a - b);"), ["10", "4"])
        self.assertEqual(salida, ["6"])

    def test_read_en_una_variable_local(self):
        funciones = "void pide() [ var n : int; { read(n); print(n * 2); } ];"
        self.assertEqual(correr(programa("pide();", funciones), ["21"]), ["42"])

    def test_texto_en_un_int_es_error(self):
        with self.assertRaises(ErrorEjecucion):
            correr(programa("read(a);"), ["hola"])

    def test_un_float_en_un_int_es_error(self):
        with self.assertRaises(ErrorEjecucion):
            correr(programa("read(a);"), ["2.5"])

    def test_sin_datos_es_error(self):
        with self.assertRaises(ErrorEjecucion):
            correr(programa("read(a);"), [])

    def test_variable_no_declarada(self):
        with self.assertRaises(ErrorSemantico):
            compilar(programa("read(z);"))

    def test_programa_de_ejemplo(self):
        salida = correr(leer("lectura.bd"), ["4", "6", "2.5"])
        self.assertEqual(salida, ["Escribe dos numeros enteros:", "su suma es 10",
                                  "Escribe un precio:", "el doble: 5.0"])


# ---------------------------------------------------------------------------
# Funciones con tipo y return
# ---------------------------------------------------------------------------
SUMA = "int suma(p : int, q : int) [ { return p + q; } ];"
MITAD = "float mitad(v : float) [ { return v / 2; } ];"
FACTORIAL = """int factorial(k : int) [ {
    if (k < 2) { return 1; };
    return k * factorial(k - 1);
} ];"""


class PruebasReturn(unittest.TestCase):

    def test_return_genera_su_cuadruplo(self):
        todos = cuadruplos(programa("a = suma(1, 2);", SUMA))
        self.assertIn(("RETURN", "t1", None, "suma"), todos)

    def test_el_valor_se_copia_a_un_temporal_despues_del_gosub(self):
        todos = cuadruplos(programa("a = suma(1, 2);", SUMA))
        gosub = todos.index(("GOSUB", "suma", None, 2))
        self.assertEqual(todos[gosub + 1], ("=", "suma", None, "t1"))
        self.assertEqual(todos[gosub + 2], ("=", "t1", None, "a"))

    def test_funcion_int(self):
        self.assertEqual(correr(programa("print(suma(2, 3));", SUMA)), ["5"])

    def test_funcion_float(self):
        self.assertEqual(correr(programa("print(mitad(7));", MITAD)), ["3.5"])

    def test_llamada_a_media_expresion(self):
        # El * va antes que el +, y el + de afuera no se mezcla con los argumentos.
        self.assertEqual(correr(programa("print(1 + suma(2, 3) * 2);", SUMA)), ["11"])

    def test_argumento_con_operadores_dentro_de_una_expresion(self):
        self.assertEqual(correr(programa("a = 10; print(a - suma(a - 8, 1));", SUMA)), ["7"])

    def test_llamadas_anidadas(self):
        self.assertEqual(correr(programa("print(suma(suma(1, 2), suma(3, 4)));", SUMA)), ["10"])

    def test_menos_unario_sobre_una_llamada(self):
        self.assertEqual(correr(programa("print(-suma(1, 1));", SUMA)), ["-2"])

    def test_recursion(self):
        self.assertEqual(correr(programa("print(factorial(5));", FACTORIAL)), ["120"])

    def test_llamada_como_estatuto_ignora_el_valor(self):
        self.assertEqual(correr(programa("suma(1, 2); print(\"listo\");", SUMA)), ["listo"])

    def test_float_puede_regresar_un_int(self):
        funciones = "float uno() [ { return 1; } ];"
        self.assertEqual(correr(programa("print(uno());", funciones)), ["1.0"])

    def test_el_resultado_se_usa_en_una_condicion(self):
        cuerpo = 'if (suma(2, 2) > 3) { print("si"); } else { print("no"); };'
        self.assertEqual(correr(programa(cuerpo, SUMA)), ["si"])

    def test_programa_de_ejemplo(self):
        self.assertEqual(correr(leer("funciones_con_tipo.bd")), [
            "factorial de 5 = 120",
            "en una expresion: 11",
            "anidadas: 9",
            "mitad de 7 = 3.5 y negada -3.5",
        ])


class PruebasErroresReturn(unittest.TestCase):

    def assertErrorSemantico(self, codigo, mensaje):
        with self.assertRaises(ErrorSemantico) as contexto:
            compilar(codigo)
        self.assertIn(mensaje, str(contexto.exception))

    def test_return_en_funcion_void(self):
        self.assertErrorSemantico(leer("error_return_en_void.bd"), "es void y no puede regresar")

    def test_return_en_main(self):
        self.assertErrorSemantico(programa("return 1;"), "solo se puede usar dentro de una función")

    def test_funcion_con_tipo_sin_return(self):
        self.assertErrorSemantico(leer("error_funcion_sin_return.bd"), "es int y no tiene return")

    def test_tipo_de_return_incorrecto(self):
        self.assertErrorSemantico(leer("error_tipo_return.bd"), "es int y se quiso regresar un float")

    def test_funcion_void_en_expresion(self):
        self.assertErrorSemantico(leer("error_void_en_expresion.bd"), "no se puede usar en una expresión")

    def test_asignar_el_resultado_float_a_un_int(self):
        self.assertErrorSemantico(programa("a = mitad(4);", MITAD), "no se puede asignar")

    def test_el_nombre_de_la_funcion_no_es_una_variable(self):
        self.assertErrorSemantico(programa("a = suma;", SUMA), "no ha sido declarada")

    def test_terminar_sin_ejecutar_return_es_error_de_ejecucion(self):
        with self.assertRaises(ErrorEjecucion) as contexto:
            correr(leer("ejecucion_sin_return.bd"))
        self.assertIn("terminó sin ejecutar un return", str(contexto.exception))


if __name__ == "__main__":
    unittest.main()

"""
test_maquina_virtual.py - Pruebas de la máquina virtual y de su memoria de ejecución.

Se corren todas desde la carpeta Entrega6 con:
    python -m unittest discover pruebas -v
"""

import os
import unittest

from semantica.errores import ErrorEjecucion
from maquina_virtual.maquina import LIMITE_LLAMADAS, MaquinaVirtual, division_entera, ejecutar
from maquina_virtual.memoria import MemoriaEjecucion
from semantica.direcciones import LOCAL, TEMPORAL
from parser import compilar

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "programas")


def leer(nombre):
    with open(os.path.join(CARPETA, nombre), encoding="utf-8") as archivo:
        return archivo.read()


def correr(codigo, limite_pasos=10000):
    """Compila y ejecuta; regresa los renglones que imprimió el programa."""
    salida = []
    ejecutar(compilar(codigo), salida.append, limite_pasos)
    return salida


def programa(cuerpo, variables="var a, b : int; x, y : float;", funciones=""):
    return f"program prueba;\n{variables}\n{funciones}\nmain {{\n{cuerpo}\n}}\nend\n"


class PruebasMemoriaEjecucion(unittest.TestCase):
    """La dirección virtual se convierte en (arreglo del tipo, desplazamiento)."""

    def test_la_direccion_indexa_el_arreglo(self):
        memoria = MemoriaEjecucion(LOCAL, {"int": 2, "float": 1})
        memoria.escribir(3001, 7)       # local int, desplazamiento 1
        memoria.escribir(4000, 2.5)     # local float, desplazamiento 0
        self.assertEqual(memoria.casillas["int"], [None, 7])
        self.assertEqual(memoria.casillas["float"], [2.5])
        self.assertEqual(memoria.leer(3001), 7)

    def test_el_tamano_sale_de_los_recursos(self):
        memoria = MemoriaEjecucion(TEMPORAL, {"int": 3, "float": 0, "bool": 1})
        self.assertEqual({t: len(a) for t, a in memoria.casillas.items()},
                         {"int": 3, "float": 0, "bool": 1})

    def test_leer_sin_valor_es_error(self):
        memoria = MemoriaEjecucion(LOCAL, {"int": 1})
        with self.assertRaises(ErrorEjecucion):
            memoria.leer(3000)

    def test_direccion_fuera_de_la_memoria_es_error(self):
        memoria = MemoriaEjecucion(LOCAL, {"int": 1})
        for direccion in (3001, 1000, 5000):     # más allá del tamaño, u otro segmento
            with self.subTest(direccion=direccion), self.assertRaises(ErrorEjecucion):
                memoria.escribir(direccion, 1)

    def test_dos_registros_no_se_mezclan(self):
        # Lo que hace posible la recursión: la misma dirección en dos memorias.
        llamada1, llamada2 = (MemoriaEjecucion(LOCAL, {"int": 1}) for _ in range(2))
        llamada1.escribir(3000, 2)
        llamada2.escribir(3000, 1)
        self.assertEqual((llamada1.leer(3000), llamada2.leer(3000)), (2, 1))


class PruebasOperaciones(unittest.TestCase):
    def test_aritmetica_y_precedencia(self):
        self.assertEqual(correr(programa("a = 2 + 3 * 4; print(a);")), ["14"])
        self.assertEqual(correr(programa("a = (2 + 3) * 4; print(a);")), ["20"])
        self.assertEqual(correr(programa("a = 10 - 2 - 3; print(a);")), ["5"])

    def test_division_entera_trunca(self):
        self.assertEqual(correr(programa("a = 7 / 2; b = -7 / 2; print(a, b);")), ["3 -3"])
        self.assertEqual(division_entera(-7, 2), -3)

    def test_division_con_float(self):
        self.assertEqual(correr(programa("x = 7 / 2.0; print(x);")), ["3.5"])

    def test_int_guardado_en_float(self):
        self.assertEqual(correr(programa("x = 3; print(x);")), ["3.0"])

    def test_menos_unario(self):
        self.assertEqual(correr(programa("a = 4; b = -a; print(b, -2);")), ["-4 -2"])

    def test_relacionales(self):
        self.assertEqual(correr(programa("a = 2; print(a > 1, a < 1, a != 2);")),
                         ["true false false"])


class PruebasPrint(unittest.TestCase):
    def test_un_print_es_un_renglon(self):
        self.assertEqual(correr(programa('a = 5; print("a vale", a); print("fin");')),
                         ["a vale 5", "fin"])

    def test_println_se_genera_al_final(self):
        cuadruplos = compilar(programa('print("x", 1);')).cuadruplos
        self.assertEqual([c.operador for c in cuadruplos[-4:-1]], ["print", "print", "PRINTLN"])


class PruebasControl(unittest.TestCase):
    def test_if_else(self):
        codigo = 'a = {}; if (a > 5) {{ print("grande"); }} else {{ print("chico"); }};'
        self.assertEqual(correr(programa(codigo.format(9))), ["grande"])
        self.assertEqual(correr(programa(codigo.format(1))), ["chico"])

    def test_while(self):
        self.assertEqual(correr(programa("a = 0; while (a < 3) do { print(a); a = a + 1; };")),
                         ["0", "1", "2"])

    def test_while_que_no_entra(self):
        self.assertEqual(correr(programa('a = 5; while (a < 3) do { print(a); }; print("listo");')),
                         ["listo"])


class PruebasFunciones(unittest.TestCase):
    def test_param_copia_el_argumento(self):
        funcion = "void suma(p : int, q : int) [ { a = p + q; } ];"
        self.assertEqual(correr(programa("suma(3, 4 * 2); print(a);", funciones=funcion)), ["11"])

    def test_argumento_int_a_parametro_float(self):
        funcion = "void mitad(v : float) [ { x = v / 2.0; } ];"
        self.assertEqual(correr(programa("mitad(7); print(x);", funciones=funcion)), ["3.5"])

    def test_locales_de_cada_llamada(self):
        # Cada llamada tiene su propia n (la misma dirección 3000 en registros distintos).
        funcion = "void cuenta(n : int) [ { if (n > 0) { print(n); cuenta(n - 1); print(n); }; } ];"
        self.assertEqual(correr(programa("cuenta(3);", funciones=funcion)),
                         ["3", "2", "1", "1", "2", "3"])

    def test_una_funcion_llama_a_otra(self):
        funciones = ("void doble(n : int) [ { a = n * 2; } ];"
                     "void usa(m : int) [ var k : int; { k = m + 1; doble(k); b = k; } ];")
        self.assertEqual(correr(programa("usa(4); print(a, b);", funciones=funciones)), ["10 5"])

    def test_la_pila_queda_como_empezo(self):
        maquina = ejecutar(compilar(leer("funciones.bd")), lambda renglon: None)
        self.assertEqual([r.nombre for r in maquina.pila], ["main"])
        self.assertEqual(maquina.pendientes, [])


class PruebasErrores(unittest.TestCase):
    def test_division_entre_cero(self):
        with self.assertRaises(ErrorEjecucion) as contexto:
            correr(programa("a = 0; b = 5 / a;"))
        self.assertIn("división entre cero", str(contexto.exception))

    def test_variable_sin_valor(self):
        with self.assertRaises(ErrorEjecucion) as contexto:
            correr(programa("b = a + 1;"))
        self.assertIn("sin tener valor", str(contexto.exception))
        self.assertIn("(+, 1000, 8000, 5000)", str(contexto.exception))   # a + 1 -> t1

    def test_recursion_que_no_termina(self):
        funcion = "void sin_fin(n : int) [ { sin_fin(n + 1); } ];"
        with self.assertRaises(ErrorEjecucion) as contexto:
            correr(programa("sin_fin(0);", funciones=funcion), limite_pasos=None)
        self.assertIn(str(LIMITE_LLAMADAS), str(contexto.exception))

    def test_ciclo_infinito_con_limite(self):
        with self.assertRaises(ErrorEjecucion):
            correr(programa("a = 0; while (a < 1) do { b = 1; };"), limite_pasos=500)


class PruebasProgramas(unittest.TestCase):
    """Los programas de ejemplo de la carpeta programas/, de principio a fin."""

    ESPERADO = {
        "factorial.bd": ["Factorial en BabyDuck", "grande 120", "n no es cero"],
        "ciclos.bd": ["1 es impar", "3 es impar", "5 es impar", "7 es impar", "9 es impar",
                      "muchos pares 5"],
        "funciones.bd": ["3", "2", "1", "total 11 promedio 6.0"],
        "expresiones.bd": ["d vale 5 y la suma 5", "false"],
        "aritmetica.bd": ["resultado 24 -26.25 false"],
        "alcances.bd": ["total 0 promedio 0.0"],
        "minimo.bd": [],
    }

    def test_programas(self):
        for nombre, esperado in self.ESPERADO.items():
            with self.subTest(programa=nombre):
                self.assertEqual(correr(leer(nombre)), esperado)

    def test_memoria_como_texto(self):
        maquina = MaquinaVirtual(compilar(leer("factorial.bd")), lambda renglon: None)
        maquina.ejecutar()
        texto = maquina.memoria_como_texto()
        self.assertIn("GLOBAL", texto)
        self.assertIn("1001  120", texto)    # resultado


if __name__ == "__main__":
    unittest.main()

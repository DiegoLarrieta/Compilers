"""
test_casos.py - Corre cada programa de la carpeta casos/ y revisa su salida o su error.

Se corren desde la carpeta Entrega6 con:
    python -m unittest pruebas.test_casos -v
"""

import os
import unittest

from maquina_virtual.maquina import ejecutar
from parser import compilar
from semantica.errores import ErrorLexico, ErrorSemantico, ErrorSintactico

CASOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "casos")

SALIDAS = {
    "correcto.bd": ["7"],
    "expresiones.bd": ["7", "30", "3", "5.0", "-10"],
    "precedencia.bd": ["14", "20"],
    "if_else.bd": ["mayor"],
    "ciclo.bd": ["1", "2", "3"],
    "funciones.bd": ["hola 1", "hola 2"],
    "llamadas.bd": ["9"],
    "factorial.bd": ["120"],
    "fibonacci.bd": ["55"],
}

ERRORES = {
    "error_lexico.bd": ErrorLexico,
    "error_sintactico.bd": ErrorSintactico,
    "error_variable_no_declarada.bd": ErrorSemantico,
    "error_variable_doble.bd": ErrorSemantico,
    "error_funcion_doble.bd": ErrorSemantico,
    "error_tipo_asignacion.bd": ErrorSemantico,
}


def leer(nombre):
    with open(os.path.join(CASOS, nombre), encoding="utf-8") as archivo:
        return archivo.read()


class PruebasCasos(unittest.TestCase):
    def test_programas_correctos(self):
        for nombre, esperada in SALIDAS.items():
            with self.subTest(archivo=nombre):
                salida = []
                ejecutar(compilar(leer(nombre)), imprimir=salida.append)
                self.assertEqual(salida, esperada)

    def test_programas_con_error(self):
        for nombre, error in ERRORES.items():
            with self.subTest(archivo=nombre):
                with self.assertRaises(error):
                    compilar(leer(nombre))

    def test_todos_los_casos_estan_revisados(self):
        archivos = {a for a in os.listdir(CASOS) if a.endswith(".bd")}
        self.assertEqual(archivos, set(SALIDAS) | set(ERRORES))


if __name__ == "__main__":
    unittest.main()

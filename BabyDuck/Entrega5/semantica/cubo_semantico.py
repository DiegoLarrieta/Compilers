"""
cubo_semantico.py - Cubo semántico: ¿qué tipo da OPERADOR entre tipo A y tipo B?

    CUBO[operador][tipo_izquierdo][tipo_derecho]  ->  tipo del resultado, o ERROR

Reglas de BabyDuck:
  * int (op) int -> int          (la división entre enteros trunca, como en C)
  * si hay un float en + - * /   -> float
  * > < !=                       -> bool (no hay variables bool)
  * asignación: int a float sí (3 -> 3.0); float a int NO (se perdería la parte decimal)
"""

INT = "int"
FLOAT = "float"
BOOL = "bool"
ERROR = "error"

TIPOS = (INT, FLOAT, BOOL)

OPERADORES_ARITMETICOS = ("+", "-", "*", "/")
OPERADORES_RELACIONALES = (">", "<", "!=")


def _tabla(int_int, int_float, float_int, float_float):
    """La tabla de un operador. Todo lo que tenga un bool es ERROR."""
    tabla = {izq: {der: ERROR for der in TIPOS} for izq in TIPOS}
    tabla[INT][INT] = int_int
    tabla[INT][FLOAT] = int_float
    tabla[FLOAT][INT] = float_int
    tabla[FLOAT][FLOAT] = float_float
    return tabla


CUBO = {}

for _operador in OPERADORES_ARITMETICOS:
    CUBO[_operador] = _tabla(INT, FLOAT, FLOAT, FLOAT)

for _operador in OPERADORES_RELACIONALES:
    CUBO[_operador] = _tabla(BOOL, BOOL, BOOL, BOOL)

# Asignación: izquierda = la variable destino, derecha = la expresión.
CUBO["="] = _tabla(INT, ERROR, FLOAT, FLOAT)


def tipo_resultante(operador, tipo_izq, tipo_der):
    return CUBO[operador][tipo_izq][tipo_der]


def imprimir_cubo():
    """python cubo_semantico.py muestra el cubo completo."""
    operadores = list(CUBO)
    print(f"{'izquierdo':<10}{'derecho':<10}" + "".join(f"{op:<7}" for op in operadores))
    for izq in TIPOS:
        for der in TIPOS:
            celdas = "".join(f"{CUBO[op][izq][der]:<7}" for op in operadores)
            print(f"{izq:<10}{der:<10}{celdas}")


if __name__ == "__main__":
    imprimir_cubo()

"""
parser.py - Gramática de BabyDuck y sus puntos neurálgicos.

Cada función p_... tiene una regla de la gramática en su docstring. PLY lee
esas reglas y arma el parser (LALR). La `p_` es obligatoria: así las encuentra.

PUNTO NEURÁLGICO = el momento en que, además de revisar la sintaxis, el
compilador hace algo (dar de alta una variable, generar un cuádruplo...).

Cómo se ponen aquí: el código de una función p_... corre cuando su regla se
COMPLETA. Si algo tiene que pasar justo al leer una palabra, esa palabra va en
su propia reglita:

    estatuto_while  : condicion_while DO body SEMICOLON         <- punto 22 al terminar
    condicion_while : inicio_while LPAREN expresion RPAREN      <- punto 18 (GOTOF)
    inicio_while    : WHILE                                     <- punto 21 al leer while

Dentro de cada función, p[1], p[2]... son las piezas de la regla, en orden.

Lista de puntos (los números son los del documento):

  Directorio y variables
    S1  p_inicio_programa       da de alta el programa (alcance global)
    S2  p_declaracion           da de alta las variables de `x, y : int;`
    S3  p_nombre_funcion        da de alta la función (void, int o float); si
                                tiene tipo, le aparta su buzón global de regreso
    S4  p_parametro             da de alta el parámetro
    S5  p_funcion               regresa al alcance global
    S6  p_destino_asignacion    la variable de la izquierda del = debe existir
    S7  p_operando_id           la variable de una expresión debe existir
    S8  p_inicio_llamada        la función llamada debe existir
    S9  p_estatuto_return       return solo en funciones int/float, y del tipo correcto
    S10 p_funcion               una función int/float debe tener al menos un return

  Expresiones, asignación y print
     1  p_operando_id                   mete la variable a PilaO
     2  p_operando_constante            mete la constante a PilaO
     3  p_operador_...                  mete + - * / > < != a POper
     4  p_termino                       genera el cuádruplo de * o /
     5  p_exp                           genera el cuádruplo de + o -
     6  p_expresion                     genera el cuádruplo de > < !=
     7  p_abre_parentesis               mete el fondo falso
     8  p_factor_parentesis             quita el fondo falso
     9  p_factor                        menos unario: -x
    10  p_destino_asignacion            mete la variable destino a PilaO
    11  p_destino_asignacion            mete el = a POper
    12  p_asignacion                    genera (=, valor, _, destino)
    13  p_elemento_print                genera (print, _, _, valor)
    14  p_elemento_print_letrero        genera (print, _, _, "letrero")
    30  p_estatuto_print                genera (PRINTLN, _, _, _)
    31  p_estatuto_read                 la variable debe existir; genera (READ, _, _, variable)

  if, while y funciones
    17  p_inicio_programa       genera el GOTO a main (pendiente)
    18  p_condicion_if          genera GOTOF (pendiente)
        p_condicion_while
    19  p_inicio_else           genera GOTO (pendiente) y rellena el GOTOF
    20  p_estatuto_if           rellena el salto pendiente
    21  p_inicio_while          guarda a dónde regresar
    22  p_estatuto_while        genera GOTO de regreso y rellena el GOTOF
    23  p_variables_funcion     anota dónde empieza la función
    24  p_funcion               genera ENDFUNC
    25  p_inicio_llamada        genera ERA y mete un fondo falso
    26  p_argumento             genera PARAM
    27  p_llamada_funcion       quita el fondo falso y genera GOSUB
    32  p_estatuto_return       genera (RETURN, valor, _, buzón)
    33  p_operando_llamada      copia el buzón a un temporal: (=, buzón, _, t1)
    28  p_inicio_main           rellena el GOTO a main
    29  p_programa              genera END
"""

import ply.yacc as yacc

from lexer import construir_lexer, tokens  # noqa: F401  (PLY necesita `tokens`)
from semantica.direcciones import Direcciones
from semantica.directorio import DirectorioFunciones
from semantica.errores import ErrorSintactico
from semantica.generador import (OPERADORES_MULTIPLICACION, OPERADORES_RELACIONALES,
                                 OPERADORES_SUMA, GeneradorCuadruplos, tipo_de_constante)

start = "programa"

# Se crean de nuevo en cada compilar(); los puntos neurálgicos los van llenando.
directorio = None   # funciones y variables
generador = None    # pilas y cuádruplos


# Programa:  program demo; var ... funciones ... main { ... } end
def p_programa(p):
    'programa : inicio_programa SEMICOLON vars funciones inicio_main body END'
    # Punto 29: es la última regla que se completa. Genera END.
    generador.fin_programa()
    directorio.fin_programa()


def p_inicio_programa(p):
    'inicio_programa : PROGRAM ID'
    # Puntos S1 y 17. Ejemplo: `program demo` crea el alcance 'demo'
    # y genera el cuádruplo 1: (GOTO, _, _, ???), que brinca a main.
    directorio.crear_programa(p[2])
    generador.generar_goto_main()


def p_inicio_main(p):
    'inicio_main : MAIN'
    # Punto 28: aquí empieza main. Se rellena el GOTO del cuádruplo 1.
    directorio.inicio_main()
    generador.inicio_main()

#----

# Variables:  var x, y : int;  z : float;
def p_vars(p):
    '''vars                : VAR lista_declaraciones
                           | vacio
    lista_declaraciones : declaracion lista_declaraciones
                        | declaracion'''


def p_declaracion(p):
    'declaracion : lista_ids COLON tipo SEMICOLON'
    # UNA declaración:  x, y : int;
    for nombre, linea in p[1]:
        directorio.agregar_variable(nombre, p[3], linea)
 

def p_lista_ids(p):
    '''lista_ids : ID COMMA lista_ids
                 | ID'''
    # Los nombres de UNA declaración:  x, y
    resto = p[3] if len(p) == 4 else []
    p[0] = [(p[1], p.lineno(1))] + resto

# Los tipos de dato 
def p_tipo(p):
    '''tipo : INT
            | FLOAT'''
    # El tipo de UNA declaración:  int
    p[0] = p[1]


# Funciones:  void saluda(a : int) [ var k : int; { ... } ];
#             int suma(a : int, b : int) [ { return a + b; } ];

def p_funciones(p):
    '''funciones : funcion funciones
                 | vacio'''

# Funcion: suma ( )
def p_funcion(p):
    'funcion : nombre_funcion LPAREN parametros RPAREN variables_funcion body RBRACKET SEMICOLON'
    # Puntos 24, S5 y S10: terminó la función. Si es int/float debe tener return.
    # Genera ENDFUNC y regresa al alcance global.
    generador.fin_funcion()
    directorio.fin_funcion(p.lineno(8))


def p_nombre_funcion(p):
    '''nombre_funcion : VOID ID
                      | tipo ID'''
    # Punto S3. Ejemplo: `int suma` da de alta 'suma' con tipo int y le aparta
    # su buzón global. Lo que se declare después es local a ella.
    directorio.crear_funcion(p[2], p[1], p.lineno(2))


def p_variables_funcion(p):
    'variables_funcion : LBRACKET vars'
    # Punto 23: ya se declararon sus variables. El siguiente cuádruplo es el
    # primero de la función: GOSUB brinca ahí.
    generador.inicio_funcion(directorio.funcion_actual())


def p_parametros(p):
    '''parametros       : lista_parametros
                        | vacio
    lista_parametros : parametro COMMA lista_parametros
                     | parametro'''


def p_parametro(p):
    'parametro : ID COLON tipo'
    # Punto S4: un parámetro es una variable local que además va en la firma.
    directorio.agregar_variable(p[1], p[3], p.lineno(1), es_parametro=True)


# ---------------------------------------------------------------------------
# Estatutos
# ---------------------------------------------------------------------------
def p_body(p):
    'body : LBRACE estatutos RBRACE'


def p_estatutos(p):
    '''estatutos : estatuto estatutos
                 | vacio'''


def p_estatuto(p):
    '''estatuto : asignacion
                | estatuto_if
                | estatuto_while
                | llamada
                | estatuto_read
                | estatuto_return
                | estatuto_print'''


# --- read:  read(x); -------------------------------------------------------
def p_estatuto_read(p):
    'estatuto_read : READ LPAREN ID RPAREN SEMICOLON'
    # La variable debe existir. Va a PilaO y se genera (READ, _, _, variable).
    variable = directorio.buscar_variable(p[3], p.lineno(3))
    generador.meter_operando(variable.direccion, variable.tipo, variable.nombre)
    generador.generar_read()


# --- return:  return a + b; ----------------------------------------------
def p_estatuto_return(p):
    'estatuto_return : RETURN expresion SEMICOLON'
    # Puntos S9 y 32: solo dentro de una función int/float, con un valor que se
    # pueda asignar a su tipo. Genera (RETURN, valor, _, buzón).
    generador.generar_return(directorio.funcion_actual(), p.lineno(1))


# --- Asignación:  x = y + 1; ----------------------------------------------
def p_asignacion(p):
    'asignacion : destino_asignacion expresion SEMICOLON'
    # Punto 12. Ejemplo: `x = y + 1;` -> (+, y, 1, t1) y luego (=, t1, _, x)
    generador.generar_asignacion(p.lineno(3))


def p_destino_asignacion(p):
    'destino_asignacion : ID ASSIGN'
    # Puntos S6, 10 y 11: la variable de la izquierda debe existir.
    # Ella va a PilaO y el = va a POper.
    variable = directorio.buscar_variable(p[1], p.lineno(1))
    generador.meter_operando(variable.direccion, variable.tipo, variable.nombre)
    generador.meter_operador(p[2])


# --- if:  if (x > 0) { ... } else { ... }; -------------------------------
def p_estatuto_if(p):
    'estatuto_if : condicion_if body parte_else SEMICOLON'
    # Punto 20: terminó el if. El salto pendiente brinca al cuádruplo que sigue.
    generador.fin_if()


def p_parte_else(p):
    '''parte_else : inicio_else body
                  | vacio'''


def p_condicion_if(p):
    'condicion_if : IF LPAREN expresion RPAREN'
    # Punto 18: la condición debe ser bool. Genera (GOTOF, condición, _, ???);
    # el destino se rellena después.
    generador.generar_gotof("if", p.lineno(4))


def p_inicio_else(p):
    'inicio_else : ELSE'
    # Punto 19: genera (GOTO, _, _, ???) para que la parte verdadera se salte
    # el else, y rellena el GOTOF para que, si la condición es falsa, brinque aquí.
    generador.generar_else()


# --- while:  while (i < 10) do { ... }; ----------------------------------
def p_estatuto_while(p):
    'estatuto_while : condicion_while DO body SEMICOLON'
    # Punto 22: genera (GOTO, _, _, inicio) y rellena el GOTOF con lo que sigue.
    generador.fin_while()


def p_condicion_while(p):
    'condicion_while : inicio_while LPAREN expresion RPAREN'
    # Punto 18: igual que en el if, genera el GOTOF pendiente.
    generador.generar_gotof("while", p.lineno(4))


def p_inicio_while(p):
    'inicio_while : WHILE'
    # Punto 21: guarda el número del cuádruplo donde empieza la condición.
    # Ahí se regresa en cada vuelta.
    generador.inicio_while()


# --- Llamada:  saluda(3, 4 * 2);   o, dentro de una expresión,  x = suma(1, 2) * 3;
def p_llamada(p):
    'llamada : llamada_funcion SEMICOLON'
    # Como estatuto. Si la función es int/float, su valor simplemente no se usa.


def p_llamada_funcion(p):
    'llamada_funcion : inicio_llamada argumentos RPAREN'
    # Punto 27: revisa cuántos argumentos llegaron, quita el fondo falso y
    # genera (GOSUB, función, _, inicio). Pasa la función hacia arriba.
    p[0] = generador.generar_gosub(p.lineno(3))


def p_argumentos(p):
    '''argumentos       : lista_argumentos
                        | vacio
    lista_argumentos : argumento COMMA lista_argumentos
                     | argumento'''


def p_inicio_llamada(p):
    'inicio_llamada : ID LPAREN'
    # Puntos S8 y 25: la función debe existir. Genera (ERA, _, _, función) y
    # mete un fondo falso para que los argumentos no se mezclen con la expresión
    # que rodea a la llamada.
    funcion = directorio.buscar_funcion(p[1], p.lineno(1))
    generador.generar_era(funcion)


def p_argumento(p):
    'argumento : expresion'
    # Punto 26: revisa el tipo del argumento y genera (PARAM, argumento, _, parámetro).
    generador.generar_param(p.lexer.lineno)


# --- print:  print("x vale", x + 1); ---------------------------------------
def p_estatuto_print(p):
    'estatuto_print : PRINT LPAREN elementos_print RPAREN SEMICOLON'
    # Punto 30: genera (PRINTLN, _, _, _). Así todo el print sale en un renglón.
    generador.generar_println()


def p_elementos_print(p):
    '''elementos_print : elemento_print COMMA elementos_print
                       | elemento_print'''


def p_elemento_print(p):
    'elemento_print : expresion'
    # Punto 13: genera (print, _, _, resultado de la expresión).
    generador.generar_print()


def p_elemento_print_letrero(p):
    'elemento_print : CTE_STRING'
    # Punto 14: un letrero es una constante; genera (print, _, _, "letrero").
    generador.generar_print_letrero(p[1])


# ---------------------------------------------------------------------------
# Expresiones
# ---------------------------------------------------------------------------
# Un nivel por precedencia. El de más abajo se resuelve primero:
#   expresion  ->  > < !=
#   exp        ->  + -
#   termino    ->  * /
#   factor     ->  ( ), números, variables, llamadas a función
# `exp : exp + termino` (recursión izquierda) hace que a - b - c sea (a - b) - c.
def p_expresion(p):
    '''expresion : exp
                 | exp operador_relacional exp'''
    # Punto 6. Ejemplo: `x > y` -> (>, x, y, t1), y t1 es bool.
    generador.resolver(OPERADORES_RELACIONALES, p.lexer.lineno)


def p_exp(p):
    '''exp : termino
           | exp operador_suma termino'''
    # Punto 5: si en POper espera un + o -, genera su cuádruplo.
    generador.resolver(OPERADORES_SUMA, p.lexer.lineno)


def p_termino(p):
    '''termino : factor
               | termino operador_multiplicacion factor'''
    # Punto 4: si en POper espera un * o /, genera su cuádruplo.
    # Ejemplo: en `b + c * d` el (*, c, d, t1) sale antes que el +.
    generador.resolver(OPERADORES_MULTIPLICACION, p.lexer.lineno)


def p_operador(p):
    '''operador_relacional     : GT
                               | LT
                               | NE
    operador_suma           : PLUS
                            | MINUS
    operador_multiplicacion : TIMES
                            | DIVIDE'''
    # Punto 3: el operador espera en POper hasta tener sus dos operandos.
    generador.meter_operador(p[1])


def p_factor(p):
    '''factor : operando
              | PLUS operando
              | MINUS operando'''
    # Punto 9: `-5` es la constante -5; `-x` genera (neg, x, _, t1).
    if p[1] == "-":
        generador.negar()


def p_factor_parentesis(p):
    'factor : abre_parentesis expresion RPAREN'
    # Punto 8: se cerró el paréntesis; se quita el fondo falso.
    generador.cerrar_parentesis()


def p_abre_parentesis(p):
    'abre_parentesis : LPAREN'
    # Punto 7: el fondo falso hace que lo de adentro del paréntesis se resuelva primero.
    generador.abrir_parentesis()


def p_operando_id(p):
    'operando : ID'
    # Puntos S7 y 1: la variable debe existir. Va a PilaO y su tipo a PTipos.
    variable = directorio.buscar_variable(p[1], p.lineno(1))
    generador.meter_operando(variable.direccion, variable.tipo, variable.nombre)


def p_operando_llamada(p):
    'operando : llamada_funcion'
    # Punto 33: la función debe ser int/float. Copia su buzón a un temporal,
    # (=, buzón, _, t1), y el temporal va a PilaO.
    generador.recibir_valor_de_regreso(p[1], p.lexer.lineno)


def p_operando_constante(p):
    '''operando : CTE_INT
                | CTE_FLOAT'''
    # Punto 2: la constante recibe su dirección (o reutiliza la que ya tenía).
    generador.meter_constante(p[1], tipo_de_constante(p[1]))


# ---------------------------------------------------------------------------
# Regla vacía y errores
# ---------------------------------------------------------------------------
def p_vacio(p):
    'vacio :'


def p_error(token):
    """PLY la llama cuando un token no encaja en ninguna regla."""
    if token is None:
        raise ErrorSintactico("el programa terminó antes de lo esperado (¿falta 'end'?)")
    raise ErrorSintactico(f"no se esperaba '{token.value}' (token {token.type})", token.lineno)


_parser = yacc.yacc(debug=False, write_tables=False)


class Compilacion:
    """Lo que deja el compilador: el directorio, las direcciones (con la tabla de constantes) y los cuádruplos."""

    def __init__(self, directorio, generador):
        self.directorio = directorio
        self.generador = generador
        self.direcciones = generador.direcciones
        self.cuadruplos = generador.cuadruplos


def compilar(codigo, con_traza=False):
    """
    Compila el texto de un programa BabyDuck y regresa una Compilacion.
    Si hay un error lanza ErrorLexico, ErrorSintactico o ErrorSemantico.
    Con con_traza=True guarda también las pilas después de cada paso.
    """
    global directorio, generador
    direcciones = Direcciones()
    directorio = DirectorioFunciones(direcciones)
    generador = GeneradorCuadruplos(direcciones, con_traza)
    _parser.parse(codigo, lexer=construir_lexer())
    return Compilacion(directorio, generador)

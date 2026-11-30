"""
parser.py - Parser de BabyDuck con generación de cuádruplos (entrega 4).

Misma gramática de las entregas anteriores. Sobre los puntos de la entrega 3
se agregan los que traducen los estatutos no lineales (if, else, while), la
declaración e invocación de funciones, y el uso de direcciones virtuales.

Recordatorio de cómo se pone un punto neurálgico en PLY:
  * al FINAL de una regla  -> es el código de la función `p_*` de esa regla;
  * a la MITAD de una regla -> un no terminal vacío `np_*` puesto en ese lugar
    (dentro de su función, `p[-1]` es el símbolo que quedó justo antes).

Puntos de la entrega 2 (directorio de funciones y tablas de variables):

    S1 np_crear_programa      S5 np_cerrar_funcion
    S2 p_decl                 S6 np_meter_destino (verifica la variable)
    S3 np_crear_funcion       S7 p_operando_id    (verifica la variable)
    S4 p_param                S8 np_verificar_funcion

Puntos nuevos de esta entrega (los números son los del documento):

     1 p_operando_id          mete el id y su tipo a PilaO / PTipos
     2 p_operando_cte         mete la constante y su tipo
     3 np_meter_operador      mete + - * / > < != a POper
     4 np_resolver_mult       si el tope de POper es * o /, genera el cuádruplo
     5 np_resolver_suma       si el tope de POper es + o -, genera el cuádruplo
     6 np_resolver_rel        si el tope de POper es relacional, genera el cuádruplo
     7 np_fondo_falso         al abrir paréntesis mete el fondo falso
     8 np_quitar_fondo        al cerrar paréntesis lo quita
     9 np_negar               menos unario
    10 np_meter_destino       mete la variable destino de la asignación
    11 np_meter_operador      mete el "=" a POper (es la misma acción del punto 3)
    12 np_generar_asigna      genera (=, valor, _, destino)
    13 np_print_expresion     genera (print, _, _, valor)
    14 p_item_print_letrero   genera (print, _, _, "letrero")
    (15 y 16 se reemplazan en la entrega 4 por los puntos 18 y 26)

Puntos nuevos de la entrega 4:

    17 np_crear_programa      genera (GOTO, _, _, ???) para brincar a main
    18 np_gotof               la condición debe ser bool; genera GOTOF pendiente
    19 np_else                genera GOTO pendiente y rellena el GOTOF
    20 np_terminar_if         rellena el salto pendiente con el siguiente cuádruplo
    21 np_inicio_ciclo        guarda en PSaltos a dónde regresar en cada vuelta
    22 np_terminar_ciclo      genera GOTO al regreso y rellena el GOTOF
    23 np_empezar_funcion     anota en el directorio el cuádruplo donde empieza
    24 np_cerrar_funcion      genera ENDFUNC y guarda los recursos de la función
    25 np_era                 la función debe existir; genera ERA
    26 np_param               valida el argumento contra su parámetro; genera PARAM
    27 np_gosub               valida el número de argumentos; genera GOSUB
    28 np_empezar_main        rellena el GOTO del cuádruplo 1
    29 p_programa             genera END y guarda los recursos globales

Las direcciones virtuales se asignan en S2 y S4 (variables y parámetros), en
el punto 2 (constantes), en el 14 (letreros) y al pedir cada temporal.
"""

import ply.yacc as yacc

from cuadruplos import (OPERADORES_MULT, OPERADORES_REL, OPERADORES_SUMA,
                        GeneradorCuadruplos, tipo_de_constante)
from directorio import DirectorioFunciones
from errores import ErrorSintactico
from lexer import construir_lexer, tokens  # noqa: F401  (PLY necesita `tokens`)
from memoria import MemoriaVirtual

start = "programa"

# Estado del programa que se está compilando. `analizar()` crea objetos nuevos
# en cada llamada; las acciones de la gramática los van llenando.
directorio = None   # Directorio de funciones y tablas de variables (entrega 2)
generador = None    # Pilas y fila de cuádruplos (entrega 3)


def linea_del_anterior(p):
    """
    Línea del token que está justo antes de un punto neurálgico `np_*`.
    (`p.stack` es la pila del parser; su tope es ese token.)
    """
    # EN PALABRAS: Un np_ no tiene token propio, así que para decir en qué línea
    # hubo un error se usa la línea del token que quedó justo antes.
    # EJEMPLO: en  x = 5;  si x no existe, el error dice la línea donde está la x.
    return getattr(p.stack[-1], "lineno", p.lexer.lineno)


# ---------------------------------------------------------------------------
# Programa
# ---------------------------------------------------------------------------
def p_programa(p):
    """programa : PROGRAM ID np_crear_programa SEMICOLON vars_opt funcs MAIN np_empezar_main body END"""
    # EN PALABRAS: Un programa es: la palabra program, un nombre, punto y coma,
    # variables (opcionales), funciones (opcionales), main, su cuerpo y end.
    # Es la ÚLTIMA regla que se completa: todo lo demás está adentro de ella.
    # EJEMPLO:  program demo; var x : int; main { x = 1; } end
    # PUNTO 29: terminó el programa. Se genera END y se guardan los recursos
    # del alcance global (variables globales y temporales de main).
    generador.terminar_programa()
    directorio.cerrar_programa()


def p_np_crear_programa(p):
    """np_crear_programa :"""
    # EN PALABRAS: Corre justo después de leer  program demo
    # Crea el alcance global con el nombre del programa y genera el GOTO a main.
    # EJEMPLO: en  program demo;  ->  directorio con 'demo', cuádruplo 1: (GOTO, _, _, ???)
    # PUNTO S1: ya se leyó `program ID`. Se registra el alcance global con el
    # nombre del programa; las variables que sigan serán globales.
    directorio.crear_programa(p[-1])
    # PUNTO 17: el código de las funciones va antes que el de main, así que el
    # primer cuádruplo debe brincar a main. Todavía no se sabe dónde empieza.
    generador.generar_goto_main()


def p_np_empezar_main(p):
    """np_empezar_main :"""
    # EN PALABRAS: Corre justo después de leer la palabra main.
    # Rellena el GOTO del cuádruplo 1 con el número donde empieza main.
    # EJEMPLO: si las funciones ocuparon los cuádruplos 2 a 4, queda (GOTO, _, _, 5)
    # PUNTO 28: aquí empieza main. Se rellena el GOTO del cuádruplo 1, y los
    # temporales de main empiezan desde la base de su segmento.
    directorio.empezar_main()
    generador.empezar_main()


# ---------------------------------------------------------------------------
# Declaración de variables
# ---------------------------------------------------------------------------
def p_vars(p):
    """vars_opt   : VAR lista_decl
                  | empty
    lista_decl : decl lista_decl
               | decl"""
    # EN PALABRAS: Una sección de variables es la palabra var seguida de una o más
    # declaraciones, o no hay nada (empty). Solo dice la forma; no hace nada.
    # EJEMPLO:  var x, y : int;  z : float;   (var una vez, dos declaraciones)


def p_decl(p):
    """decl : lista_ids COLON tipo SEMICOLON"""
    # EN PALABRAS: Una declaración es una lista de nombres, dos puntos, un tipo y
    # punto y coma. Al completarse, da de alta cada nombre con ese tipo.
    # EJEMPLO:  x, y : int;
    #     p[1] = [("x", 2), ("y", 2)]   p[2] = ":"   p[3] = "int"   p[4] = ";"
    #     -> agregar_variable("x", "int", 2)  y  agregar_variable("y", "int", 2)
    # PUNTO S2: se terminó una declaración como `a, b : int;`. Hasta aquí se
    # conoce el tipo, así que ahora se dan de alta todos los ids de la lista.
    # `agregar_variable` valida que ninguno esté doblemente declarado.
    for nombre, linea in p[1]:
        directorio.agregar_variable(nombre, p[3], linea)


def p_lista_ids(p):
    """lista_ids : ID COMMA lista_ids
                 | ID"""
    # EN PALABRAS: Una lista de nombres es un nombre, coma y otra lista; o un solo nombre.
    # Junta los nombres con su línea en una lista de Python y la deja en p[0].
    # EJEMPLO:  x, y   ->   primero se arma [("y", 2)] y luego [("x", 2), ("y", 2)]
    # Junta los ids (con su línea) en una lista para usarla en el punto S2.
    resto = p[3] if len(p) == 4 else []
    p[0] = [(p[1], p.lineno(1))] + resto


def p_tipo(p):
    """tipo : INT
            | FLOAT"""
    # EN PALABRAS: Un tipo es la palabra int o la palabra float.
    # Deja el texto en p[0] para que p_decl o p_param lo encuentren en p[3].
    # EJEMPLO:  int  ->  p[0] = "int"
    p[0] = p[1]


# ---------------------------------------------------------------------------
# Funciones
# ---------------------------------------------------------------------------
def p_funcs(p):
    """funcs : func funcs
             | empty"""
    # EN PALABRAS: Las funciones son una función seguida de más funciones, o ninguna.
    # EJEMPLO: dos funciones seguidas, o el programa sin funciones.


def p_func(p):
    """func : VOID ID np_crear_funcion LPAREN params_opt RPAREN LBRACKET vars_opt np_empezar_funcion body RBRACKET np_cerrar_funcion SEMICOLON"""
    # EN PALABRAS: Una función es: void, nombre, paréntesis con parámetros, corchetes
    # con variables (opcionales) y cuerpo, y punto y coma al final.
    # Los np_ de en medio corren en el momento exacto en que se leyó cada parte.
    # EJEMPLO:  void suma(a : int, b : int) [ { total = a + b; } ];


def p_np_crear_funcion(p):
    """np_crear_funcion :"""
    # EN PALABRAS: Corre justo después de leer  void nombre
    # Revisa que la función no exista y la da de alta; desde aquí lo que se
    # declare es local a ella.
    # EJEMPLO: en  void suma(  ->  se crea 'suma' en el directorio
    # PUNTO S3: ya se leyó `void ID`. Se valida que la función no exista, se
    # crea su entrada (con su tabla de variables vacía) y pasa a ser el
    # alcance actual: parámetros y variables que sigan son locales a ella.
    directorio.crear_funcion(p[-1], linea_del_anterior(p))


def p_np_empezar_funcion(p):
    """np_empezar_funcion :"""
    # EN PALABRAS: Corre después de las variables de la función, antes de su cuerpo.
    # Anota en qué cuádruplo empieza la función, para que GOSUB sepa a dónde ir.
    # EJEMPLO: si ya había 1 cuádruplo, suma empieza en el 2
    # PUNTO 23: ya se declararon parámetros y variables; el siguiente cuádruplo
    # es el primero de la función. GOSUB va a brincar a ese número.
    generador.empezar_funcion(directorio.funciones[directorio.alcance_actual])


def p_np_cerrar_funcion(p):
    """np_cerrar_funcion :"""
    # EN PALABRAS: Corre después del ] que cierra la función.
    # Genera ENDFUNC, guarda cuánta memoria usó y regresa al alcance global.
    # EJEMPLO:  ];  ->  (ENDFUNC, _, _, _)
    # PUNTO 24 + S5: se genera ENDFUNC (regresar a quien llamó), se guarda
    # cuánta memoria local y temporal usó la función (para ERA) y lo que siga
    # vuelve a ser alcance global.
    generador.terminar_funcion()
    directorio.cerrar_funcion()


def p_params(p):
    """params_opt   : lista_params
                    | empty
    lista_params : param COMMA lista_params
                 | param"""
    # EN PALABRAS: Los parámetros son una lista separada por comas, o ninguno.
    # EJEMPLO:  (a : int, b : float)  o  ()


def p_param(p):
    """param : ID COLON tipo"""
    # EN PALABRAS: Un parámetro es un nombre, dos puntos y un tipo.
    # Lo da de alta como variable local y anota su tipo en la firma de la función.
    # EJEMPLO:  a : int  ->  variable local a (int) y la firma queda (int)
    # PUNTO S4: un parámetro es una variable local de la función y además se
    # anota su tipo en la firma (lista de parámetros) de la función.
    directorio.agregar_variable(p[1], p[3], p.lineno(1), es_parametro=True)


# ---------------------------------------------------------------------------
# Cuerpo y estatutos
# ---------------------------------------------------------------------------
def p_body(p):
    """body      : LBRACE estatutos RBRACE
    estatutos : estatuto estatutos
              | empty
    estatuto  : asigna
              | condicion
              | ciclo
              | llamada
              | imprime"""
    # EN PALABRAS: Un cuerpo es llaves con cero o más estatutos adentro.
    # Un estatuto es una asignación, un if, un while, una llamada o un print.
    # EJEMPLO:  { x = 1; print(x); }


def p_asigna(p):
    """asigna : ID np_meter_destino ASSIGN np_meter_operador expresion np_generar_asigna SEMICOLON"""
    # EN PALABRAS: Una asignación es: nombre, =, una expresión y punto y coma.
    # Los np_ de en medio hacen todo el trabajo.
    # EJEMPLO:  x = y + 1;


def p_np_meter_destino(p):
    """np_meter_destino :"""
    # EN PALABRAS: Corre justo después de leer el nombre de la izquierda del =.
    # Revisa que esa variable exista y la mete a PilaO (es el destino).
    # EJEMPLO: en  x = y + 1;  ->  revisa x y la mete a la pila
    # PUNTO S6 + PUNTO 10: la variable del lado izquierdo de `=` debe estar
    # declarada. Se mete a PilaO (y su tipo a PTipos) para usarla al final.
    variable = directorio.buscar_variable(p[-1], linea_del_anterior(p))
    generador.meter_operando(variable.direccion, variable.tipo, variable.nombre)


def p_np_meter_operador(p):
    """np_meter_operador :"""
    # EN PALABRAS: Corre justo después de leer un operador (+ - * / > < != =).
    # Lo deja pendiente en POper hasta que tenga sus dos operandos.
    # EJEMPLO: en  y + 1  al leer el +  ->  POper = [+]
    # PUNTO 3 (y 11): el operador que se acaba de leer queda pendiente en POper.
    # Se usa para + - * / > < != y también para el "=" de la asignación.
    generador.meter_operador(p[-1])


def p_np_generar_asigna(p):
    """np_generar_asigna :"""
    # EN PALABRAS: Corre cuando ya se tradujo toda la expresión de la derecha.
    # Revisa con el cubo que el tipo se pueda asignar y genera el cuádruplo =.
    # EJEMPLO:  x = y + 1;  ->  (+, y, 1, t1)  y luego  (=, t1, _, x)
    # PUNTO 12: ya se tradujo toda la expresión; su resultado está en el tope
    # de PilaO. Se valida con el cubo y se genera (=, valor, _, destino).
    generador.asignar(p.lexer.lineno)


def p_condicion(p):
    """condicion : IF LPAREN expresion RPAREN np_gotof body else_opt np_terminar_if SEMICOLON
    else_opt  : ELSE np_else body
              | empty"""
    # EN PALABRAS: Un if es: if, la condición entre paréntesis, un cuerpo, un else
    # con su cuerpo (opcional) y punto y coma.
    # EJEMPLO:  if (x > 0) { print(x); } else { print(0); };


def p_ciclo(p):
    """ciclo : WHILE np_inicio_ciclo LPAREN expresion RPAREN np_gotof DO body np_terminar_ciclo SEMICOLON"""
    # EN PALABRAS: Un while es: while, la condición entre paréntesis, do, un cuerpo
    # y punto y coma.
    # EJEMPLO:  while (i < 10) do { i = i + 1; };


def p_np_gotof(p):
    """np_gotof :"""
    # EN PALABRAS: Corre al cerrar el paréntesis de la condición de un if o while.
    # Revisa que la condición sea bool y genera un GOTOF sin destino.
    # EJEMPLO:  if (x > 0)  ->  (>, x, 0, t1)  y  (GOTOF, t1, _, ???)
    # PUNTO 18: los cuádruplos de la condición ya se generaron. Su resultado
    # debe ser bool. Se genera (GOTOF, resultado, _, ???) y su número se guarda
    # en PSaltos, porque el destino (después del cuerpo) aún no se conoce.
    # `p[-4]` es lo que quedó 4 símbolos atrás: `if` en IF ( expresion ) <aquí>,
    # y en el while es np_inicio_ciclo, que regresa la palabra "while".
    generador.generar_gotof(p[-4], linea_del_anterior(p))


def p_np_else(p):
    """np_else :"""
    # EN PALABRAS: Corre justo después de leer else.
    # Genera un GOTO sin destino (para brincar el else) y rellena el GOTOF.
    # EJEMPLO:  ... } else {  ->  (GOTO, _, _, ???) y el GOTOF apunta al inicio del else
    # PUNTO 19: terminó el bloque verdadero. Se genera (GOTO, _, _, ???) para
    # brincar el bloque falso, y el GOTOF se rellena: si la condición es falsa,
    # se brinca a este punto, el inicio del else.
    generador.generar_else()


def p_np_terminar_if(p):
    """np_terminar_if :"""
    # EN PALABRAS: Corre al terminar el if completo (con o sin else).
    # Rellena el salto pendiente con el cuádruplo que sigue.
    # EJEMPLO: si después del if viene el cuádruplo 9, el salto pendiente queda en 9
    # PUNTO 20: terminó el if (con o sin else). El salto pendiente (el GOTOF si
    # no hubo else, o el GOTO del else) se rellena con el siguiente cuádruplo.
    generador.terminar_if()


def p_np_inicio_ciclo(p):
    """np_inicio_ciclo :"""
    # EN PALABRAS: Corre justo después de leer while, antes de la condición.
    # Guarda el número del siguiente cuádruplo: ahí se regresa en cada vuelta.
    # EJEMPLO: si la condición empieza en el 2, se guarda el 2
    # PUNTO 21: antes de la condición. Se guarda en PSaltos el número del
    # siguiente cuádruplo: es a donde hay que regresar en cada vuelta.
    generador.marcar_inicio_ciclo()
    p[0] = "while"


def p_np_terminar_ciclo(p):
    """np_terminar_ciclo :"""
    # EN PALABRAS: Corre al terminar el cuerpo del while.
    # Genera el GOTO de regreso a la condición y rellena el GOTOF.
    # EJEMPLO:  (GOTO, _, _, 2)  y el GOTOF apunta al cuádruplo que sigue
    # PUNTO 22: terminó el cuerpo. Se genera (GOTO, _, _, regreso) para volver a
    # evaluar la condición, y el GOTOF se rellena con el cuádruplo que sigue.
    generador.terminar_ciclo()


def p_llamada(p):
    """llamada    : ID np_era LPAREN args_opt RPAREN np_gosub SEMICOLON
    args_opt   : lista_args
               | empty
    lista_args : expresion np_param COMMA lista_args
               | expresion np_param"""
    # EN PALABRAS: Una llamada es: nombre, paréntesis con argumentos separados por
    # comas (pueden ser expresiones) y punto y coma.
    # EJEMPLO:  suma(3, 4 * 2);


def p_np_era(p):
    """np_era :"""
    # EN PALABRAS: Corre justo después de leer el nombre de la función llamada.
    # Revisa que la función exista y genera ERA para reservar su memoria.
    # EJEMPLO:  suma(  ->  (ERA, _, _, suma)
    # PUNTO S8 + 25: solo se puede llamar a una función que ya esté en el
    # directorio. Se genera (ERA, _, _, función) para reservar su memoria.
    funcion = directorio.buscar_funcion(p[-1], linea_del_anterior(p))
    generador.generar_era(funcion)


def p_np_param(p):
    """np_param :"""
    # EN PALABRAS: Corre después de cada argumento.
    # Revisa su tipo contra el parámetro que le toca y genera PARAM.
    # EJEMPLO:  suma(3, ...  ->  (PARAM, 3, _, a)
    # PUNTO 26: cada argumento es una expresión que ya generó sus cuádruplos.
    # Se valida su tipo contra el parámetro que le toca y se genera
    # (PARAM, argumento, _, dirección del parámetro).
    generador.generar_param(linea_del_anterior(p))


def p_np_gosub(p):
    """np_gosub :"""
    # EN PALABRAS: Corre al cerrar el paréntesis de la llamada.
    # Revisa que sean tantos argumentos como parámetros y genera GOSUB.
    # EJEMPLO:  suma(3, 8);  ->  (GOSUB, suma, _, 2)
    # PUNTO 27: se valida que el número de argumentos sea el de parámetros y se
    # genera (GOSUB, función, _, cuádruplo donde empieza la función).
    generador.generar_gosub(linea_del_anterior(p))


def p_imprime(p):
    """imprime     : PRINT LPAREN lista_print RPAREN SEMICOLON
    lista_print : item_print COMMA lista_print
                | item_print
    item_print  : expresion np_print_expresion"""
    # EN PALABRAS: Un print es: print, paréntesis con elementos separados por comas
    # (expresiones o letreros) y punto y coma.
    # EJEMPLO:  print("x vale", x + 1);


def p_np_print_expresion(p):
    """np_print_expresion :"""
    # EN PALABRAS: Corre después de cada expresión dentro de un print.
    # Genera un cuádruplo print con el resultado.
    # EJEMPLO:  print(x + 1);  ->  (+, x, 1, t1)  y  (print, _, _, t1)
    # PUNTO 13: se imprime el resultado de la expresión (tope de PilaO).
    generador.imprimir_expresion()


def p_item_print_letrero(p):
    """item_print : CTE_STRING"""
    # EN PALABRAS: Un elemento de print también puede ser un letrero entre comillas.
    # Genera un print del letrero; no pasa por las pilas.
    # EJEMPLO:  print("hola");  ->  (print, _, _, "hola")
    # PUNTO 14: se imprime un letrero. No pasa por las pilas; recibe una
    # dirección en el segmento de constantes (tipo letrero).
    generador.imprimir_letrero(p[1])


# ---------------------------------------------------------------------------
# Expresiones
# ---------------------------------------------------------------------------
# La precedencia sale del ORDEN en que se resuelven los operadores pendientes:
#   * al terminar un factor  se resuelven * y /   (punto 4)
#   * al terminar un término se resuelven + y -   (punto 5)
#   * al terminar la segunda exp se resuelve el relacional (punto 6)
def p_expresion(p):
    """expresion       : exp expresion_resto
    expresion_resto : op_rel np_meter_operador exp np_resolver_rel
                    | empty"""
    # EN PALABRAS: Una expresión es una exp, y opcionalmente un relacional y otra exp.
    # EJEMPLO:  a + 1 > b   (exp  >  exp)   o solo  a + 1


def p_op_rel(p):
    """op_rel : GT
              | LT
              | NE"""
    # EN PALABRAS: Un operador relacional es >, < o !=.
    # Deja el texto en p[0] para que np_meter_operador lo encuentre.
    # EJEMPLO:  x != y  ->  p[0] = "!="
    # Se regresa el lexema para que np_meter_operador lo encuentre en p[-1].
    p[0] = p[1]


def p_np_resolver_rel(p):
    """np_resolver_rel :"""
    # EN PALABRAS: Corre al terminar el lado derecho de una comparación.
    # Genera el cuádruplo de la comparación; el resultado es bool.
    # EJEMPLO:  x > y  ->  (>, x, y, t1)
    # PUNTO 6: ya están los dos lados de la comparación; se genera su cuádruplo.
    generador.resolver(OPERADORES_REL, p.lexer.lineno)


def p_exp(p):
    """exp       : termino np_resolver_suma exp_resto
    exp_resto : PLUS np_meter_operador exp
              | MINUS np_meter_operador exp
              | empty"""
    # EN PALABRAS: Una exp es un término, y opcionalmente + o - con otra exp.
    # EJEMPLO:  a + b - c


def p_np_resolver_suma(p):
    """np_resolver_suma :"""
    # EN PALABRAS: Corre al terminar cada término.
    # Si hay un + o - pendiente en POper, genera su cuádruplo.
    # EJEMPLO:  a - b - c  ->  primero (-, a, b, t1)  y luego (-, t1, c, t2)
    # PUNTO 5: se terminó un término. Si hay un + o - pendiente en el tope de
    # POper, sus dos operandos ya están listos: se genera el cuádruplo.
    generador.resolver(OPERADORES_SUMA, p.lexer.lineno)


def p_termino(p):
    """termino       : factor np_resolver_mult termino_resto
    termino_resto : TIMES np_meter_operador termino
                  | DIVIDE np_meter_operador termino
                  | empty"""
    # EN PALABRAS: Un término es un factor, y opcionalmente * o / con otro término.
    # Como está un nivel abajo de exp, * y / se hacen antes que + y -.
    # EJEMPLO:  a * b / 2


def p_np_resolver_mult(p):
    """np_resolver_mult :"""
    # EN PALABRAS: Corre al terminar cada factor.
    # Si hay un * o / pendiente en POper, genera su cuádruplo.
    # EJEMPLO:  b + c * d  ->  (*, c, d, t1) sale antes que el +
    # PUNTO 4: se terminó un factor. Si hay un * o / pendiente en el tope de
    # POper, se genera su cuádruplo.
    generador.resolver(OPERADORES_MULT, p.lexer.lineno)


def p_factor(p):
    """factor : LPAREN np_fondo_falso expresion RPAREN np_quitar_fondo
              | PLUS operando
              | MINUS operando np_negar
              | operando"""
    # EN PALABRAS: Un factor es: una expresión entre paréntesis, o un operando con
    # signo + o - opcional.
    # EJEMPLO:  (a + b)   o   -x   o   5


def p_np_fondo_falso(p):
    """np_fondo_falso :"""
    # EN PALABRAS: Corre justo después de abrir un paréntesis.
    # Mete una marca a POper para que lo de adentro se resuelva primero.
    # EJEMPLO:  a * (b + c)  ->  el * espera hasta que se resuelva b + c
    # PUNTO 7: el fondo falso separa lo de adentro del paréntesis de los
    # operadores que estaban pendientes afuera.
    generador.meter_fondo_falso()


def p_np_quitar_fondo(p):
    """np_quitar_fondo :"""
    # EN PALABRAS: Corre justo después de cerrar el paréntesis. Quita la marca.
    # EJEMPLO:  a * (b + c)  ->  al cerrar, el * vuelve a quedar visible
    # PUNTO 8: se cerró el paréntesis; se quita el fondo falso.
    generador.quitar_fondo_falso()


def p_np_negar(p):
    """np_negar :"""
    # EN PALABRAS: Corre después de un operando con menos adelante.
    # Si es constante le cambia el signo; si es variable genera neg.
    # EJEMPLO:  -5  ->  constante -5     -x  ->  (neg, x, _, t1)
    # PUNTO 9: menos unario sobre el operando que se acaba de meter.
    generador.negar()


def p_operando_id(p):
    """operando : ID"""
    # EN PALABRAS: Un operando puede ser un nombre de variable.
    # Revisa que exista y lo mete a PilaO con su tipo.
    # EJEMPLO:  x  ->  PilaO = [x],  PTipos = [int]
    # PUNTO S7 + PUNTO 1: la variable debe estar declarada (en la función
    # actual o como global). Se mete a PilaO y su tipo a PTipos.
    variable = directorio.buscar_variable(p[1], p.lineno(1))
    generador.meter_operando(variable.direccion, variable.tipo, variable.nombre)


def p_operando_cte(p):
    """operando : CTE_INT
                | CTE_FLOAT"""
    # EN PALABRAS: Un operando también puede ser un número entero o flotante.
    # Le da su dirección de constante y lo mete a PilaO.
    # EJEMPLO:  3.5  ->  dirección 9000,  PTipos = [float]
    # PUNTO 2: una constante recibe su dirección en la tabla de constantes
    # (si el mismo valor ya apareció, se reutiliza esa dirección).
    generador.meter_constante(p[1], tipo_de_constante(p[1]))


# ---------------------------------------------------------------------------
# Producción vacía y manejo de errores
# ---------------------------------------------------------------------------
def p_empty(p):
    """empty :"""
    # EN PALABRAS: La regla vacía: no hay nada. Sirve para decir que algo es opcional.
    # EJEMPLO: vars_opt : empty  =  el programa no tiene variables


def p_error(tok):
    # EN PALABRAS: PLY la llama cuando el siguiente token no encaja en ninguna regla.
    # Si el token es None, el archivo se acabó antes de tiempo.
    # EJEMPLO:  x = * 4;  ->  no se esperaba '*' (token TIMES)
    if tok is None:
        raise ErrorSintactico("el programa terminó antes de lo esperado (¿falta 'end'?)")
    raise ErrorSintactico(f"no se esperaba '{tok.value}' (token {tok.type})", tok.lineno)


_parser = yacc.yacc(debug=False, write_tables=False)


class Compilacion:
    """Lo que produce el compilador para un programa."""

    def __init__(self, directorio, generador):
        self.directorio = directorio
        self.generador = generador
        self.memoria = generador.memoria
        self.cuadruplos = generador.cuadruplos


def analizar(codigo, con_traza=False):
    """
    Compila `codigo` hasta la generación de cuádruplos.

    Regresa una Compilacion con el directorio de funciones y los cuádruplos.
    Con `con_traza=True` el generador guarda además el estado de las pilas
    después de cada acción. Si el programa tiene un error lanza ErrorLexico,
    ErrorSintactico o ErrorSemantico.
    """
    # EN PALABRAS: Es la puerta de entrada: recibe el texto del programa y lo compila.
    # Crea memoria, directorio y generador vacíos, y el parser los va llenando.
    # EJEMPLO:  analizar(open("programas/minimo.bd").read())
    global directorio, generador
    memoria = MemoriaVirtual()
    directorio = DirectorioFunciones(memoria)
    generador = GeneradorCuadruplos(memoria, con_traza)
    _parser.parse(codigo, lexer=construir_lexer())
    return Compilacion(directorio, generador)

# Revisamos que los tokens vengan en un orden valido, segun nuestra gramatica .
# Si no hay errores, se generan los cuádruplos y se ejecutan en la máquina virtual.

import ply.yacc as yacc # lee todas, arma Tabla LALR -> Pila analiza el programa.

# Bottom up  , tokens -> juntando en reglas mas grandes -> programa
# Cada que junta una regla se llama reducir y corre codigo de funcion p
from lexer import construir_lexer, tokens 
from semantica.direcciones import Direcciones
from semantica.directorio import DirectorioFunciones
from semantica.errores import ErrorSintactico
from semantica.generador import (OPERADORES_MULTIPLICACION, OPERADORES_RELACIONALES,
                                 OPERADORES_SUMA, GeneradorCuadruplos, tipo_de_constante)

start = "programa"

# Se crean de nuevo en cada compilar(); los puntos neurálgicos los van llenando.
directorio = None # Al declarar se anota, revisa que no este repetido | Al usar, existe 
generador = None # genera los cuadruplos 

def p_programa(p):
    'programa : inicio_programa SEMICOLON vars funciones inicio_main body END'
    generador.fin_programa() # conforme el parser lee , generador acomoda en pilas POp ...
    directorio.fin_programa() 

def p_inicio_programa(p):
    'inicio_programa : PROGRAM ID'
    directorio.crear_programa(p[2])
    generador.generar_goto_main()

def p_inicio_main(p):
    'inicio_main : MAIN'
    generador.inicio_main()
    directorio.inicio_main()

#Variables

def p_vars(P):
    '''vars : VAR lista_declaraciones   
            | vacio
    lista_declaraciones : declaracion lista_declaraciones
            | declaracion'''

def p_declaracion(p):
    'declaracion : lista_ids COLON  tipo SEMICOLON'
    for nombre , linea in p[1]:
        directorio.agregar_variable(nombre, p[3], linea)

# a , b , c
def p_lista_ids(p):
    '''lista_ids :  ID COMMA lista_ids
                | ID'''
    resto = p[3] if len(p) == 4 else[]
    p[0] = [(p[1], p.lineno(1))] + resto

# Los tipos de dato
def p_tipo(p):
    '''tipo : INT
            | FLOAT''' 

    # El tipo de una declaracion: int
    p[0] = p[1]

# Funciones: 
def p_funciones(p):
    '''funciones : funcion funciones
                | vacio'''

def p_funcion(p):
    'funcion : nombre_funcion LPAREN parametros RPAREN variables_funcion body RBRACKET SEMICOLON'
    generador.fin_funcion()
    directorio.fin_funcion(p.lineno(8))

# Recursividad : da de alta la funcion antes de leer el cuerpo . asi se puede llamar a si misma
# VM : crea su propia memoria y apila la direccion que se queda igual  
# Cada llamara crea su propia memria con era y gosub 

def p_nombre_funcion(p):
    '''nombre_funcion : tipo ID
                    | VOID ID'''
    directorio.crear_funcion(p[2], p[1], p.lineno(2))

def p_parametros(p):
    '''parametros : lista_parametros
                | vacio
                
    lista_parametros : parametro COMMA lista_parametros
                    | parametro'''
    
    
def p_parametro(p):
    'parametro : ID COLON tipo'
    directorio.agregar_variable(p[1], p[3], p.lineno(1), es_parametro=True)


def p_variables_funcion(p):
    'variables_funcion : LBRACKET vars'
    generador.inicio_funcion(directorio.funcion_actual())

# Bloques y estatutos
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


def p_estatuto_read (p):
    'estatuto_read : READ LPAREN ID RPAREN SEMICOLON'
    # La variable debe existir. Se genera (READ, _, _, variable).
    variable = directorio.buscar_variable(p[3], p.lineno(3))
    generador.generar_read(variable)

def p_estatuto_return(p):
    'estatuto_return : RETURN expresion SEMICOLON'
    generador.generar_return(directorio.funcion_actual(), p.lineno(1))


# Asignaciones x = y + 1
def p_asignacion(p):
    'asignacion : destino_asignacion expresion SEMICOLON'
    # p[1] es la variable de la izquierda (la regresa destino_asignacion)
    generador.generar_asignacion(p[1], p.lineno(3))

def p_destino_asignacion(p):
    'destino_asignacion : ID ASSIGN'
    # se busca la variable antes de leer la expresión y se pasa a la asignación en p[0]
    p[0] = directorio.buscar_variable(p[1], p.lineno(1))


# if / else 
def p_estatuto_if(p):
    'estatuto_if : condicion_if body parte_else SEMICOLON'
    generador.fin_if()

def p_condicion_if(p):
    'condicion_if : IF LPAREN expresion RPAREN'
    generador.generar_gotof("if", p.lineno(4))

def p_parte_else(p):
    '''parte_else : inicio_else body
                | vacio'''

def p_inicio_else(p):
    'inicio_else : ELSE'
    generador.generar_else()


# while / do while 
def p_estatuto_while(p):
    'estatuto_while : condicion_while DO body SEMICOLON'
    generador.fin_while()
 
def p_condicion_while(p):
    'condicion_while : inicio_while LPAREN expresion RPAREN'
    generador.generar_gotof("while", p.lineno(4))  

def p_inicio_while(p):
    'inicio_while : WHILE'
    generador.inicio_while()

# llamadas 

def p_llamada(p):
    'llamada : llamada_funcion SEMICOLON'

def p_llamada_funcion(p):
    'llamada_funcion :  inicio_llamada argumentos RPAREN'
    p[0] = generador.generar_gosub(p.lineno(3))

def p_argumentos(p):
    '''argumentos : lista_argumentos
                | vacio
        lista_argumentos : argumento COMMA lista_argumentos
                    | argumento'''

def p_inicio_llamada(p):
    'inicio_llamada : ID LPAREN'
    funcion = directorio.buscar_funcion(p[1], p.lineno(1))
    generador.generar_era(funcion)

def p_argumento(p):
    'argumento : expresion'
    generador.generar_param(p.lexer.lineno)

# Print 

def p_estatuto_print(p):
    'estatuto_print : PRINT LPAREN elementos_print RPAREN SEMICOLON'
    generador.generar_println()

def p_elementos_print(p):
    '''elementos_print : elemento_print COMMA elementos_print
                    | elemento_print'''

def p_elemento_print(p):
    'elemento_print : expresion'
    generador.generar_print()

def p_elemento_print_string(p):
    'elemento_print : CTE_STRING'
    generador.generar_print_letrero(p[1])

# Expresiones por nivel de precedencia
# factor -> term -> exp -> expresion
def p_expresion(p):
    '''expresion : exp
                | exp operador_relacional exp'''
    generador.resolver(OPERADORES_RELACIONALES, p.lexer.lineno)

def p_exp(p):
    '''exp : termino
            | exp operador_suma termino'''
    generador.resolver(OPERADORES_SUMA, p.lexer.lineno)

def p_termino(p):
    '''termino : factor
            | termino operador_multiplicacion factor'''
    generador.resolver(OPERADORES_MULTIPLICACION, p.lexer.lineno)

# Operadores 
def p_operador(p):
    '''operador_relacional  : GT
                            | LT
                            | NE
    operador_suma           : PLUS
                            | MINUS
    operador_multiplicacion : TIMES
                            | DIVIDE'''
    generador.meter_operador(p[1])


# un operando o un operador con signo 
def p_factor(p):
    '''factor : operando
            | PLUS operando
            | MINUS operando'''
    if p[1] == "-":
        generador.negar()

# Crea un fondo falso 
def p_factor_parentesis(p):
    'factor : abre_parentesis expresion RPAREN'
    generador.cerrar_parentesis()

def p_abre_parentesis(p):
    'abre_parentesis : LPAREN'
    generador.abrir_parentesis()

def p_operando_id(p):
    'operando : ID'
    variable = directorio.buscar_variable(p[1], p.lineno(1))
    generador.meter_operando(variable.direccion, variable.tipo)

def p_operando_llamada(p):
    'operando : llamada_funcion'
    generador.recibir_valor_de_regreso(p[1], p.lexer.lineno)


def p_operando_constante(p):
    '''operando : CTE_INT
                | CTE_FLOAT''' 
    generador.meter_constante(p[1], tipo_de_constante(p[1]))

#Errores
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


def compilar(codigo):
    """
    Compila el texto de un programa BabyDuck y regresa una Compilacion.
    Si hay un error lanza ErrorLexico, ErrorSintactico o ErrorSemantico.
    """
    global directorio, generador
    direcciones = Direcciones()
    directorio = DirectorioFunciones(direcciones)
    generador = GeneradorCuadruplos(direcciones)
    _parser.parse(codigo, lexer=construir_lexer())
    return Compilacion(directorio, generador)
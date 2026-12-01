"""
Convierte el texto del programa en una lista de tokens:

    x = 5;   ->   ID(x)  ASSIGN(=)  CTE_INT(5)  SEMICOLON(;)

Aquí solo escribimos las REGLAS (expresiones regulares). PLY las junta y
arma el autómata que las reconoce (ver construir_lexer):

  * `tokens`               lista con el nombre de todos los tokens
  * variables t_NOMBRE     regex de un token sencillo
  * funciones t_NOMBRE     regex (en el docstring) + qué hacer con el valor
"""

import sys

import ply.lex as lex

from semantica.errores import ErrorLexico

# Una palabra reservada se ve igual que un ID. Por eso no tiene regex propia:
# t_ID la reconoce y luego se busca aquí si en realidad es reservada.
palabras_reservadas = {
    "program": "PROGRAM",
    "main": "MAIN",
    "end": "END",
    "var": "VAR",
    "int": "INT",
    "float": "FLOAT",
    "void": "VOID",
    "print": "PRINT",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "do": "DO",
    "return": "RETURN",
    "read": "READ",
}

# Todos los tokens del lenguaje. Al final se le suman las palabras reservadas,
# así que una palabra nueva solo se agrega en el diccionario de arriba.
tokens = [
    # Nombres y constantes
    "ID",
    "CTE_INT",
    "CTE_FLOAT",
    "CTE_STRING",
    # Operadores aritméticos
    "PLUS",
    "MINUS",
    "TIMES",
    "DIVIDE",
    # Operadores relacionales y asignación
    "GT",
    "LT",
    "NE",
    "ASSIGN",
    # Puntuación
    "SEMICOLON",
    "COMMA",
    "COLON",
    # Agrupadores
    "LPAREN",
    "RPAREN",
    "LBRACE",
    "RBRACE",
    "LBRACKET",
    "RBRACKET",
] + list(palabras_reservadas.values())


# Operadores y símbolos: solo necesitan su regex.
# PLY prueba primero las regex más largas: por eso "!=" gana sobre "=".

t_PLUS = r"\+"
t_MINUS = r"-"
t_TIMES = r"\*"
t_DIVIDE = r"/"
t_NE = r"!="
t_GT = r">"
t_LT = r"<"
t_ASSIGN = r"="
t_SEMICOLON = r";"
t_COMMA = r","
t_COLON = r":"
t_LPAREN = r"\("
t_RPAREN = r"\)"
t_LBRACE = r"\{"
t_RBRACE = r"\}"
t_LBRACKET = r"\["
t_RBRACKET = r"\]"

t_ignore = " \t\r"   # espacios y tabuladores no generan token


# Constantes e identificadores
# Son funciones porque además convierten su valor. El orden importa.

def t_CTE_FLOAT(t):
    r"\d+\.\d+" # Uno o mas digitos , un punto , y uno o mas digitos
    t.value = float(t.value)   
    return t


def t_CTE_INT(t):
    r"\d+" # Uno o mas digitos
    t.value = int(t.value)
    return t


def t_CTE_STRING(t):
    r'"[^"\n]*"' # Comillas dobles, cualquier caracter que no sea comilla ni salto de linea, comillas dobles
    t.value = t.value[1:-1]    # se guarda sin las comillas: hola mundo
    return t


def t_ID(t):
    r"[A-Za-z_][A-Za-z0-9_]*" # Una letra o guion bajo, seguido de letras, digitos o guiones bajos
    # Si es palabra reservada (while, if...) cambia de tipo; si no, se queda como ID.
    t.type = palabras_reservadas.get(t.value, "ID")
    return t


def t_newline(t):
    r"\n+" # Uno o mas saltos de linea
    # No genera token: solo cuenta líneas, para que los errores digan dónde están.
    t.lexer.lineno += len(t.value)


def t_error(t):
    """Ninguna regex reconoce este carácter (por ejemplo $ o @)."""
    raise ErrorLexico(f"carácter no reconocido '{t.value[0]}'", t.lineno)


# Funciones de apoyo para el lexer
def construir_lexer():
    """PLY junta las regex de este archivo y arma el autómata que las reconoce."""
    return lex.lex(module=sys.modules[__name__])


def tokenizar(codigo):
    """Todos los tokens como (tipo, valor, línea). Sirve para probar el lexer solo."""
    lexer = construir_lexer()
    lexer.input(codigo)
    return [(tok.type, tok.value, tok.lineno) for tok in lexer]

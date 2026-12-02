# Convierte el texto del programa en una lista de tokens:

import sys
# Construye el lexer y el parser
import ply.lex as lex 

from semantica.errores import ErrorLexico


# Deginimos las palabras reservadas
palabras_reservadas = {
    "program": "PROGRAM",
    "main": "MAIN",
    "end": "END",
    "var": "VAR",
    "int": "INT",
    "float": "FLOAT",
    "void": "VOID",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "do": "DO",
    "print": "PRINT",
    "return": "RETURN",
    "read": "READ",
}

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

# Regex 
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

#Constantes 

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
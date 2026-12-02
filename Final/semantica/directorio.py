# Es la tabla de simbolos , guarda que funcioens y que variales existen
# Se encarga de las reglas que tienen que ver con nombres

from semantica.direcciones import CONSTANTE, GLOBAL, LOCAL, TEMPORAL, Direcciones
from semantica.errores import ErrorSemantico
from semantica.tablas import TablaVariables

# Dice que es lo que guarda cada funcion y su alcance

TIPO_PROGRAMA = "programa"
TIPO_VOID = "void"

class Funcion:
    def __init__(self, nombre, tipo):
        self.nombre = nombre
        self.tipo = tipo
        self.parametros = []
        self.direcciones_parametros = []
        self.direccion_retorno = None
        self.tiene_return = False
        self.inicio = None
        self.recursos = {}
        self.variables = TablaVariables()

    def __repr__(self):
        return f"Funcion({self.nombre!r}, {self.tipo!r}, params={self.parametros})"

class DirectorioFunciones:
    'Todas las funciones del programa'

    def __init__(self, direcciones=None):
        self.funciones = {}
        self.nombre_programa = None
        self.alcance_actual = None
        self.direcciones = direcciones or Direcciones()

    def funcion_actual(self):
        return self.funciones[self.alcance_actual]

    # Alcances
    def crear_programa(self, nombre): 
        'El alcance global : primera entrada del directorio'
        self.nombre_programa = nombre
        self.funciones[nombre] = Funcion(nombre,TIPO_PROGRAMA)
        self.alcance_actual = nombre

    def crear_funcion(self, nombre, tipo = TIPO_VOID, linea=None):
        'Da de alta la funcion y la vuelve el alcance actual. Si es int o float'
        'Le aparta su buzon global para el valor de regreso'

        if nombre == self.nombre_programa:
            raise ErrorSemantico(
                f"la función '{nombre}' no puede llamarse igual que el programa", linea
            )
        if nombre in self.funciones:
            raise ErrorSemantico(f"la función '{nombre}' ya fue declarada", linea)
        funcion = Funcion(nombre, tipo)
        if tipo != TIPO_VOID:
            funcion.direccion_retorno = self.direcciones.variable(tipo, es_global=True)
        self.funciones[nombre] = funcion
        self.alcance_actual = nombre
        self.direcciones.nuevo_alcance() #sus locales y los temporales empiezan en cero 

    def fin_funcion(self, linea=None):
        'Guarda cuanta memoria uso la funcion (para ERA) y regresa al alcance global'
        funcion = self.funcion_actual()
        if funcion.tipo != TIPO_VOID and not funcion.tiene_return:
            raise ErrorSemantico(
                f"la función '{funcion.nombre}' es {funcion.tipo} y no tiene return", linea
            )
        funcion.recursos = {LOCAL: self.direcciones.locales.conteo(),
                            TEMPORAL: self.direcciones.temporales.conteo()}
        self.alcance_actual = self.nombre_programa

    def inicio_main(self):
        'Main usa el alcance global , pero sus temporales empiezan en cero'
        self.alcance_actual = self.nombre_programa
        self.direcciones.nuevo_alcance()

    def fin_programa(self):
        'Memoria que usa el programa: globales, temporales de main y constantes'
        self.funcion_actual().recursos = {GLOBAL : self.direcciones.globales.conteo(),
                                          TEMPORAL: self.direcciones.temporales.conteo(),
                                          CONSTANTE: self.direcciones.constantes.conteo()}

    def agregar_variable(self, nombre, tipo, linea=None, es_parametro=False):
        'Agrega la variable al alcance actual y le da su direccion'

        funcion = self.funcion_actual()
        if funcion.variables.existe(nombre):
            donde = "global" if self.alcance_actual == self.nombre_programa else \
                f"en la función '{self.alcance_actual}'"
            raise ErrorSemantico(f"la variable '{nombre}' ya fue declarada ({donde})", linea)
        es_global = self.alcance_actual == self.nombre_programa
        direccion = self.direcciones.variable(tipo, es_global)
        funcion.variables.agregar(nombre, tipo, es_parametro, direccion)
        if es_parametro:
            # la firma: tipo y dirección de cada parámetro, en orden
            funcion.parametros.append(tipo)
            funcion.direcciones_parametros.append(direccion)

    def buscar_variable(self, nombre, linea=None):
        'Busca primero en la funcion actual y luego en las globales'
        for alcance in (self.alcance_actual, self.nombre_programa):
            variable = self.funciones[alcance].variables.buscar(nombre)
            if variable is not None:
                return variable
        raise ErrorSemantico(f"la variable '{nombre}' no ha sido declarada", linea)

    #Funciones 

    def buscar_funcion(self, nombre, linea=None):
        funcion = self.funciones.get(nombre)
        if funcion is None or funcion.tipo == TIPO_PROGRAMA:
            raise ErrorSemantico(f"la función '{nombre}' no ha sido declarada", linea)
        return funcion


    def como_texto(self):
        lineas = []
        for funcion in self.funciones.values():
            if funcion.tipo == TIPO_PROGRAMA:
                lineas.append(f"[global] programa '{funcion.nombre}'")
            else:
                firma = ", ".join(funcion.parametros) or "sin parámetros"
                lineas.append(f"[función] {funcion.tipo} {funcion.nombre}({firma})"
                              f"  inicia en el cuádruplo {funcion.inicio}")
                if funcion.direccion_retorno is not None:
                    lineas.append(f"    regresa su valor en la global {funcion.direccion_retorno}")
            if funcion.recursos:
                lineas.append("    recursos: " + _recursos_como_texto(funcion.recursos))
            if len(funcion.variables) == 0:
                lineas.append("    (sin variables)")
            for variable in funcion.variables:
                clase = "parámetro" if variable.es_parametro else "variable"
                lineas.append(f"    {variable.nombre:<12} {variable.tipo:<6} {variable.direccion:>6}  {clase}")
        return "\n".join(lineas)


def _recursos_como_texto(recursos):
    """{"local": {"int": 2, "float": 0}} -> "local int=2" (sin los ceros)."""
    partes = []
    for segmento, conteo in recursos.items():
        usados = " ".join(f"{tipo}={n}" for tipo, n in conteo.items() if n)
        partes.append(f"{segmento} {usados or '-'}")
    return " | ".join(partes)
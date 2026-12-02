# Tabla de Constantes y Variables ma

# Constantes: Guarda cada constante una sola vez con su dirrecion. 
# Variables : Guarda tipo y direccion 

class Variable:
    def __init__(self, nombre, tipo, es_parametro=False, direccion=None):
        self.nombre = nombre
        self.tipo = tipo
        self.es_parametro = es_parametro # para saber si 
        self.direccion = direccion

    def __repr__(self):
        return f"Variable({self.nombre!r}, {self.tipo!r}, {self.direccion})"

class TablaVariables:
    'Las variables de un alcance'

    def __init__(self):
        self.variables = {}

    def existe(self, nombre):
        return nombre in self.variables

    def agregar(self, nombre, tipo, es_parametro = False, direccion = None):
        variable = Variable(nombre , tipo, es_parametro, direccion)
        self.variables[nombre] = variable
        return variable

    def buscar(self, nombre):
        'La variable o none si no esta'
        return self.variables.get(nombre)

    def __len__(self):
        return len(self.variables)

    def __iter__(self):
        return iter(self.variables.values())

class TablaConstantes:
    def __init__(self):
        self.constantes = {}

    def buscar(self, valor, tipo):
        'La direccion de la constante o None si todavia no esta'
        return self.constantes.get((tipo, valor))

    def agregar(self, valor, tipo , direccion):
        self.constantes[(tipo, valor)] = direccion

    def valor_de(self, direccion):
        'Al reves : que valor tiene la constante de esa direccion'
        for(_,valor), dir_constante in self.constantes.items():
            if dir_constante == direccion:
                return valor
        return None

    def valores(self):
        '(Direccion , valor) de cada constante La VM las carga con esto'
        return[(direccion, valor) for (_,valor), direccion in self.constantes.items()]

    def como_texto(self):
        lineas = []
        for(tipo, valor), direccion in sorted(self.constantes.items(), key=lambda x:x[1]):
            mostrado = f'"{valor}"' if tipo == "letrero" else valor
            lineas.append(f"  {direccion:>6}  {tipo:<8} {mostrado}")
        return "\n".join(lineas)

    def __len__(self):
        return len(self.constantes)




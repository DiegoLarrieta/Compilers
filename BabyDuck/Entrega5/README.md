# BabyDuck: compilador y máquina virtual

```
Entrega5/
├── main.py                  ← empieza aquí: compila y ejecuta un programa .bd
├── lexer.py                 1. texto → tokens (expresiones regulares)
├── parser.py                2. tokens → gramática + puntos neurálgicos
│
├── semantica/               3. lo que hace el compilador en cada punto neurálgico
│   ├── directorio.py           directorio de funciones (nombre, firma, recursos)
│   ├── tablas.py               tabla de variables y tabla de constantes
│   ├── cubo_semantico.py       qué tipo da cada operación (o si es error)
│   ├── direcciones.py          direcciones virtuales (1000, 2000, …)
│   ├── generador.py            genera los cuádruplos (PilaO, POper, PSaltos…)
│   ├── cuadruplo.py            qué es un cuádruplo y la lista de operadores
│   ├── estructuras.py          Pila y Fila
│   └── errores.py              errores léxicos, sintácticos, semánticos y de ejecución
│
├── maquina_virtual/         4. ejecuta los cuádruplos
│   ├── maquina.py              el ciclo: lee el cuádruplo, lo hace, sigue
│   └── memoria.py              memoria de ejecución y cómo una dirección encuentra su casilla
│
├── programas/               programas de ejemplo (.bd)
└── pruebas/                 pruebas automáticas, una por tema
```

## Cómo correrlo

```bash
cd BabyDuck/Entrega5
../.venv/bin/python main.py programas/factorial.bd                # compila y ejecuta
../.venv/bin/python main.py programas/factorial.bd --cuadruplos   # además, constantes y cuádruplos
../.venv/bin/python main.py programas/factorial.bd --tablas       # además, el directorio con direcciones
../.venv/bin/python main.py programas/factorial.bd --traza        # además, las pilas paso a paso
../.venv/bin/python main.py programas/factorial.bd --memoria      # además, la memoria al terminar
../.venv/bin/python -m unittest -v                                # todas las pruebas
```

## Dónde hacer un cambio

| Quiero…                                   | Archivo                                  |
|-------------------------------------------|------------------------------------------|
| agregar una palabra reservada o un símbolo | `lexer.py`                               |
| agregar un estatuto (como `read`)          | `parser.py` (regla y punto neurálgico)   |
| generar un cuádruplo nuevo                 | `semantica/generador.py`                 |
| permitir o prohibir una operación entre tipos | `semantica/cubo_semantico.py`         |
| que la máquina ejecute un operador nuevo   | `maquina_virtual/maquina.py`             |

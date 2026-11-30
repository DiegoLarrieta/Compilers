"""
estructuras.py - Pila y Fila.

  Pila (LIFO: el último que entra es el primero que sale)
      PilaO, PTipos, POper, PSaltos. Una `list` de Python: meter y sacar
      del final cuestan O(1).

  Fila (FIFO: el primero que entra es el primero que sale)
      Los cuádruplos. Una `list` más un índice al frente. Además deja
      consultar y RELLENAR el cuádruplo número i en O(1), que es lo que
      necesitan los saltos pendientes (GOTO, GOTOF).
"""


class Pila:
    """Pila LIFO."""

    def __init__(self):
        self._elementos = []

    def meter(self, elemento):
        """push: pone un elemento en el tope."""
        self._elementos.append(elemento)

    def sacar(self):
        """pop: quita y regresa el elemento del tope."""
        if self.esta_vacia():
            raise IndexError("se intentó sacar de una pila vacía")
        return self._elementos.pop()

    def tope(self):
        """top: regresa el elemento del tope SIN quitarlo (None si está vacía)."""
        return self._elementos[-1] if self._elementos else None

    def esta_vacia(self):
        return not self._elementos

    def como_lista(self):
        """Copia del contenido, del fondo al tope (para mostrar o depurar)."""
        return list(self._elementos)

    def __len__(self):
        return len(self._elementos)

    def __repr__(self):
        return f"Pila({self._elementos})"


class Fila:
    """Fila FIFO que además permite consultar y rellenar un elemento por posición."""

    def __init__(self):
        self._elementos = []
        self._frente = 0        # posición del primer elemento que no se ha desencolado

    def encolar(self, elemento):
        """enqueue: agrega un elemento al final de la fila."""
        self._elementos.append(elemento)

    def desencolar(self):
        """dequeue: quita y regresa el elemento del frente."""
        if self.esta_vacia():
            raise IndexError("se intentó desencolar de una fila vacía")
        elemento = self._elementos[self._frente]
        self._frente += 1
        return elemento

    def frente(self):
        """Regresa el primer elemento SIN quitarlo (None si está vacía)."""
        return None if self.esta_vacia() else self._elementos[self._frente]

    def __getitem__(self, posicion):
        """Elemento en la posición dada (0 = el frente), O(1)."""
        if not 0 <= posicion < len(self):
            raise IndexError(f"la fila no tiene la posición {posicion}")
        return self._elementos[self._frente + posicion]

    def esta_vacia(self):
        return len(self) == 0

    def como_lista(self):
        """Copia del contenido, del frente al final."""
        return self._elementos[self._frente:]

    def __len__(self):
        return len(self._elementos) - self._frente

    def __iter__(self):
        return iter(self.como_lista())

    def __repr__(self):
        return f"Fila({self.como_lista()})"

import tkinter as tk

from ui.components.logic import circle_spans


class DotImages:
    """Puntos de color (imágenes) para las tablas.

    Una tabla `ttk.Treeview` no puede colorear una celda, pero sí mostrar una
    imagen junto al texto de la primera columna. Las imágenes se guardan en
    una caché (Tk las borra si nadie las referencia) y se identifican por su
    color ya ajustado al modo, así que cambiar de tema solo crea las nuevas.
    """

    def __init__(self, size=12):
        self._size = size
        self._cache = {}

    def get(self, color):
        image = self._cache.get(color)

        if image is None:
            image = tk.PhotoImage(width=self._size, height=self._size)

            for y, start, end in circle_spans(self._size):
                image.put(color, to=(start, y, end, y + 1))

            self._cache[color] = image

        return image
"""Navegación entre las vistas de la ventana principal.

Una vista es cualquier objeto con:
    frame      widget que se coloca en pantalla
    refresh()  (opcional) recarga sus datos cada vez que se muestra
"""


class Navigator:

    def __init__(self, views, on_change=None):
        self._views = dict(views)
        self._current = None
        self._on_change = on_change

    def names(self):
        return list(self._views)

    def views(self):
        return list(self._views.values())

    def refresh_current(self):
        """Recarga la vista visible (por ejemplo, tras cambiar el tema)."""

        if self._current is None:
            return

        refresh = getattr(self._views[self._current], "refresh", None)

        if callable(refresh):
            refresh()

    def current(self):
        """Nombre de la vista visible (None si todavía no se mostró ninguna)."""
        return self._current

    def show(self, name):
        """Muestra una vista, oculta la anterior y recarga sus datos."""

        if name not in self._views:
            raise KeyError(f"Vista desconocida: {name!r}")

        if self._current is not None and self._current != name:
            self._views[self._current].frame.pack_forget()

        view = self._views[name]

        if self._current != name:
            view.frame.pack(fill="both", expand=True)

        self._current = name

        refresh = getattr(view, "refresh", None)

        if callable(refresh):
            refresh()

        if self._on_change:
            self._on_change(name)
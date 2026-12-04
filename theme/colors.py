"""Paleta de colores de la aplicación.

Ningún archivo de ui/ ni de visualization/ debe escribir colores a mano:
todos se importan de aquí. Así se pueden cambiar (o añadir un modo oscuro)
en un único sitio.
"""

# --- Superficies
BACKGROUND = "#F3F5F9"       # fondo de las ventanas
SURFACE = "white"            # tarjetas, tablas y paneles
BORDER = "#E0E5ED"           # bordes de tarjetas
PROGRESS_TRACK = "#E8EDF5"   # fondo de las barras de progreso
SELECTION = "#D6E4FF"        # fila seleccionada en tablas

# --- Texto
TEXT_TITLE = "#172B4D"       # títulos
TEXT = "#263238"             # texto normal
TEXT_MUTED = "#68778D"       # texto secundario
TEXT_ON_ACCENT = "white"     # texto sobre botones de color
TEXT_ON_DARK_MUTED = "#C5D3E8"  # texto secundario sobre la cabecera oscura

# --- Colores de acento
PRIMARY = "#315DA8"          # azul principal
SUCCESS = "#16865B"          # verde: ingresos, presupuesto en orden
DANGER = "#D94B4B"           # rojo: gastos, presupuesto excedido
WARNING = "#E09B32"          # ámbar: aviso al acercarse al límite
BUTTON_NEUTRAL = "#E3E8F0"   # botones secundarios

# --- Gráficos
GRID_LINE = "#CBD3DF"
CHART_REFERENCE = "#9AA8BD"  # serie de referencia en comparaciones

# --- Significado financiero
INCOME = SUCCESS
EXPENSE = DANGER
SAVINGS = PRIMARY


# --- Barra lateral
SIDEBAR = "#172B4D"
SIDEBAR_HOVER = "#26324A"
SIDEBAR_TEXT = "white"
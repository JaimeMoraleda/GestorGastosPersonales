# Gestor de Gastos Personales

Aplicación de escritorio desarrollada en Python para gestionar ingresos y gastos personales, controlar presupuestos y ahorro, y analizar los hábitos financieros con estadísticas y gráficos. Interfaz moderna con barra lateral y modo claro y oscuro.

## Características principales

### Movimientos
- Registro de ingresos y gastos con categoría, descripción, fecha e importe.
- Edición (también con doble clic) y eliminación con confirmación.
- Tabla ordenable pulsando las cabeceras (el texto se ordena sin distinguir acentos ni mayúsculas).
- Filtros por tipo, categoría, rango de fechas y texto de la descripción.
- Resumen de ingresos, gastos y ahorro de los movimientos mostrados.

### Presupuestos
- Límites de gasto por categoría y mes, con opción de copiarlos del mes anterior.
- Seguimiento visual: cuánto llevas gastado, cuánto te queda y cuánto te has excedido, con barras de progreso (verde, ámbar al 80 % y rojo al superarlo).
- Aviso inmediato al registrar o editar un gasto que afecta a un presupuesto.
- Selector de mes para consultar cualquier periodo.

### Categorías
- Categorías propias: crear, editar, archivar, fusionar y eliminar.
- Las listas de categorías se leen de la base de datos, y una categoría nueva se crea al usarla en un movimiento.
- Cada categoría tiene un color, que se muestra en las tablas, las barras de presupuesto y los gráficos. Se ajusta automáticamente para verse bien en modo claro y oscuro, aunque el usuario elija un color muy claro u oscuro.

### Estadísticas y gráficos
- Comparación de dos meses cualesquiera: ingresos, gastos, ahorro, tasa de ahorro y gasto por categoría, con un resumen en texto.
- Evolución de los últimos 12 meses.
- Pantalla de gráficos con el reparto de gastos, el ranking por categoría y los ingresos y gastos mensuales.

### Interfaz
- Barra lateral de navegación (Inicio, Movimientos, Presupuestos, Estadísticas y Gráficos).
- Pantalla de inicio con el resumen del mes actual y el estado de los presupuestos.
- Modo claro y oscuro, que se recuerda al cerrar la aplicación.
- Estados vacíos con ayuda cuando todavía no hay información.
- Colores con contraste verificado por pruebas automáticas (criterio WCAG) en ambos modos.

### Datos y seguridad
- Importes exactos: se guardan en céntimos enteros, sin errores de redondeo.
- Validaciones de importes, fechas y meses antes de guardar.
- Las categorías no distinguen mayúsculas de minúsculas ("alimentación" y "Alimentación" son la misma).
- Antes de actualizar la estructura de la base de datos, se crea una copia automática en `data/backups/`.

## Tecnologías utilizadas

- Python 3.14
- SQLite
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) y Tkinter
- Matplotlib

## Estructura del proyecto

```text
GestorGastosPersonales/
│
├── database/               # Acceso a SQLite
│   ├── db.py                   # Consultas
│   ├── category_db.py          # Consultas de categorías
│   ├── backup.py               # Copias de seguridad
│   └── migrations/             # Evolución del esquema (migration_001, 002...)
│
├── services/               # Lógica de negocio (única capa que usa database/)
│   ├── validators.py           # Validación y normalización de datos
│   ├── categories.py           # Categorías
│   ├── category_manager.py     # Crear, editar, archivar, fusionar y eliminar categorías
│   ├── category_colors.py      # Colores de las categorías (lectura)
│   ├── expense_manager.py      # Alta, edición y eliminación de movimientos
│   ├── budget_manager.py       # Presupuestos y seguimiento
│   ├── statistics.py           # Resúmenes y comparación mensual
│   ├── transaction_filters.py  # Filtros y búsqueda
│   └── settings.py             # Preferencias (tema claro/oscuro)
│
├── ui/                     # Interfaz
│   ├── main_window.py          # Ventana principal con barra lateral
│   ├── navigation.py           # Navegación entre pantallas
│   ├── home_view.py            # Inicio
│   ├── transactions_view.py    # Movimientos
│   ├── budgets_view.py         # Presupuestos
│   ├── statistics_view.py      # Estadísticas
│   ├── charts_view.py          # Gráficos
│   ├── categories_view.py      # Categorías
│   ├── category_logic.py       # Lógica de presentación de categorías
│   ├── filters_panel.py        # Barra de filtros
│   ├── view_logic.py           # Lógica de presentación (sin Tkinter)
│   ├── dialogs/                # Formularios modales
│   └── components/             # Piezas reutilizables (tarjetas, barras, selector de mes...)
│
├── visualization/          # Gráficos con Matplotlib
├── theme/                  # Colores (claro y oscuro), tipografías y colores de categorías
├── utils/                  # Herramientas compartidas (importes)
├── tests/                  # Pruebas automatizadas (unittest)
├── data/                   # Base de datos, copias y preferencias (no se sube a Git)
├── constants.py
├── main.py
├── requirements.txt
└── README.md
```

## Arquitectura

La aplicación se organiza en capas, y hay pruebas automáticas que comprueban estas reglas:

- **`ui/` y `visualization/` no acceden a la base de datos.** Piden la información a `services/`, que es la única capa que habla con `database/`. Así la interfaz se puede cambiar sin reescribir la lógica financiera.
- **Colores y tipografías se definen solo en `theme/`.** Ningún archivo de interfaz escribe colores ni fuentes a mano.
- **La lógica de presentación se separa del código de ventanas** (`ui/view_logic.py`, `ui/components/logic.py`, `visualization/chart_data.py`), de modo que se prueba sin abrir ninguna ventana.

## Base de datos

La aplicación usa SQLite en un archivo local (`data/expenses.db`), que se crea y se actualiza automáticamente al ejecutarla.

- **Movimientos (`transactions`):** identificador, fecha, tipo (ingreso o gasto), categoría, descripción e importe.
- **Presupuestos (`budgets`):** identificador, categoría, mes e importe. Solo puede haber uno por categoría y mes.
- **Categorías (`categories`):** identificador, nombre, tipo (ingreso o gasto), color, icono y estado (activa o archivada).
- **Importes en céntimos:** se guardan como números enteros (1234 = 12,34 €), de modo que las sumas son exactas.
- **Migraciones:** la versión del esquema se guarda en la propia base de datos y cada cambio estructural es una migración numerada. Conservan los datos existentes y se ejecutan dentro de una transacción: si una falla, se deshace por completo.
- **Copias de seguridad:** antes de aplicar migraciones sobre una base de datos con datos, se crea una copia en `data/backups/`.

## Instalación y ejecución

### 1. Clonar el repositorio

```bash
git clone https://github.com/JaimeMoraleda/GestorGastosPersonales.git
```

### 2. Acceder a la carpeta del proyecto

```bash
cd GestorGastosPersonales
```

### 3. Crear un entorno virtual

```bash
python -m venv venv
```

### 4. Instalar las dependencias

En Windows, ejecuta:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 5. Ejecutar la aplicación

```powershell
.\venv\Scripts\python.exe main.py
```

## Pruebas automatizadas

El proyecto incluye pruebas de la lógica de negocio, la base de datos y sus migraciones, la presentación, los gráficos, el tema y la arquitectura. Usan una base de datos temporal, nunca tus datos reales:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s . -t .
```

## Hoja de ruta

- [x] **Fase 0. Base técnica:** migraciones con copia de seguridad, importes en céntimos, módulo de tema, arquitectura por capas y pruebas de arquitectura.
- [x] **Fase 1. Diseño y navegación:** barra lateral, pantallas, selector de mes, estados vacíos, tablas ordenables, gráficos rediseñados y modo oscuro.
- [x] **Fase 2. Categorías personalizadas:** crear, editar, archivar, fusionar y eliminar, con color por categoría.
- [ ] **Fase 3. Gastos recurrentes** y panel de próximos pagos.
- [ ] **Fase 4. Objetivos de ahorro.**
- [ ] **Fase 5. Pantalla de inicio completa** (dashboard) con últimos movimientos y próximos pagos.
- [ ] **Fase 6. Importación y exportación** (CSV, Excel y PDF).
- [ ] **Fases 7 a 13.** Cuentas y transferencias, alta rápida, análisis inteligente, presupuestos avanzados, copias de seguridad desde la interfaz, etiquetas y funciones avanzadas.

## Objetivo del proyecto

Este proyecto tiene como objetivo desarrollar una aplicación práctica utilizando Python, aplicando conceptos de programación, gestión de bases de datos, organización del código mediante módulos y visualización de datos.

Además, forma parte de mi aprendizaje y desarrollo de proyectos personales para mejorar mis habilidades de programación.
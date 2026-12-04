# Gestor de Gastos Personales

Aplicación de escritorio desarrollada en Python para gestionar ingresos y gastos personales, controlar presupuestos y ahorro, y analizar los hábitos financieros mediante estadísticas y gráficos.

## Características principales

- **Registro de movimientos:** ingresos y gastos con categoría, descripción, fecha e importe. Edición y eliminación con confirmación.
- **Balance financiero:** ingresos, gastos y ahorro, calculados con importes exactos (sin errores de redondeo).
- **Filtros y búsqueda:** por tipo, categoría, rango de fechas y texto de la descripción.
- **Presupuestos mensuales:** límites de gasto por categoría y mes, con opción de copiarlos del mes anterior.
- **Seguimiento de presupuestos:** cuánto llevas gastado, cuánto te queda y cuánto te has excedido, con barras de progreso (verde, ámbar al 80 % y rojo al superarlo). Al registrar un gasto, la aplicación avisa si afecta a un presupuesto.
- **Estadísticas y comparación entre meses:** ingresos, gastos, ahorro y gasto por categoría de dos meses, con un resumen en texto y la evolución de los últimos 12 meses.
- **Gráficos:** gastos por categoría, distribución de gastos y comparación entre ingresos y gastos.
- **Validaciones:** importes, fechas y meses se comprueban y normalizan antes de guardarse. Las categorías no distinguen mayúsculas de minúsculas ("alimentación" y "Alimentación" son la misma).
- **Seguridad de los datos:** antes de actualizar la estructura de la base de datos, la aplicación guarda una copia automática en `data/backups/`.

## Tecnologías utilizadas

- Python
- SQLite
- Tkinter
- Matplotlib

## Estructura del proyecto

```text
GestorGastosPersonales/
│
├── database/              # Acceso a SQLite
│   ├── db.py                  # Consultas
│   ├── backup.py              # Copias de seguridad
│   └── migrations/            # Evolución del esquema (migration_001, 002...)
├── services/              # Lógica de negocio
│   ├── validators.py          # Validación y normalización de datos
│   ├── categories.py          # Categorías
│   ├── expense_manager.py     # Alta, edición y eliminación de movimientos
│   ├── budget_manager.py      # Presupuestos y seguimiento
│   ├── statistics.py          # Resúmenes y comparación mensual
│   └── transaction_filters.py # Filtros y búsqueda
├── ui/                    # Ventanas (main_window, presupuestos, estadísticas, filtros)
├── visualization/         # Gráficos con Matplotlib
├── theme/                 # Colores y tipografías de la aplicación
├── utils/                 # Herramientas compartidas (importes)
├── tests/                 # Pruebas automatizadas (unittest)
├── data/                  # Base de datos local y copias (no se sube a Git)
├── constants.py
├── main.py
├── requirements.txt
└── README.md
```

## Arquitectura

La aplicación se organiza en capas, y hay pruebas automáticas que comprueban estas reglas:

- **`ui/` y `visualization/` no acceden a la base de datos.** Piden la información a `services/`. Así la interfaz se puede cambiar sin reescribir la lógica financiera.
- **`services/` contiene toda la lógica y los cálculos.** Es la única capa que habla con `database/`.
- **Colores y tipografías se definen solo en `theme/`.** Ningún archivo de interfaz escribe colores ni fuentes a mano.

## Base de datos

La aplicación usa SQLite en un archivo local (`data/expenses.db`), que se crea y se actualiza automáticamente al ejecutar la aplicación.

- **Movimientos (`transactions`):** identificador, fecha, tipo (ingreso o gasto), categoría, descripción e importe.
- **Presupuestos (`budgets`):** identificador, categoría, mes e importe. Solo puede haber uno por categoría y mes.
- **Importes en céntimos:** se guardan como números enteros (1234 = 12,34 €), de modo que las sumas son exactas.
- **Migraciones:** la versión del esquema se guarda en la propia base de datos y cada cambio estructural es una migración numerada. Las migraciones conservan los datos existentes y se ejecutan dentro de una transacción: si una falla, se deshace por completo.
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

Las pruebas usan una base de datos temporal, nunca tus datos reales:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s . -t .
```

## Hoja de ruta

- [x] **Fase 0. Base técnica:** migraciones con copia de seguridad, importes en céntimos, módulo de tema, arquitectura por capas y pruebas de arquitectura.
- [ ] **Fase 1. Diseño y navegación:** barra lateral, vistas, selector de mes, estados vacíos, tablas ordenables y gráficos mejorados.
- [ ] **Fase 2. Categorías personalizadas:** crear, renombrar y fusionar, con colores e iconos.
- [ ] **Fase 3. Gastos recurrentes** y panel de próximos pagos.
- [ ] **Fase 4. Objetivos de ahorro.**
- [ ] **Fase 5. Pantalla de inicio (dashboard).**
- [ ] **Fase 6. Importación y exportación** (CSV, Excel y PDF).
- [ ] **Fases 7 a 13.** Cuentas y transferencias, alta rápida, análisis inteligente, presupuestos avanzados, copias de seguridad desde la interfaz, modo oscuro, etiquetas y funciones avanzadas.

## Objetivo del proyecto

Este proyecto tiene como objetivo desarrollar una aplicación práctica utilizando Python, aplicando conceptos de programación, gestión de bases de datos, organización del código mediante módulos y visualización de datos.

Además, forma parte de mi aprendizaje y desarrollo de proyectos personales para mejorar mis habilidades de programación.
# Gestor de Gastos Personales

Aplicación desarrollada en Python para gestionar ingresos y gastos personales, controlar el ahorro y analizar los hábitos financieros mediante estadísticas y gráficos.

## Características principales

- **Registro de movimientos:** permite registrar ingresos y gastos indicando categoría, descripción e importe.
- **Historial de movimientos:** consulta todos los movimientos registrados.
- **Balance financiero:** calcula los ingresos totales, los gastos y el ahorro acumulado.
- **Eliminación de movimientos:** permite eliminar operaciones mediante su identificador.
- **Filtros por fechas:** consulta los movimientos dentro de un periodo determinado.
- **Informes mensuales:** muestra los ingresos, gastos, ahorro y distribución de gastos por categoría de un mes concreto.
- **Visualización gráfica:** representa los gastos por categoría mediante gráficos.
<<<<<<< HEAD
- **Edición y búsqueda:** edita movimientos y filtra por tipo, categoría, fechas y texto de la descripción.
- **Presupuestos mensuales:** crea, modifica y elimina límites de gasto por categoría y mes, y cópialos de un mes al siguiente.
- **Seguimiento de presupuestos:** muestra cuánto llevas gastado, cuánto te queda y cuánto te has excedido, con barras de progreso (verde, ámbar al 80 % y rojo al superarlo). Al registrar un gasto, la aplicación avisa si afecta a un presupuesto.
- **Comparación entre meses:** compara ingresos, gastos, ahorro y gasto por categoría de dos meses, con un resumen en texto y la evolución de los últimos 12 meses.
=======
>>>>>>> origin/main

## Tecnologías utilizadas

- Python
- SQLite
- Matplotlib

## Estructura del proyecto

```text
GestorGastosPersonales/
│
<<<<<<< HEAD
├── database/            # Acceso a SQLite (db.py)
├── services/            # Lógica de negocio
│   ├── validators.py        # Validación y normalización de importes, fechas y meses
│   ├── categories.py        # Categorías y unificación de mayúsculas/minúsculas
│   ├── expense_manager.py   # Alta y edición de movimientos
│   ├── budget_manager.py    # Presupuestos y seguimiento (gastado / restante / exceso)
│   ├── statistics.py        # Resúmenes y comparación mensual
│   └── transaction_filters.py
├── ui/                  # Ventanas (filtros, presupuestos, estadísticas)
├── visualization/       # Gráficos con Matplotlib
├── tests/               # Pruebas automatizadas (unittest)
├── data/                # Base de datos local (no se sube a Git)
├── constants.py
├── gui.py
├── main.py
├── requirements.txt
└── README.md
=======
├── database/
│   ├── __init__.py
│   └── db.py
│
├── services/
│   ├── __init__.py
│   └── expense_manager.py
│
├── visualization/
│   ├── __init__.py
│   └── charts.py
│
├── data/
│
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
>>>>>>> origin/main
```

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

<<<<<<< HEAD
## Pruebas automatizadas

Las pruebas usan una base de datos temporal, nunca tus datos reales:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s . -t .
```

=======
>>>>>>> origin/main
## Base de datos

La aplicación utiliza SQLite para almacenar los movimientos financieros en una base de datos local.

La base de datos se inicializa automáticamente al ejecutar la aplicación por primera vez.

Cada movimiento almacena:

- Identificador.
- Fecha.
- Tipo de movimiento (ingreso o gasto).
- Categoría.
- Descripción.
- Importe.

## Objetivo del proyecto

Este proyecto tiene como objetivo desarrollar una aplicación práctica utilizando Python, aplicando conceptos de programación, gestión de bases de datos, organización del código mediante módulos y visualización de datos.

Además, forma parte de mi aprendizaje y desarrollo de proyectos personales para mejorar mis habilidades de programación.
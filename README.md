# 💰 Gestor de Gastos Personales

Aplicación de escritorio desarrollada en **Python** para gestionar las finanzas personales de forma sencilla y organizada. Permite registrar ingresos y gastos, controlar presupuestos mensuales, consultar estadísticas y analizar la evolución financiera mediante gráficos.

El proyecto utiliza **SQLite** para almacenar los datos localmente y **Matplotlib** para representar visualmente la información financiera.

---

## ✨ Funcionalidades

### 📊 Gestión de movimientos
- Registro de ingresos y gastos.
- Clasificación de movimientos por categorías.
- Consulta del historial completo de operaciones.
- Edición y eliminación de movimientos.
- Búsqueda y filtrado por tipo, categoría, fechas y descripción.

### 💶 Control financiero
- Cálculo automático de ingresos y gastos totales.
- Consulta del balance y ahorro acumulado.
- Filtrado de movimientos por periodos de tiempo.
- Generación de informes mensuales con un resumen de la actividad financiera.

### 🎯 Gestión de presupuestos
- Creación de presupuestos mensuales por categoría.
- Modificación y eliminación de presupuestos.
- Copia de presupuestos entre meses.
- Seguimiento del importe gastado, disponible y excedido.
- Barras de progreso con indicadores visuales:
  - 🟢 Presupuesto dentro del límite.
  - 🟠 Aviso al alcanzar el 80 %.
  - 🔴 Presupuesto superado.
- Avisos al registrar gastos que afectan a los presupuestos establecidos.

### 📈 Estadísticas y visualización
- Gráficos de distribución de gastos por categoría.
- Comparación financiera entre dos meses.
- Análisis de ingresos, gastos y ahorro.
- Evolución de los gastos durante los últimos 12 meses.
- Resúmenes para facilitar la interpretación de los hábitos financieros.

---

## 🛠️ Tecnologías utilizadas

| Tecnología | Aplicación en el proyecto |
|---|---|
| **Python** | Lenguaje principal de desarrollo. |
| **Tkinter** | Desarrollo de la interfaz gráfica. |
| **SQLite** | Almacenamiento y gestión de los datos. |
| **Matplotlib** | Generación de gráficos y visualizaciones. |
| **unittest** | Pruebas automatizadas del proyecto. |
| **Git y GitHub** | Control de versiones y alojamiento del código. |

---

## 📁 Estructura del proyecto

```text
GestorGastosPersonales/
│
├── database/
│   ├── __init__.py
│   └── db.py
│
├── services/
│   ├── __init__.py
│   ├── budget_manager.py
│   ├── categories.py
│   ├── expense_manager.py
│   ├── statistics.py
│   ├── transaction_filters.py
│   └── validators.py
│
├── ui/
│   ├── __init__.py
│   ├── budget_window.py
│   ├── filters_panel.py
│   └── statistics_window.py
│
├── visualization/
│   ├── __init__.py
│   ├── charts.py
│   └── stats_charts.py
│
├── tests/
│   ├── __init__.py
│   ├── base.py
│   ├── test_budgets.py
│   ├── test_statistics.py
│   ├── test_transactions.py
│   └── test_validators.py
│
├── data/                 # Datos locales (no incluidos en Git)
│
├── constants.py
├── gui.py
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

### Organización del código

El proyecto sigue una estructura modular para separar las responsabilidades:

- **database:** conexión, inicialización y operaciones con SQLite.
- **services:** lógica de negocio, gestión de movimientos, presupuestos, estadísticas y validaciones.
- **ui:** componentes y ventanas de la interfaz gráfica.
- **visualization:** generación de gráficos financieros.
- **tests:** pruebas automatizadas para comprobar el funcionamiento de los distintos módulos.

---

## 🚀 Instalación y ejecución

### Requisitos previos

- Windows 10 o Windows 11.
- Python instalado.
- Git (opcional, para clonar el repositorio).

### 1. Clonar el repositorio

```bash
git clone https://github.com/JaimeMoraleda/GestorGastosPersonales.git
```

### 2. Acceder al directorio

```bash
cd GestorGastosPersonales
```

### 3. Crear un entorno virtual

```powershell
python -m venv venv
```

### 4. Instalar las dependencias

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 5. Ejecutar la aplicación

```powershell
.\venv\Scripts\python.exe main.py
```

La aplicación abrirá su interfaz gráfica y, si es la primera ejecución, inicializará automáticamente la base de datos local.

---

## 🧪 Pruebas automatizadas

El proyecto incorpora pruebas automatizadas mediante `unittest` para comprobar diferentes partes de la aplicación:

- Gestión de ingresos y gastos.
- Creación y seguimiento de presupuestos.
- Cálculo de estadísticas.
- Validación de datos.

Para ejecutar todas las pruebas desde la raíz del proyecto:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s . -t .
```

Las pruebas utilizan una base de datos temporal, evitando modificar los datos financieros reales.

---

## 🗄️ Base de datos

La aplicación utiliza **SQLite** para almacenar la información financiera de forma local, sin necesidad de configurar un servidor externo.

Los movimientos almacenan información como:

- Identificador único.
- Fecha de la operación.
- Tipo de movimiento: ingreso o gasto.
- Categoría.
- Descripción.
- Importe.

Los datos se guardan localmente y la base de datos se inicializa automáticamente al ejecutar la aplicación.

Por privacidad, los archivos de bases de datos locales están excluidos del repositorio mediante `.gitignore`.

---

## 🎯 Objetivo y aprendizaje

Este proyecto nace con el objetivo de desarrollar una aplicación completa de gestión financiera personal, aplicando conocimientos de ingeniería informática y buenas prácticas de programación.

Durante su desarrollo se trabajan conceptos como:

- Programación modular y orientación a objetos.
- Diseño y desarrollo de interfaces gráficas.
- Persistencia y gestión de datos con SQL.
- Separación entre lógica de negocio e interfaz de usuario.
- Validación de entradas y tratamiento de errores.
- Análisis y visualización de datos.
- Pruebas automatizadas.
- Control de versiones con Git.

El proyecto forma parte de mi portfolio personal y representa una evolución progresiva de mis conocimientos de desarrollo de software.

---

## 👨‍💻 Autor

**Jaime Moraleda**

- GitHub: [@JaimeMoraleda](https://github.com/JaimeMoraleda)

---

*Desarrollado con Python para facilitar el control y análisis de las finanzas personales.*

"""Detecta clases de la interfaz que pisan un atributo o método de su clase base.

CustomTkinter y Tkinter guardan su estado en atributos privados (`_canvas`,
`_fg_color`...). Si una de nuestras clases usa el mismo nombre para otra cosa,
la librería falla más tarde, al redimensionar o redibujar, con errores como
«'FigureCanvasTkAgg' object has no attribute 'winfo_exists'».

La prueba lee el código de las clases base de la librería instalada, así que
se mantiene al día con cada versión de CustomTkinter.
"""

import ast
import importlib
import inspect
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LIBRARIES = ("customtkinter", "tkinter")

try:
    import customtkinter  # noqa: F401
except ImportError:      # la prueba real solo tiene sentido con la librería instalada
    customtkinter = None


def _is_dunder(name):
    return name.startswith("__") and name.endswith("__")


def assigned_attributes(class_node):
    """Nombres `x` de las asignaciones `self.x = ...` dentro de una clase."""

    names = set()

    for node in ast.walk(class_node):
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            targets = [node.target]
        else:
            continue

        for target in targets:
            for part in ast.walk(target):
                if (
                    isinstance(part, ast.Attribute)
                    and isinstance(part.value, ast.Name)
                    and part.value.id == "self"
                ):
                    names.add(part.attr)

    return names


def defined_names(class_node):
    """Métodos y atributos de clase que define una clase en su cuerpo."""

    names = set()

    for item in class_node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(item.name)
        elif isinstance(item, ast.Assign):
            for target in item.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)

    return names


def inherited_names(cls):
    """Todo lo que las clases base de CustomTkinter/Tkinter definen o asignan."""

    names = set()

    for base in cls.__mro__[1:]:
        if base.__module__.split(".")[0] not in LIBRARIES:
            continue

        names |= set(vars(base))

        try:
            source = textwrap.dedent(inspect.getsource(base))
            names |= assigned_attributes(ast.parse(source))
        except (OSError, TypeError, SyntaxError):
            continue

    return {name for name in names if not _is_dunder(name)}


def clashes_for(cls, class_node):
    """Nombres que nuestra clase define y que ya existen en sus clases base."""

    ours = assigned_attributes(class_node) | defined_names(class_node)

    return {name for name in ours if name in inherited_names(cls) and not _is_dunder(name)}


def has_widget_base(class_node):
    """¿Hereda de un widget (ctk.CTkFrame, tk.Toplevel...)?"""

    for base in class_node.bases:
        if (
            isinstance(base, ast.Attribute)
            and isinstance(base.value, ast.Name)
            and base.value.id in ("ctk", "tk", "customtkinter", "tkinter")
        ):
            return True

    return False


@unittest.skipIf(customtkinter is None, "customtkinter no está instalado")
class UiClassesDoNotShadowTheLibraryTests(unittest.TestCase):

    def test_no_ui_widget_overwrites_an_inherited_name(self):
        problems = []
        checked = 0

        for path in sorted((ROOT / "ui").rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            module_name = ".".join(path.relative_to(ROOT).with_suffix("").parts)

            for node in tree.body:
                if not (isinstance(node, ast.ClassDef) and has_widget_base(node)):
                    continue

                cls = getattr(importlib.import_module(module_name), node.name)
                checked += 1
                clashes = clashes_for(cls, node)

                if clashes:
                    problems.append(f"{module_name}.{node.name}: {sorted(clashes)}")

        self.assertGreater(checked, 5, "no se ha encontrado ninguna clase de interfaz")
        self.assertEqual(
            problems, [],
            "Estas clases usan un nombre que ya usa su clase base; "
            "renombra el atributo o el método:\n  " + "\n  ".join(problems))
        
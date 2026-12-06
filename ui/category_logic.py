"""Lógica de presentación de las categorías (sin Tkinter, se puede probar)."""

TYPE_TABS = {"Gastos": "expense", "Ingresos": "income"}

_TYPE_PLURAL = {"expense": "gastos", "income": "ingresos"}


def _count(number, singular, plural):
    return f"{number} {singular if number == 1 else plural}"


def usage_text(transactions, budgets):
    """Resumen corto para la lista: '12 movimientos · 2 presupuestos'."""

    parts = []

    if transactions:
        parts.append(_count(transactions, "movimiento", "movimientos"))

    if budgets:
        parts.append(_count(budgets, "presupuesto", "presupuestos"))

    return " · ".join(parts) if parts else "Sin uso"


def usage_sentence(transactions, budgets):
    """Para frases: '12 movimientos y 2 presupuestos' ('' si no hay nada)."""

    parts = []

    if transactions:
        parts.append(_count(transactions, "movimiento", "movimientos"))

    if budgets:
        parts.append(_count(budgets, "presupuesto", "presupuestos"))

    return " y ".join(parts)


def display_name(name, icon=""):
    """Nombre con su icono delante, si lo tiene."""

    icon = (icon or "").strip()

    return f"{icon}  {name}" if icon else name


def visible_categories(categories, show_archived):
    return [c for c in categories if c["active"] or show_archived]


def counts_text(categories):
    """'8 categorías activas · 2 archivadas'."""

    active = sum(1 for c in categories if c["active"])
    archived = len(categories) - active

    text = _count(active, "categoría activa", "categorías activas")

    if archived:
        text += " · " + _count(archived, "archivada", "archivadas")

    return text


def empty_message(transaction_type, has_archived):
    """Estado vacío de la lista: (título, mensaje, texto del botón)."""

    kind = _TYPE_PLURAL[transaction_type]

    if has_archived:
        return (
            f"No hay categorías activas de {kind}",
            "Activa «Mostrar archivadas» para verlas y restaurarlas, "
            "o crea una nueva.",
            "Nueva categoría",
        )

    return (
        f"Todavía no hay categorías de {kind}",
        "Crea la primera para organizar tus movimientos.",
        "Nueva categoría",
    )


def rename_warning(old_name, new_name, transactions, budgets):
    """Aviso antes de renombrar, o None si no hace falta."""

    if new_name == old_name or not (transactions or budgets):
        return None

    return (
        f"Al renombrar «{old_name}» como «{new_name}» se actualizarán "
        f"{usage_sentence(transactions, budgets)} que la usan.\n\n"
        "¿Quieres continuar?"
    )


def archive_message(name):
    return (
        f"«{name}» dejará de aparecer al registrar movimientos y "
        "presupuestos. Sus movimientos actuales se conservan y podrás "
        "restaurarla cuando quieras.\n\n¿Quieres archivarla?"
    )


def delete_message(name):
    return f"¿Quieres eliminar la categoría «{name}»? No se puede deshacer."


def merge_targets(categories, source):
    """Categorías a las que se puede fusionar `source`: mismo tipo, activas
    y distintas de ella."""

    return [
        c for c in categories
        if c["id"] != source["id"]
        and c["type"] == source["type"]
        and c["active"]
    ]


def merge_preview(source, target_name, transactions, budgets):
    """Qué va a pasar al fusionar (texto del diálogo)."""

    if not target_name:
        return "Elige la categoría que se quedará con todo."

    sentence = usage_sentence(transactions, budgets)

    if sentence:
        text = f"Se pasarán {sentence} de «{source}» a «{target_name}». "
    else:
        text = f"«{source}» no tiene movimientos ni presupuestos. "

    if budgets:
        text += (
            f"Si «{target_name}» ya tiene presupuesto el mismo mes, "
            "los importes se sumarán. "
        )

    return text + f"«{source}» dejará de existir."


def merge_summary(source_name, result):
    """Mensaje final tras fusionar (`result` viene de merge_categories)."""

    lines = [f"«{source_name}» se ha fusionado en «{result['target']}»."]

    if result["transactions"]:
        lines.append(f"Movimientos reasignados: {result['transactions']}.")

    if result["budgets_moved"]:
        lines.append(f"Presupuestos movidos: {result['budgets_moved']}.")

    if result["budgets_summed"]:
        lines.append(
            f"Presupuestos sumados a los existentes: {result['budgets_summed']}."
        )

    return "\n".join(lines)
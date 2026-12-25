"""Texto del aviso que se muestra al abrir la aplicación (sin Tkinter)."""

TITLE = "Movimientos recurrentes"
MAX_DETAIL_LINES = 6
MAX_ERROR_LINES = 3


def _plural(count, singular, plural):
    return singular if count == 1 else plural


def startup_message(summary):
    """Resumen de la generación automática -> (título, texto, nivel) o None.

    El nivel es 'info', o 'warning' si hubo algún error. Devuelve None cuando
    no hay nada que contar (el caso normal: no debe molestarse al usuario).
    """

    created = summary.get("created", 0)
    skipped = summary.get("skipped", 0)
    errors = summary.get("errors", [])
    details = summary.get("details", [])

    if not (created or skipped or errors):
        return None

    lines = []

    if created:
        lines.append(
            "Se ha creado 1 movimiento recurrente."
            if created == 1
            else f"Se han creado {created} movimientos recurrentes."
        )

        for label, count in details[:MAX_DETAIL_LINES]:
            lines.append(f"  • {label}" + (f" (×{count})" if count > 1 else ""))

        if len(details) > MAX_DETAIL_LINES:
            lines.append(f"  • y {len(details) - MAX_DETAIL_LINES} más")

    if skipped:
        lines.append(
            f"Se {_plural(skipped, 'ha omitido', 'han omitido')} {skipped} "
            f"{_plural(skipped, 'repetición antigua', 'repeticiones antiguas')} "
            "para no llenar el historial."
        )

    if errors:
        lines.append("Hubo problemas con algunos movimientos recurrentes:")

        for error in errors[:MAX_ERROR_LINES]:
            lines.append(f"  • {error}")

        if len(errors) > MAX_ERROR_LINES:
            lines.append(f"  • y {len(errors) - MAX_ERROR_LINES} más")

    return TITLE, "\n".join(lines), "warning" if errors else "info"
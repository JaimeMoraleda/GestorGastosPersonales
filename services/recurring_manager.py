"""Movimientos recurrentes: reglas (alquiler, nómina, suscripciones...) que
generan movimientos automáticamente.

Principios:
  * Una repetición genera como máximo un movimiento, pase lo que pase
    (reabrir la aplicación, editar o borrar el movimiento generado).
  * Crear, editar o reanudar una regla NO rellena el pasado: solo afecta a
    las fechas de hoy en adelante.
  * Si la aplicación estuvo cerrada, al abrirla se generan las repeticiones
    que tocaban, con un tope (MAX_CATCHUP) para no crear cientos de golpe.
"""

from datetime import date, timedelta

from database import recurring_db
from services.category_manager import ensure_category, find_category
from services.validators import (
    clean_category,
    clean_description,
    parse_amount,
    parse_date,
    parse_id,
    parse_transaction_type,
)
from utils.date_utils import FREQUENCIES, occurrences
from utils.money_utils import from_cents, to_cents

MAX_CATCHUP = 24
UPCOMING_DAYS = 30

FREQUENCY_LABELS = {
    "weekly": "Semanal",
    "monthly": "Mensual",
    "yearly": "Anual",
}


# ----------------------------------------------------------------- validación

def parse_frequency(value):
    """Acepta 'monthly' o 'Mensual'."""

    by_label = {label: key for key, label in FREQUENCY_LABELS.items()}

    if value in FREQUENCIES:
        return value

    if value in by_label:
        return by_label[value]

    raise ValueError("La frecuencia debe ser semanal, mensual o anual.")


def _validate(transaction_type, category, description, amount, frequency,
              start_date, end_date):
    """Valida y normaliza los datos de una regla."""

    kind = parse_transaction_type(transaction_type)
    cents = to_cents(parse_amount(amount, "El importe"))
    frequency = parse_frequency(frequency)
    description = clean_description(description)
    start = parse_date(start_date)

    end = None

    if end_date not in (None, ""):
        end = parse_date(end_date)

        if end < start:
            raise ValueError(
                "La fecha final no puede ser anterior a la fecha de inicio."
            )

    category = clean_category(category)

    # La categoría se crea (o se restaura) si todavía no existe
    category_id = ensure_category(category, kind)
    category = find_category(category_id)["name"]

    return kind, category, description, cents, frequency, start, end


def _day(iso):
    return date.fromisoformat(iso) if iso else None


def _past_dates(frequency, start, end, today):
    """Fechas programadas anteriores a `today` (se omiten al crear/editar)."""

    if today <= _day(start):
        return []

    return [
        d.isoformat() for d in occurrences(
            _day(start), frequency, today - timedelta(days=1), _day(end)
        )
    ]


def _to_dict(row, next_date=None):
    rule_id, kind, category, description, cents, frequency, start, end, active = row

    return {
        "id": rule_id,
        "type": kind,
        "category": category,
        "description": description,
        "amount": from_cents(cents),
        "frequency": frequency,
        "frequency_label": FREQUENCY_LABELS[frequency],
        "start_date": start,
        "end_date": end,
        "active": bool(active),
        "next_date": next_date,
    }


def _require(rule_id):
    row = recurring_db.get_rule(parse_id(rule_id, "El identificador de la regla"))

    if row is None:
        raise ValueError("El movimiento recurrente ya no existe.")

    return row


# ------------------------------------------------------------------- consulta

def _next_date(row, today):
    """Próxima repetición pendiente (hoy o posterior)."""

    _, _, _, _, _, frequency, start, end, active = row

    if not active:
        return None

    found = occurrences(
        _day(start), frequency, today + timedelta(days=366 * 2),
        _day(end), after=today - timedelta(days=1),
    )

    return found[0].isoformat() if found else None


def list_rules(today=None):
    """Todas las reglas, con la fecha de su próxima repetición."""

    today = today or date.today()

    return [
        _to_dict(row, _next_date(row, today))
        for row in recurring_db.get_rules()
    ]


def find_rule(rule_id, today=None):
    today = today or date.today()
    row = recurring_db.get_rule(rule_id)

    return _to_dict(row, _next_date(row, today)) if row else None


def get_upcoming(days=UPCOMING_DAYS, today=None):
    """Repeticiones de los próximos `days` días (sin contar hoy: lo de hoy
    ya es un movimiento real). Ordenadas por fecha."""

    today = today or date.today()
    limit = today + timedelta(days=days)

    upcoming = []

    for row in recurring_db.get_rules(include_inactive=False):
        _, _, _, _, _, frequency, start, end, _ = row

        for scheduled in occurrences(
            _day(start), frequency, limit, _day(end), after=today
        ):
            item = _to_dict(row)
            item["date"] = scheduled.isoformat()
            upcoming.append(item)

    upcoming.sort(key=lambda item: (item["date"], item["description"].casefold()))

    return upcoming


# ------------------------------------------------------------------- cambios

def create_rule(transaction_type, category, description, amount, frequency,
                start_date, end_date=None, today=None):
    """Crea una regla y devuelve su ID. No genera movimientos del pasado."""

    today = today or date.today()

    kind, category, description, cents, frequency, start, end = _validate(
        transaction_type, category, description, amount, frequency,
        start_date, end_date,
    )

    return recurring_db.insert_rule(
        kind, category, description, cents, frequency, start, end,
        skipped_dates=_past_dates(frequency, start, end, today),
    )


def edit_rule(rule_id, transaction_type, category, description, amount,
              frequency, start_date, end_date=None, today=None):
    """Modifica una regla. Los cambios afectan solo a las repeticiones
    futuras: lo ya generado no se toca, y si cambia el calendario no se
    generan repeticiones del pasado."""

    today = today or date.today()
    old = _require(rule_id)

    kind, category, description, cents, frequency, start, end = _validate(
        transaction_type, category, description, amount, frequency,
        start_date, end_date,
    )

    schedule_changed = (frequency, start) != (old[5], old[6])

    skipped = _past_dates(frequency, start, end, today) if schedule_changed else []

    if not recurring_db.update_rule(
        old[0], kind, category, description, cents, frequency, start, end,
        skipped_dates=skipped,
    ):
        raise ValueError("El movimiento recurrente ya no existe.")


def pause_rule(rule_id):
    recurring_db.set_active(_require(rule_id)[0], False)


def resume_rule(rule_id, today=None):
    """Reanuda una regla. El periodo en pausa no se rellena."""

    today = today or date.today()
    row = _require(rule_id)
    _, _, _, _, _, frequency, start, end, _ = row

    recurring_db.set_active(
        row[0], True, skipped_dates=_past_dates(frequency, start, end, today)
    )


def delete_rule(rule_id):
    """Elimina la regla. Los movimientos que ya generó se conservan."""

    if not recurring_db.delete_rule(_require(rule_id)[0]):
        raise ValueError("El movimiento recurrente ya no existe.")


# ----------------------------------------------------------------- generación

def generate_due_transactions(today=None):
    """Crea los movimientos de las repeticiones que ya tocan.

    Seguro de llamar muchas veces (por ejemplo, en cada arranque): una
    repetición ya tratada nunca vuelve a generarse. Devuelve
    {"created": n, "skipped": n, "rules": n,
     "details": [(nombre de la regla, movimientos creados)],
     "errors": [mensajes]}.
    """

    today = today or date.today()
    summary = {
        "created": 0, "skipped": 0, "rules": 0, "details": [], "errors": [],
    }

    for row in recurring_db.get_rules(include_inactive=False):
        rule_id, _, _, _, _, frequency, start, end, _ = row

        try:
            recorded = recurring_db.get_recorded_dates(rule_id)
            last = max((_day(d) for d in recorded), default=None)

            pending = [
                d for d in occurrences(
                    _day(start), frequency, today, _day(end), after=last
                )
                if d.isoformat() not in recorded
            ]

            if not pending:
                continue

            summary["rules"] += 1

            if len(pending) > MAX_CATCHUP:
                old = pending[:-MAX_CATCHUP]
                pending = pending[-MAX_CATCHUP:]
                recurring_db.record_skipped(rule_id, [d.isoformat() for d in old])
                summary["skipped"] += len(old)

            created_here = 0

            for scheduled in pending:
                if recurring_db.generate(rule_id, scheduled.isoformat()) is not None:
                    summary["created"] += 1
                    created_here += 1

            if created_here:
                # nombre = descripción de la regla (o su categoría si no tiene)
                summary["details"].append((row[3] or row[2], created_here))

        except Exception as error:   # una regla con problemas no bloquea las demás
            summary["errors"].append(f"Regla {rule_id}: {error}")

    return summary

def safe_generate_due_transactions(today=None):
    """Como `generate_due_transactions`, pero nunca lanza una excepción:
    un problema aquí no puede impedir que la aplicación arranque. El error
    se devuelve dentro del resumen."""

    try:
        return generate_due_transactions(today)

    except Exception as error:
        return {
            "created": 0, "skipped": 0, "rules": 0, "details": [],
            "errors": [f"No se han podido generar los movimientos recurrentes: {error}"],
        }
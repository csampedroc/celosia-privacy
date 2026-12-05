import locale
import os

from celosia.models import Lang

MESSAGES: dict[str, dict[Lang, str]] = {
    "status": {Lang.ES: "Estado", Lang.EN: "Status"},
    "check": {Lang.ES: "Comprobación", Lang.EN: "Check"},
    "details": {Lang.ES: "Detalles", Lang.EN: "Details"},
    "how_to_fix": {Lang.ES: "Cómo corregirlo", Lang.EN: "How to fix"},
    "reason": {Lang.ES: "Motivo", Lang.EN: "Reason"},
    "needs_admin": {
        Lang.ES: "Se necesitan permisos de administrador para comprobarlo.",
        Lang.EN: "Administrator rights are needed to check this.",
    },
    "not_applicable": {Lang.ES: "No aplica en este sistema.", Lang.EN: "Not applicable here."},
    "summary": {
        Lang.ES: "{ok} de {total} bien, {review} por revisar",
        Lang.EN: "{ok} of {total} OK, {review} to review",
    },
}


def message(key: str, lang: Lang) -> str:
    return MESSAGES[key][lang]


def _system_locale() -> str:
    for variable in ("LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(variable):
            return os.environ[variable]
    return locale.getlocale()[0] or ""


def detect_lang() -> Lang:
    name = _system_locale().lower()
    return Lang.ES if name.startswith(("es", "spanish")) else Lang.EN

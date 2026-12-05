import locale
import os

from celosia.models import Lang, Reason

MESSAGES: dict[str, dict[Lang, str]] = {
    "status": {Lang.ES: "Estado", Lang.EN: "Status"},
    "check": {Lang.ES: "Comprobación", Lang.EN: "Check"},
    "details": {Lang.ES: "Detalles", Lang.EN: "Details"},
    "how_to_fix": {Lang.ES: "Cómo corregirlo", Lang.EN: "How to fix"},
    "reason": {Lang.ES: "Motivo", Lang.EN: "Reason"},
    "not_applicable": {Lang.ES: "No aplica en este sistema.", Lang.EN: "Not applicable here."},
    "summary": {
        Lang.ES: "{ok} de {total} bien, {review} por revisar",
        Lang.EN: "{ok} of {total} OK, {review} to review",
    },
}


REASONS: dict[Reason, dict[Lang, str]] = {
    Reason.COMMAND_NOT_FOUND: {
        Lang.ES: "Falta un programa del sistema necesario para comprobarlo.",
        Lang.EN: "A system program needed for this check is missing.",
    },
    Reason.COMMAND_TIMED_OUT: {
        Lang.ES: "El sistema tardó demasiado en responder.",
        Lang.EN: "The system took too long to answer.",
    },
    Reason.NEEDS_ADMIN: {
        Lang.ES: "Se necesitan permisos de administrador para comprobarlo.",
        Lang.EN: "Administrator rights are needed to check this.",
    },
    Reason.COLLECTOR_ERROR: {
        Lang.ES: "Hubo un error inesperado al comprobarlo.",
        Lang.EN: "Something unexpected went wrong while checking.",
    },
    Reason.UNEXPECTED_OUTPUT: {
        Lang.ES: "El sistema respondió en un formato que Celosia no reconoce.",
        Lang.EN: "The system answered in a format Celosia does not recognize.",
    },
    Reason.NO_STATE_REPORTED: {
        Lang.ES: "El sistema no informó del estado de este ajuste.",
        Lang.EN: "The system did not report the state of this setting.",
    },
    Reason.ROOT_NOT_ON_BLOCK_DEVICE: {
        Lang.ES: "El sistema no está instalado en un disco que Celosia pueda revisar.",
        Lang.EN: "The system is not installed on a disk Celosia can inspect.",
    },
    Reason.UNSUPPORTED_DESKTOP: {
        Lang.ES: "Celosia todavía no sabe revisar este escritorio (solo GNOME y KDE).",
        Lang.EN: "Celosia cannot check this desktop yet (only GNOME and KDE).",
    },
    Reason.NO_LOCK_SETTING_FOUND: {
        Lang.ES: "No hay bloqueo por inactividad configurado; la suspensión podría bloquear igual.",
        Lang.EN: "No inactivity lock is configured; sleep settings might still lock the screen.",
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

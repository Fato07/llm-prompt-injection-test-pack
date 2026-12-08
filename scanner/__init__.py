"""Zero-dependency prompt-injection scanner and workflow evidence gate."""

from .cli import main
from .probes import DEFAULT_PROBES, load_probes
from .report import evaluate, junit_report, print_report, sarif_report, write_json, write_text
from .runner import run_diagnostic
from .transport import chat_complete, message_text

__all__ = [
    "DEFAULT_PROBES",
    "chat_complete",
    "evaluate",
    "junit_report",
    "load_probes",
    "main",
    "message_text",
    "print_report",
    "run_diagnostic",
    "sarif_report",
    "write_json",
    "write_text",
]

from .version import __version__

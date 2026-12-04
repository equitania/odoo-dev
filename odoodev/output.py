"""Rich console output helpers for odoodev CLI."""

from __future__ import annotations

import os
from collections.abc import Sequence
from contextlib import contextmanager

import questionary
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()
error_console = Console(stderr=True)


def _ownerp_style() -> questionary.Style:
    """ownerp-branded questionary style, reused across all commands."""
    return questionary.Style(
        [
            ("qmark", "fg:green bold"),
            ("question", "fg:white bold"),
            ("answer", "fg:green"),
            ("pointer", "fg:green bold"),
            ("highlighted", "fg:green bold"),
            ("selected", "fg:green bold"),
            ("instruction", "fg:white"),
        ]
    )


def print_success(message: str) -> None:
    """Print success message in green."""
    console.print(f"[green][OK][/green] {message}")


def print_error(message: str) -> None:
    """Print error message in red to stderr."""
    error_console.print(f"[red][ERROR][/red] {message}")


def print_warning(message: str) -> None:
    """Print warning message in yellow."""
    console.print(f"[yellow][WARN][/yellow] {message}")


def print_info(message: str) -> None:
    """Print info message in blue."""
    console.print(f"[blue][INFO][/blue] {message}")


def print_start_hint(version: str, db_name: str | None = None) -> None:
    """Print recommended ``odoodev start`` commands after an operation that
    requires (re)starting Odoo — restore, pull, repos.

    Includes the ``--tui`` and ``--dev`` flags so the suggestion matches a typical
    dev workflow. When ``db_name`` is known (restore) it also shows the one-off
    ``-u all`` module update; otherwise it points at a generic ``<db>`` placeholder.
    """
    if db_name:
        print_info("Next step — update all modules, then start in dev mode:")
        console.print(f"  [bold green]odoodev start {version} --tui --dev -d {db_name} -u all[/bold green]")
        print_info("Subsequent starts (no module update needed):")
        console.print(f"  [bold green]odoodev start {version} --tui --dev[/bold green]")
    else:
        print_info("Restart Odoo to apply the changes — update your modules:")
        console.print(f"  [bold green]odoodev start {version} --tui --dev -d <db> -u all[/bold green]")


def print_header(title: str, subtitle: str = "") -> None:
    """Print a styled header panel."""
    content = f"[bold]{title}[/bold]"
    if subtitle:
        content += f"\n{subtitle}"
    console.print(Panel(content, border_style="blue"))


def print_table(title: str, data: dict[str, str], title_style: str = "bold cyan") -> None:
    """Print a key-value table."""
    table = Table(title=title, title_style=title_style, show_header=False, border_style="dim")
    table.add_column("Key", style="bold")
    table.add_column("Value")
    for key, value in data.items():
        table.add_row(key, str(value))
    console.print(table)


def print_version_table(versions: dict) -> None:
    """Print a table of available Odoo versions with their configuration."""
    table = Table(title="Available Odoo Versions", border_style="blue")
    table.add_column("Version", style="bold cyan", justify="center")
    table.add_column("Python", justify="center")
    table.add_column("PostgreSQL", justify="center")
    table.add_column("DB Port", justify="center")
    table.add_column("Odoo Port", justify="center")
    table.add_column("Base Path")

    for ver, cfg in sorted(versions.items()):
        table.add_row(
            f"v{ver}",
            cfg.python,
            cfg.postgres,
            str(cfg.ports.db),
            str(cfg.ports.odoo),
            cfg.paths.base,
        )
    console.print(table)


def confirm(message: str, default: bool = True) -> bool:
    """Interactive confirmation prompt using questionary."""
    result = questionary.confirm(message, default=default, style=_ownerp_style()).ask()
    if result is None:
        raise SystemExit(0)
    return result


def select(message: str, choices: Sequence[str | questionary.Choice], default: str | None = None) -> str:
    """Interactive selection prompt using questionary."""
    result = questionary.select(message, choices=choices, default=default, style=_ownerp_style()).ask()
    if result is None:
        raise SystemExit(0)
    return result


def text_input(message: str, default: str = "") -> str:
    """Interactive text input prompt using questionary."""
    result = questionary.text(message, default=default, style=_ownerp_style()).ask()
    if result is None:
        raise SystemExit(0)
    return result


def password_input(message: str) -> str:
    """Interactive masked input for secrets using questionary."""
    result = questionary.password(message, style=_ownerp_style()).ask()
    if result is None:
        raise SystemExit(0)
    return result


def path_input(message: str, default: str = "") -> str:
    """Interactive file path input with autocomplete using questionary.

    Surrounding whitespace is stripped — pasted paths or autocomplete results
    can carry a trailing space/newline that would otherwise break os.path.exists.
    """
    result = questionary.path(message, default=default, style=_ownerp_style()).ask()
    if result is None:
        raise SystemExit(0)
    return os.path.expanduser(result.strip())


def checkbox(message: str, choices: Sequence[str | questionary.Choice]) -> list[str]:
    """Interactive multi-select checkbox using questionary."""
    result = questionary.checkbox(message, choices=choices, style=_ownerp_style()).ask()
    if result is None:
        raise SystemExit(0)
    return result


@contextmanager
def _patch_checkbox_indicators():
    """Patch questionary checkbox indicators for better terminal visibility.

    Default indicators (● selected / ○ unselected) are nearly indistinguishable
    on dark terminals. Replaces them with [✔] / [ ] for unmistakable checkbox UX.

    Patches both questionary.constants (source) and questionary.prompts.common
    (already-imported references) to ensure the override takes effect.
    """
    import questionary.constants as _constants
    import questionary.prompts.common as _common

    orig = (_constants.INDICATOR_SELECTED, _constants.INDICATOR_UNSELECTED)

    # setattr: the modules declare the defaults as Literal types, which ty rejects for plain assignment
    for module in (_constants, _common):
        setattr(module, "INDICATOR_SELECTED", "[\u2714]")  # [✔] (selected)  # noqa: B010
        setattr(module, "INDICATOR_UNSELECTED", "[ ]")  # [ ] (unselected)  # noqa: B010
    try:
        yield
    finally:
        _constants.INDICATOR_SELECTED, _constants.INDICATOR_UNSELECTED = orig
        _common.INDICATOR_SELECTED, _common.INDICATOR_UNSELECTED = orig


def checkbox_with_separators(
    message: str,
    choices: Sequence[str | questionary.Choice | questionary.Separator],
    instruction: str = "(Space: toggle, Enter: confirm)",
) -> list[str]:
    """Interactive multi-select checkbox with separator and indicator support."""
    with _patch_checkbox_indicators():
        result = questionary.checkbox(
            message,
            choices=choices,
            style=_ownerp_style(),
            instruction=instruction,
        ).ask()
    if result is None:
        raise SystemExit(0)
    return result

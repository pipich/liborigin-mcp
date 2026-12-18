# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the writer registry: Writer, register, convert, formats, plugins
# **************************************************************************** #
"""Writers: an Origin project → another format. Each writer registers itself here under its format name.

A writer's write(source, target, **options) takes the .opj path (or a parsed OriginFile) and the target path (None:
the .opj path with the writer's first extension) and returns its report, a dict:

    format     the writer's name
    target     the path written
    ...        counts of what was converted (tables, matrices, notes, graphs, ...) and what was skipped
    dropped    the windows left out: [{"window", "kind", "reason"}]

Other packages add writers through the entry-point group "liborigin.writers": each entry point names a Writer.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

# what a writer can carry over from a project (Writer.supports)
CONTENT = ("folders", "tables", "matrices", "notes", "results_log", "graphs", "graphs3d")


@dataclass(frozen=True)
class Writer:
    name: str  # the format name: convert(..., format=name)
    extensions: tuple  # target suffixes, the default first
    description: str
    supports: tuple  # items of CONTENT
    write: Callable  # (source, target, **options) -> report
    options: dict = field(default_factory=dict)  # option name -> description

    def info(self):
        return {
            "format": self.name,
            "extensions": list(self.extensions),
            "description": self.description,
            "supports": list(self.supports),
            "options": dict(self.options),
        }


_WRITERS = {}
_plugins_loaded = False


def register(writer: Writer) -> Writer:
    unknown = set(writer.supports) - set(CONTENT)
    if unknown:
        raise ValueError(f"writer {writer.name}: unknown content {sorted(unknown)}")
    _WRITERS[writer.name] = writer
    return writer


def _load_plugins():
    global _plugins_loaded
    if _plugins_loaded:
        return
    _plugins_loaded = True
    from importlib.metadata import entry_points

    for point in entry_points(group="liborigin.writers"):
        try:
            register(point.load())
        except Exception as error:  # a broken plugin must not break the built-in writers
            import warnings

            warnings.warn(f"liborigin.writers: {point.name}: {error}", stacklevel=2)


def formats() -> list:
    """The registered writers: format, extensions, description, supports, options."""
    _load_plugins()
    return [w.info() for w in _WRITERS.values()]


def writer(name: str) -> Writer:
    _load_plugins()
    if name not in _WRITERS:
        raise ValueError(f"unknown format {name!r}; known: {', '.join(_WRITERS)}")
    return _WRITERS[name]


def format_of(target) -> str:
    """The format a target path's suffix names."""
    _load_plugins()
    suffix = Path(target).suffix.lower()
    for w in _WRITERS.values():
        if suffix in w.extensions:
            return w.name
    raise ValueError(f"no format writes {suffix or 'files without a suffix'}; give the format")


def convert(source, format: "str | None" = None, target: "str | None" = None, **options) -> dict:
    """Convert an Origin project: format by name, else by the target's suffix. Returns the writer's report."""
    if format is None:
        if target is None:
            raise ValueError("convert: give the format or a target path")
        format = format_of(target)
    w = writer(format)
    unknown = set(options) - set(w.options)
    if unknown:
        raise ValueError(f"format {w.name}: unknown options {sorted(unknown)}; known: {sorted(w.options)}")
    report = w.write(source, target, **options)
    return {"format": w.name, **report}

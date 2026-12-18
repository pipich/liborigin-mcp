# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the writer qti: QtiSAS projects (QtiPlot 0.9.8 format)
# **************************************************************************** #
"""The writer "qti": QtiSAS projects (the QtiPlot 0.9.8 text format)."""

from ..base import Writer, register
from .project import opj_to_qti

register(
    Writer(
        name="qti",
        extensions=(".qti",),
        description="QtiSAS project: folders, worksheets, matrices, notes, 2-D and 3-D graphs",
        supports=("folders", "tables", "matrices", "notes", "results_log", "graphs", "graphs3d"),
        write=opj_to_qti,
        options={"results_log": "bool, default true: the Results Log as a note"},
    )
)

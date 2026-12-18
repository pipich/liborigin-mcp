# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the writers: convert(source, format, target), formats()
# **************************************************************************** #
"""Origin project → other formats: convert(source, format, target) with the registered writers (formats())."""

from .base import CONTENT, Writer, convert, format_of, formats, register, writer  # noqa: F401

# the built-in writers register themselves: the order of registration is the order of formats()
# isort: off
from . import qti  # noqa: F401,E402
from . import json  # noqa: F401,E402
from . import xlsx  # noqa: F401,E402
from . import jupyter  # noqa: F401,E402
# isort: on

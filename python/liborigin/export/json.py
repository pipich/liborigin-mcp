"""The writer "json": the project model (model.py) as JSON: {"model": "liborigin", "version", "project"}.

Dates and times are ISO 8601 text, an empty or non-finite cell null. Graphs are not in the model yet: counted in
the report's "skipped".
"""

import dataclasses
import datetime
import json
import math
from pathlib import Path

from ..interpret import read
from ..model import MODEL_VERSION
from .base import Writer, register


def _plain(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def project_dict(project, values=True) -> dict:
    """The model as JSON data; values=False: the cells left out (a column's and a matrix sheet's "count" instead)."""
    data = {f.name: getattr(project, f.name) for f in dataclasses.fields(project) if f.name != "file"}
    data = {k: dataclasses.asdict(v) if dataclasses.is_dataclass(v) else
            [dataclasses.asdict(x) for x in v] if isinstance(v, list) else v for k, v in data.items()}
    if not values:
        for book in data["workbooks"]:
            for sheet in book["sheets"]:
                for c in sheet["columns"]:
                    c["count"] = len(c.pop("values"))
        for matrix in data["matrices"]:
            for sheet in matrix["sheets"]:
                sheet["count"] = len(sheet.pop("values"))
    return _plain(data)


def write(source, target=None, values=True) -> dict:
    project = read(source)
    if target is None:
        if not project.source:
            raise ValueError("json: give the target path when the source is an OriginFile")
        target = str(Path(project.source).with_suffix(".json"))
    document = {"model": "liborigin", "version": MODEL_VERSION, "project": project_dict(project, values)}
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(document, handle, ensure_ascii=False, indent=1)
        handle.write("\n")

    def folders(folder):
        return sum(1 + folders(item) for item in folder.items if not isinstance(item, str))
    return {"target": str(target), "tables": sum(len(b.sheets) for b in project.workbooks),
            "matrices": sum(len(x.sheets) for x in project.matrices), "notes": len(project.notes),
            "folders": folders(project.folder), "functions": len(project.functions),
            "skipped": {"graphs": project.file.graphCount()}, "dropped": []}


register(Writer(
    name="json", extensions=(".json",),
    description="the project model as JSON: folders, worksheets and workbooks, matrices, notes, functions, "
                "Results Log (graphs not yet)",
    supports=("folders", "tables", "matrices", "notes", "results_log"),
    write=write,
    options={"values": "bool, default true: the cell values (false: their count only)"}))

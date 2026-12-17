"""liborigin: liborigin bindings (import liborigin).

Rules:
- n = f.note(i): n.name and n.text (the note's text).
- fn = f.function(i): fn.name, fn.formula (Origin syntax), fn.begin, fn.end (the x range), fn.totalPoints, fn.type (Function.Normal or Function.Polar). f.functionIndex(name) is the index of a function by name, -1 if none.

Example:
    for path in sorted(EXAMPLES.glob('*.opj')):
        f = liborigin.OriginFile(str(path))
        f.parse()
        notes = [f.note(i).name for i in range(f.noteCount())]
        functions = [(f.function(i).name, f.function(i).formula) for i in range(f.functionCount())]
        print(path.name, 'notes', notes, 'functions', functions)
"""
import enum
from typing import Sequence, List

class Note(Window):
    text: str
    def __init__(self, name: str = "") -> None: ...

class Function:
    class FunctionType(enum.Enum):
        Normal = 0
        Polar = 1
    name: str
    type: Function.FunctionType
    formula: str
    begin: float
    end: float
    totalPoints: int
    index: int
    def __init__(self, name: str = "", index: int = 0) -> None: ...

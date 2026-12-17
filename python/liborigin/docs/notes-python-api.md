Use the Python module liborigin (`import liborigin`): liborigin bindings.

Rules:
- n = f.note(i): n.name and n.text (the note's text).
- fn = f.function(i): fn.name, fn.formula (Origin syntax), fn.begin, fn.end (the x range), fn.totalPoints, fn.type (Function.Normal or Function.Polar). f.functionIndex(name) is the index of a function by name, -1 if none.

Example:
```python
for path in sorted(EXAMPLES.glob('*.opj')):
    f = liborigin.OriginFile(str(path))
    f.parse()
    notes = [f.note(i).name for i in range(f.noteCount())]
    functions = [(f.function(i).name, f.function(i).formula) for i in range(f.functionCount())]
    print(path.name, 'notes', notes, 'functions', functions)
```

### liborigin.Note(Window)
- attribute `text: str`
- `liborigin.Note(name: str = "")`

### liborigin.Function
- enum `liborigin.Function.FunctionType`: Normal, Polar
- attribute `name: str`
- attribute `type: Function.FunctionType`
- attribute `formula: str`
- attribute `begin: float`
- attribute `end: float`
- attribute `totalPoints: int`
- attribute `index: int`
- `liborigin.Function(name: str = "", index: int = 0)`

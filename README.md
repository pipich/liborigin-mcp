# liborigin-mcp

Read OriginLab project files (`.opj`) and convert them to other formats. The package contains:

- **`liborigin`**: Python bindings (pybind11) for [liborigin](https://sourceforge.net/projects/liborigin/). It gives
  you spreadsheets, workbooks, matrices, graphs, notes, functions, the project tree and the Results Log.
- **helpers**: Origin text markup to plain text or HTML, palette colours, and date and time values and formats.
- **`opj2qti`**: converts an Origin project into a [QtiSAS](https://www.qtisas.com) project (`.qti`). It converts
  folders, worksheets, matrices, notes, 2-D graphs and 3-D graphs.
- **`liborigin-mcp`**: an MCP server, so AI assistants can read Origin projects. Its tools are fixed and read-only,
  and it runs no code.

liborigin is compiled into the extension, so you don't need any other library.

## Install

```sh
pip install liborigin-mcp
```

You need Python 3.10 or newer. To build from source you also need a C++17 compiler and CMake 3.18 or newer:

```sh
pip install .
```

## Python

```python
import liborigin

f = liborigin.OriginFile("project.opj")
f.parse()
print("Origin", f.version(), "spreadsheets", f.spreadCount(), "graphs", f.graphCount())
for column in f.spread(0).columns:
    print(column.name, column.type.name, column.values()[:5])

liborigin.opj_to_qti("project.opj", "project.qti")
```

The API reference for each topic (project, spreadsheet, matrix, graph, decorations, notes, qtisas) is in
[`python/liborigin/docs/`](python/liborigin/docs). Each topic has a Markdown page and a `.pyi` stub.

## Convert to QtiSAS

```sh
opj2qti project.opj                  # writes project.qti
opj2qti a.opj b.opj -o converted/    # several projects into a folder
```

The command prints what it converted and what it skipped (for example, curves of empty columns), and names each graph
it left out, with the reason (a ternary graph, a virtual matrix, curves QtiSAS cannot draw).

## MCP server

```sh
claude mcp add liborigin -- liborigin-mcp
```

Other MCP clients start the `liborigin-mcp` command over stdio. The server has these tools:

| tool | gives |
|---|---|
| `project_summary` | Origin version, window counts, functions |
| `list_windows` | windows with their folder; filter by table, workbook, matrix, graph or note |
| `read_table` | columns of a table or workbook sheet: names, long names, X/Y/error types, values |
| `read_matrix` | dimensions, coordinates, min/max/mean and the top-left corner of a matrix |
| `graph_info` | layers, axis ranges and scales, plotted columns, legend and labels |
| `read_note` | text of a note, or of the Results Log |
| `convert_to_qti` | writes a `.qti` project |

The API docs are also available as resources (`liborigin://docs/...`).

## Repository

| path | what |
|---|---|
| `cpp/` | [liborigin](https://sourceforge.net/projects/liborigin/) with its history (remote `upstream`, tag `3.0.4`) |
| `bindings/` | the pybind11 bindings, generated from `cpp/`'s headers |
| `python/liborigin/` | the package: helpers, converters, MCP server, API docs |
| `tests/` | pytest; the sample projects are liborigin's (`cpp/tests/examples`) |

liborigin's changes come in with `git fetch upstream && git merge -X subtree=cpp upstream/master`.

## Tests

```sh
pip install .[test]
pytest
```

## License

GPL-3.0-or-later; see [LICENSE](LICENSE). liborigin is GPL-3.0
([cpp/COPYING](cpp/COPYING)). The text markup and palette tables follow
QtiPlot's Origin import (GPL-2.0-or-later).

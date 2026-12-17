# liborigin-mcp

Read OriginLab project files (`.opj`) and convert them to other formats. The package contains:

- **`liborigin`**: Python bindings (pybind11) for [liborigin](https://sourceforge.net/projects/liborigin/). It gives
  you spreadsheets, workbooks, matrices, graphs, notes, functions, the project tree and the Results Log.
- **helpers**: Origin text markup to plain text or HTML, palette colours, and date and time values and formats.
- **converters**: `origin-convert` / `liborigin.convert` write an Origin project in another format:
  [QtiSAS](https://www.qtisas.com) (`.qti`, also `opj2qti`): folders, worksheets, matrices, notes, 2-D and 3-D
  graphs; Excel (`.xlsx`): the data, notes and 2-D graphs as Excel charts; `json`: the project model.
- **`liborigin-mcp`**: an MCP server, so AI assistants can read and convert Origin projects. Its tools are fixed,
  and it runs no code.

liborigin is compiled into the extension, so you don't need any other library.

## Install

The package is not on PyPI yet: build it from the source. You need Python 3.10 or newer, git and a C++17
compiler. CMake 3.18 or newer is used if it is installed; otherwise pip downloads it for the build.

**1. The compiler**

| system | install |
|---|---|
| macOS | `xcode-select --install` (Command Line Tools) |
| Debian, Ubuntu | `sudo apt install g++ python3-venv` |
| Fedora, RHEL | `sudo dnf install gcc-c++ python3-devel` |
| openSUSE | `sudo zypper install gcc-c++ python3-devel` |
| Windows | [Build Tools for Visual Studio](https://visualstudio.microsoft.com/visual-cpp-build-tools/), workload "Desktop development with C++" |

**2. The source and a virtual environment**

```sh
git clone https://iffgit.fz-juelich.de/mcp/liborigin-mcp.git
cd liborigin-mcp
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
```

`cpp/` (liborigin) is part of the repository, so you need no submodules and no other download.

**3. Build and install**

```sh
pip install .
```

pip compiles liborigin and the bindings (about a minute) and installs the package with the commands
`origin-convert`, `opj2qti` and `liborigin-mcp`. Check it with:

```sh
python -c "import liborigin; print(liborigin.formats())"
origin-convert project.opj -o project.qti
```

The Excel writer needs the package XlsxWriter (pure Python): `pip install .[xlsx]`. With `pip install .[test]`
you get pytest and XlsxWriter (see [Tests](#tests)). To install into another environment, for
example one only for the MCP server, run that environment's pip in the source folder:

```sh
python3 -m venv ~/.venvs/liborigin-mcp
~/.venvs/liborigin-mcp/bin/pip install .
claude mcp add liborigin -- ~/.venvs/liborigin-mcp/bin/liborigin-mcp
```

After a `git pull` (or a change of the code), run `pip install .` again: the package is installed as a copy, with
the C++ part compiled into it.

To build a wheel to install on other computers of the same system and Python version: `pip wheel . -w dist`.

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

## Convert

```sh
origin-convert project.opj -f qti           # writes project.qti
origin-convert project.opj -o out.qti       # the format from the suffix
origin-convert project.opj -o out.xlsx      # an Excel workbook
origin-convert a.opj b.opj -f qti -o dir/   # several projects into a folder
opj2qti project.opj                         # the same as -f qti
```

The format `xlsx` writes an Excel workbook (`pip install .[xlsx]`):

- a **Contents** sheet: every window with its folder, kind, label and a link to its sheet; for a graph left out,
  the reason;
- a sheet for each worksheet and workbook sheet: header rows (name with its designation, long name, units,
  comments), then the values (numbers, text, Excel dates and times in the column's format). An Origin formula is
  kept as a note on the column's name, not converted;
- a sheet for each matrix sheet: its values, with the x of each column above and the y of each row to the left;
- a sheet for each note, and for the Results Log;
- a sheet for each 2-D graph, with one Excel chart per layer at the layer's place on the page. The charts cover
  lines, symbols, line + symbols, splines, columns, bars, areas (also stacked), pies and error bars, plus axis
  ranges, log scales, tick steps, ticks, grids, titles and the legend. Text labels become text boxes.

Excel cannot draw the rest, so the converter leaves it out: 3-D graphs of XYZ data and surfaces, ternary graphs,
contours, colour maps, vectors and boxes. Steps become straight lines, and a 3-D waterfall becomes overlaid 2-D
lines. Hidden Origin windows become hidden sheets. Excel's limits (1,048,576 rows, 16,384 columns) cut larger
data, and the report lists what was cut under `truncated`.

The format `json` writes the project model (`liborigin.interpret.read`, `python/liborigin/model.py`): folders,
worksheets and workbooks, matrices, graphs, notes, functions and the Results Log, as every writer reads them.

From Python: `liborigin.convert("project.opj", "qti", "project.qti")`; `liborigin.formats()` lists the formats,
their extensions, what each carries over and its options. A writer is a `liborigin.export.Writer` in the registry
(`python/liborigin/export/`); other packages add one through the entry-point group `liborigin.writers`.

The command prints what it converted and what it skipped (for example, curves of empty columns), and names each graph
it left out, with the reason (a ternary graph, a virtual matrix, curves the format cannot draw).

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
| `list_formats` | the formats `convert` writes and what each carries over |
| `convert` | converts the project into a format; an existing target is replaced only with `overwrite` |
| `convert_to_qti` | writes a `.qti` project |

The API docs are also available as resources (`liborigin://docs/...`).

### Over HTTP

`liborigin-mcp --http [HOST:]PORT [--config FILE]` serves MCP (Streamable HTTP, JSON answers) at `/mcp`, in one of
two modes:

- **local** (the default, `127.0.0.1` only): the same tools as over stdio, with paths of this computer. Requests
  must come from this computer, with a local `Host` and, from a browser, a local `Origin`.

  ```sh
  liborigin-mcp --http 8765
  claude mcp add --transport http liborigin http://127.0.0.1:8765/mcp
  ```

- **internal** (for a network, without tokens): only clients from `allowed_networks`. Projects are read from the
  folders in `roots` or uploaded (`upload_project`, or `POST /upload?name=FILE.opj` with the file as body; the answer
  names it `upload:<id>/<name>`); `list_projects` lists them. `convert` and `convert_to_qti` write nothing on the
  server's disk outside its storage: they answer with a `download` link. Each project is parsed in its own process,
  with time and memory limits.

  ```json
  {"bind": "0.0.0.0:8765", "mode": "internal", "allowed_networks": ["10.0.0.0/8"],
   "roots": ["/data/origin"], "max_upload_mb": 50}
  ```

Settings of the configuration file (JSON):

| setting | default | |
|---|---|---|
| `bind` | `127.0.0.1:8765` | address and port; `--http` overrides it |
| `mode` | local on a loopback address | `local` or `internal`; a non-loopback address needs `internal` |
| `allowed_networks` | | client networks of the internal mode (required), e.g. `["10.0.0.0/8", "192.168.1.0/24"]` |
| `roots` | | folders whose projects the internal mode reads |
| `allowed_origins` | | browser origins allowed besides local ones, e.g. `["https://lab.example.org"]` |
| `max_upload_mb` | 50 | size limit of an upload |
| `parse_timeout` | 60 | seconds a project may take to parse |
| `parse_memory_mb` | 2048 | memory limit of the parsing process |
| `max_parallel` | 4 | projects parsed at the same time |
| `requests_per_minute` | 120 | per client address; more are answered with 429 |
| `storage` | a temporary folder, deleted when the server stops | uploads and converted files |
| `storage_hours` | 1 | how long uploads and converted files are kept |
| `public_url` | | base of download links, when the server is behind a proxy |
| `tls` | | `{"cert": "cert.pem", "key": "key.pem"}` for HTTPS (or use a proxy) |

The server logs every request with the client address on standard error.

## Repository

| path | what |
|---|---|
| `cpp/` | [liborigin](https://sourceforge.net/projects/liborigin/) with its history (remote `upstream`, tag `3.0.4`) |
| `bindings/` | the pybind11 bindings, generated from `cpp/`'s headers |
| `python/liborigin/` | the package: helpers, converters, MCP server, API docs |
| `tests/` | pytest; the sample projects are liborigin's (`cpp/tests/examples`) |

liborigin's changes come in with `git fetch upstream && git merge -X subtree=cpp upstream/master`.

`bindings/_liborigin.cpp` is generated by ai-tools/liborigin-ai (aagenti) and committed, so building needs only
pybind11 and a C++17 compiler. Its first line names the generator's and `cpp/`'s commits. After a change of
`cpp/`'s headers, generate it again (in ai-tools/liborigin-ai):

```sh
LIBORIGIN_SOURCE=../../liborigin-mcp/cpp pixi run build && pixi run export-bindings
```

## Tests

```sh
pip install .[test]
pytest                                   # unit tests; tests/golden: the model of liborigin's sample projects
python tests/corpus/fetch.py             # the public Origin projects of tests/corpus/manifest.json (sha256)
python tests/corpus/check.py             # every writer's report on them, against tests/corpus/expected.json
```

`check.py --list LIST --expected FILE` checks your own projects (paths in LIST) the same way; keep both files in
`tests/corpus/private/`, which git ignores. After an intended change: `--update`, and for the golden files
`LIBORIGIN_GOLDEN=update pytest tests/test_golden.py`. On iffgit, `.gitlab-ci.yml` runs the tests and the corpus
check on Linux.

## License

GPL-3.0-or-later; see [LICENSE](LICENSE). liborigin is GPL-3.0
([cpp/COPYING](cpp/COPYING)). The text markup and palette tables follow
QtiPlot's Origin import (GPL-2.0-or-later).

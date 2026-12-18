# liborigin-mcp

Read OriginLab project files (`.opj`) and convert them to other formats. The package contains:

- **`liborigin`**: Python bindings (pybind11) for [liborigin](https://sourceforge.net/projects/liborigin/). It gives
  you spreadsheets, workbooks, matrices, graphs, notes, functions, the project tree and the Results Log.
- **helpers**: Origin text markup to plain text or HTML, palette colours, and date and time values and formats.
- **converters**: `origin-convert` / `liborigin.convert` write an Origin project in another format:
  [QtiSAS](https://www.qtisas.com) (`.qti`, also `opj2qti`): folders, worksheets, matrices, notes, 2-D and 3-D
  graphs; Excel (`.xlsx`): the data, notes and 2-D graphs as Excel charts; Jupyter (`.ipynb`): the data and
  every graph as matplotlib code; `json`: the project model.
- **`liborigin-mcp`**: an MCP server, so AI assistants can read and convert Origin projects. Its tools are fixed,
  and it runs no code.

liborigin is compiled into the extension, so you don't need any other library.

## Install

### With pip

Ready-built wheels are on [PyPI](https://pypi.org/project/liborigin-mcp/): pip downloads the one for your system
and Python, and compiles nothing. You need Python 3.10 or newer; no compiler, no git.

```sh
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install liborigin-mcp
```

| system | wheels | Python |
|---|---|---|
| Linux x86_64 (glibc 2.28 or newer: Debian 10, Ubuntu 18.10, RHEL 8, Fedora 29 and later) | manylinux_2_28 | 3.10–3.15 |
| macOS 11 or newer, Apple Silicon and Intel | arm64, x86_64 | 3.10–3.15 |
| Windows x64 | win_amd64 | 3.10–3.15 |
| Windows on ARM | win_arm64 | 3.11–3.15 |

On another system (Linux on ARM, Alpine, an older macOS, a newer Python) pip builds the package from its source
archive instead: that needs a compiler and CMake as
[below](https://iffgit.fz-juelich.de/mcp/liborigin-mcp#from-the-source).
`--only-binary liborigin-mcp` makes pip stop with an error rather than build.

The package itself needs no other package. The Excel writer needs XlsxWriter: `pip install "liborigin-mcp[xlsx]"`
installs both.

A version: `pip install liborigin-mcp==0.1.0`; a newer release: `pip install -U liborigin-mcp`. The releases and
their changes: [PyPI's release history](https://pypi.org/project/liborigin-mcp/#history) and
[changelog.md](https://iffgit.fz-juelich.de/mcp/liborigin-mcp/-/blob/master/changelog.md).

For the MCP server alone, an environment of its own:

```sh
python3 -m venv ~/.venvs/liborigin-mcp
~/.venvs/liborigin-mcp/bin/pip install liborigin-mcp
claude mcp add liborigin -- ~/.venvs/liborigin-mcp/bin/liborigin-mcp
```

Check the installation with:

```sh
python -c "import liborigin; print(liborigin.formats())"
origin-convert project.opj -o project.qti
```

### From iffgit's package registry

Each release's tag pipeline also puts its wheels and sdist into iffgit's package registry:

```sh
pip install liborigin-mcp --index-url https://iffgit.fz-juelich.de/api/v4/projects/3367/packages/pypi/simple
```

That registry forwards a package it does not have to PyPI, so XlsxWriter comes from there; a release not uploaded
to iffgit yet also comes from PyPI.

### From the source

For a system without wheels, or to change the code. You need Python 3.10 or newer, git and a C++17 compiler.
CMake 3.18 or newer is used if it is installed; otherwise pip downloads it for the build.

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
`origin-convert`, `opj2qti` and `liborigin-mcp`.

The Excel writer needs the package XlsxWriter (pure Python): `pip install ".[xlsx]"`. The Jupyter writer needs
nothing; running its notebooks needs numpy, pandas and matplotlib. With `pip install ".[test]"` you get pytest,
XlsxWriter, pandas and matplotlib (see [Tests](https://iffgit.fz-juelich.de/mcp/liborigin-mcp#tests)).
To install into another environment, for example one only for the MCP server, run that environment's pip in the
source folder:

```sh
python3 -m venv ~/.venvs/liborigin-mcp
~/.venvs/liborigin-mcp/bin/pip install .
claude mcp add liborigin -- ~/.venvs/liborigin-mcp/bin/liborigin-mcp
```

After a `git pull` (or a change of the code), run `pip install .` again: the package is installed as a copy, with
the C++ part compiled into it.

To build a wheel to install on other computers of the same system and Python version: `pip wheel . -w dist`.

The wheels for every supported Python (3.10–3.15) of one system: `python ci/wheels.py` (macOS, Windows; on Linux
in a manylinux image). It builds them into `dist/` and tests each in a fresh venv; it needs only the standard
library, and fetches uv and the Pythons into `.ci/`.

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
[`python/liborigin/docs/`](https://iffgit.fz-juelich.de/mcp/liborigin-mcp/-/tree/master/python/liborigin/docs).
Each topic has a Markdown page and a `.pyi` stub.

## Convert

```sh
origin-convert project.opj -f qti           # writes project.qti
origin-convert project.opj -o out.qti       # the format from the suffix
origin-convert project.opj -o out.xlsx      # an Excel workbook
origin-convert project.opj -o out.ipynb     # a Jupyter notebook
origin-convert a.opj b.opj -f qti -o dir/   # several projects into a folder
opj2qti project.opj                         # the same as -f qti
```

| format | file | carries over | needs |
|---|---|---|---|
| `qti` | `.qti` | folders, worksheets, matrices, notes, Results Log, 2-D and 3-D graphs | — |
| `xlsx` | `.xlsx` | worksheets, matrices, notes, Results Log, folders (as a contents sheet), 2-D graphs | XlsxWriter: `pip install "liborigin-mcp[xlsx]"` (from the source: `".[xlsx]"`) |
| `jupyter` | `.ipynb` | worksheets, matrices, notes, Results Log, folders (as a contents table), 2-D and 3-D graphs | running it: numpy, pandas, matplotlib |
| `json` | `.json` | the whole project model, data included | — |

### qti: QtiSAS projects

The QtiPlot 0.9.8 text format, which QtiSAS saves and opens (QtiPlot opens it too). It carries over:

- folders, worksheets and workbook sheets, with column designations, long names, units and comments (as the
  column comment), and text, numeric, date and time columns;
- matrices with their x / y coordinates, notes, and the Results Log as a note;
- window labels, and hidden, minimized and maximized windows;
- 2-D graphs: layers at their places; lines, symbols, line + symbols, columns, bars, areas, splines, steps and
  pies, with their colours and line and symbol styles; error bars; a matrix's image or contour plot as a colour
  map; axis ranges, scales, titles, ticks, grids and tick labels from a text column; the legend and text labels;
  3-D waterfalls as QtiSAS waterfalls;
- 3-D graphs: a matrix as a surface, X / Y / Z columns as points, bars or a surface (scattered XYZ data is gridded
  into a hidden matrix `<graph>-grid`).

Limits:

- A QtiSAS 3-D plot draws one dataset: the first curve QtiSAS can draw; the others are skipped. QtiSAS has no 3-D
  vectors, so a 3-D vector plot keeps only its points.
- Left out: ternary graphs (QtiSAS has no ternary axes), function curves and function windows, boxes, 2-D vectors
  and other curve types QtiSAS does not have, and graphs that plot a virtual matrix.
- Column and matrix formulas are not converted (Origin's syntax is not QtiSAS's).
- Window names follow QtiSAS's rule (letters, digits and `-`, unique); the report lists renamed windows.

### xlsx: Excel workbooks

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

Limits:

- Excel cannot draw these, so they are left out: 3-D graphs of XYZ data and surfaces, ternary graphs, contours,
  colour maps (images) of matrices, vectors, boxes and functions.
- Approximated: steps become straight lines; a 3-D waterfall becomes its lines overlaid in one 2-D chart; columns,
  bars and areas use the x values as categories (evenly spaced); an xy curve in a column or area chart becomes a
  line over the same categories; Ln and Log2 axes use base 10 (the same shape, other ticks); reciprocal,
  probability and logit scales are linear.
- Text labels and the legend are plain text (no super- or subscripts, no Greek); a legend's symbols are Excel's.
- Excel's limits (1,048,576 rows, 16,384 columns, 31 characters for a sheet name) cut larger data; the report lists
  what was cut under `truncated`, and renamed sheets under `renamed`.
- Hidden Origin windows become hidden sheets.

### jupyter: Jupyter notebooks

One `.ipynb` file. The project's data is in it (compressed: JSON, zlib, base64), in a cell of its own, hidden in
JupyterLab. The cells, in the order of Origin's project explorer:

- the project's contents (folders, windows, labels);
- the data, and helpers that read it: `table(name)` gives a sheet as a pandas DataFrame (long names, units and
  comments in `.attrs`), `show(name)` the same with Origin's header, `col(name, column)` a column as a numpy array
  (dates as `datetime64`), `matrix(name)` a matrix sheet as `(z, x, y)`. A sheet of a workbook with several is
  named `[Book]Sheet`;
- a cell for each worksheet, workbook sheet and matrix sheet that shows it; Origin's column formulas listed;
- notes and the Results Log as text;
- for each graph, matplotlib code that draws it, plain and editable. 2-D layers are axes at their places on the
  page: lines (with gaps at missing values), symbols, steps, columns, bars (side by side or stacked), areas
  (stacked too), histograms, pies, error bars, a matrix's image or contour, contours of XYZ columns; axis ranges,
  log, reciprocal and logit scales, tick steps and directions, grids, titles, the legend at its place and the text
  labels, with super- and subscripts. 3-D graphs are 3-D axes: points and lines of XYZ columns (in their colour,
  or coloured by z), a matrix as a surface, wireframe or bars, a surface of XYZ columns, and waterfalls with
  their depth.

Limits:

- Left out: ternary graphs, function curves and windows, boxes and vectors (2-D and 3-D), graphs of a virtual
  matrix.
- Approximated: splines are drawn as straight lines; probability axes are linear; Origin's colour maps are
  matplotlib's `jet`; fonts are matplotlib's.
- References in text labels that liborigin does not resolve (`%(...)`, `$(...)`) are left out.
- matplotlib 3.10 or newer cuts 3-D data at the axes' limits, as Origin does; older versions draw it beyond them.
- The data in the notebook makes it about as large as the project's values compressed; a project with very large
  tables makes a large notebook.

### json: the project model

The model every writer reads (`liborigin.interpret.read`, `python/liborigin/model.py`): folders, worksheets and
workbooks, matrices, graphs, notes, functions and the Results Log, with the cell values (option `values=false`:
their count only). It converts nothing, so it keeps what the other formats leave out (formulas, functions,
ternary and 3-D graphs), as far as liborigin reads them.

### Limits of every format

Every writer gets the project from liborigin, so what liborigin does not read is missing in all of them:

- liborigin reads `.opj` files of Origin 3.5 to 2022b. Origin 2018 and newer save `.opju` by default; those files
  are not tested here. Origin (and the free Origin Viewer) can save a project as `.opj`.
- Graphs are converted from what liborigin reads of them; some styling is not in it (themes, fonts other than the
  size, gradient fills, plot details such as drop lines). The result is a close copy, not a pixel copy.
- Not read: the vector columns of a 3-D vector plot (it reads the curve as X / Y / Z points), and, in many files,
  the Z axis range of a 3-D graph (the writers then use the data's range).
- A graph of a virtual matrix names no worksheet data, so no writer can plot it.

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

#### Setting up the internal mode

**1. The server's network.** `allowed_networks` needs the network of the computers that may use the server:

| system | command | example answer → network |
|---|---|---|
| Windows (PowerShell) | `Get-NetIPAddress -AddressFamily IPv4 \| Select IPAddress, PrefixLength` | `192.168.1.23`, `24` → `192.168.1.0/24` |
| Linux | `ip -4 addr` | `inet 192.168.1.23/24` → `192.168.1.0/24` |
| macOS | `ifconfig en0 \| grep "inet "` | `inet 192.168.1.23 netmask 0xffffff00` → `192.168.1.0/24` |

Keep it narrow: everyone inside it can use the server, without a password. Single computers are `/32` addresses,
e.g. `["192.168.1.40/32", "192.168.1.41/32"]`.

**2. The configuration file**, e.g. `server.json`:

```json
{
  "bind": "0.0.0.0:8765",
  "mode": "internal",
  "allowed_networks": ["192.168.1.0/24"],
  "roots": ["C:/OriginProjects"],
  "max_upload_mb": 50
}
```

`roots` are the folders whose projects clients may read (`/data/origin` on Linux and macOS). Windows paths in JSON:
`C:/OriginProjects` or `C:\\OriginProjects`; a single `\` makes the file invalid.

**3. Start the server.** `--config` alone serves at the file's `bind`:

```sh
liborigin-mcp --config server.json
```

Its first line names the address, the folders and the storage, e.g. `liborigin-mcp: internal MCP server at
http://0.0.0.0:8765/mcp, projects under [...]`. It runs until Ctrl+C. With the default `storage` (a temporary
folder) the uploads and converted files are deleted then; in a `storage` of your own, after `storage_hours`.

**4. The firewall** must let the port in:

| system | |
|---|---|
| Windows | allow Python for "Private networks" when Windows asks, or (as administrator) `New-NetFirewallRule -DisplayName liborigin-mcp -Direction Inbound -Protocol TCP -LocalPort 8765 -Action Allow -Profile Private` |
| Linux (ufw) | `sudo ufw allow from 192.168.1.0/24 to any port 8765 proto tcp` |
| Linux (firewalld) | `sudo firewall-cmd --permanent --add-port=8765/tcp && sudo firewall-cmd --reload` |
| macOS | allow incoming connections for Python when macOS asks |

**5. The clients** register the server by its address (step 1):

```sh
claude mcp add --transport http liborigin http://192.168.1.23:8765/mcp
```

`list_projects` shows the projects of `roots`; a client's own file goes up with `upload_project` (or
`POST /upload?name=FILE.opj`). Paths of a client's disk mean nothing to the server, and `convert` answers with a
download link instead of a file. A client outside `allowed_networks` gets 403.

For HTTPS, set `tls` or put the server behind a proxy (then `public_url` for the download links).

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
pybind11 and a C++17 compiler. The first line after its file header names the generator's and `cpp/`'s commits.
After a change of `cpp/`'s headers, generate it again (in ai-tools/liborigin-ai), then put the header back:

```sh
LIBORIGIN_SOURCE=../../liborigin-mcp/cpp pixi run build && pixi run export-bindings
python ci/headers.py --fix          # in liborigin-mcp
```

## Tests

```sh
pip install ".[test]"
pytest                                   # unit tests; tests/golden: the model of liborigin's sample projects
python tests/corpus/fetch.py             # the public Origin projects of tests/corpus/manifest.json (sha256)
python tests/corpus/check.py             # every writer's report on them, against tests/corpus/expected.json
```

`check.py --list LIST --expected FILE` checks your own projects (paths in LIST) the same way; keep both files in
`tests/corpus/private/`, which git ignores. After an intended change: `--update`, and for the golden files
`LIBORIGIN_GOLDEN=update pytest tests/test_golden.py`.

## CI and releases

`.gitlab-ci.yml` follows QtiSAS's logic:

- every push: the checks of stage `.pre` (the corpus check, ruff: lint and format of the Python code, the file
  headers; skipped with `.pre=skip` in the commit description), the tests, and the wheels with `ci/wheels.py`: Linux
  x86_64 (manylinux_2_28, and the sdist), macOS arm64 and x86_64 (macOS 11 and later), Windows x64 and arm64
  (arm64: Python 3.11–3.15); job artifacts, kept 30 days;
- master: if the first line of `changelog.md` (`# v0.1.0`) is not a tag yet, the job `tag` creates it (CI variable
  `TAGGING`, `user:token` with write access); `sync` mirrors to GitHub when `GITHUB_TOKEN` and `GITHUB_MIRROR` are
  set;
- a tag `v…`: the wheels and the sdist go to iffgit's package registry (`upload`), and a GitLab release with this
  version's section of `changelog.md` (`release`).

Every file of liborigin-mcp's own (Python, CMake, the bindings; not `cpp/`) starts with a header as QtiSAS's: the
project, the license, the authors with the year of their first commit (from git) and a description. The job
`headers` (`.pre`) checks them; `python ci/headers.py --fix` writes them (a new file's description: the first line
of its docstring; edit it to a short one).

Before a push, the same ruff checks locally (ruff 0.17.8, as in CI: another version may format differently; the
rules are `[tool.ruff]` in `pyproject.toml`):

```sh
pip install ruff==0.17.8
ruff check --fix . && ruff format .
```

The package's version is the first line of `changelog.md`; a release is a new section at its top. Installing a
release: [With pip](https://iffgit.fz-juelich.de/mcp/liborigin-mcp#with-pip).

## License

GPL-3.0-or-later; see [LICENSE](https://iffgit.fz-juelich.de/mcp/liborigin-mcp/-/blob/master/LICENSE).
liborigin is GPL-3.0 ([cpp/COPYING](https://iffgit.fz-juelich.de/mcp/liborigin-mcp/-/blob/master/cpp/COPYING)).
The text markup and palette tables follow QtiPlot's Origin import (GPL-2.0-or-later). The module contains
[pybind11](https://github.com/pybind/pybind11) (BSD-3-Clause,
[bindings/LICENSE-pybind11](https://iffgit.fz-juelich.de/mcp/liborigin-mcp/-/blob/master/bindings/LICENSE-pybind11)).

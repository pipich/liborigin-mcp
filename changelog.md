# v0.1.0

  * Python package of liborigin 3.0.4 (pybind11): liborigin's classes,
    a project model (folders, workbooks, matrices, notes, graphs) and
    helpers; wheels for Linux, macOS and Windows

  * Converters (origin-convert, opj2qti): QtiSAS/QtiPlot projects (.qti,
    0.9.8 format), Excel workbooks with charts (.xlsx), Jupyter notebooks
    with matplotlib graphs (.ipynb), JSON; more through the
    liborigin.writers entry point

  * MCP server (liborigin-mcp): over stdio, or over HTTP, local or
    internal (networks, folders, uploads)

  * Origin's missing values (--) in Text & Numeric columns as empty cells

  * Tests: golden model files, public corpus of Origin projects checked
    in CI

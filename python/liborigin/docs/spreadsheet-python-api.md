Use the Python module liborigin (`import liborigin`): liborigin bindings.

Rules:
- sheet = f.spread(i): sheet.name, sheet.columns (a list of SpreadColumn), sheet.maxRows. A workbook f.excel(i) has sheets: book.sheets[k] is a SpreadSheet with its own columns.
- column.values() is the column as a Python list: float for a number, str for text, None for an empty cell. Strip the empty cells before arithmetic: [v for v in column.values() if v is not None].
- column.numRows and sheet.maxRows are the rows Origin allocated, not the rows with data: count the data from values().
- column.name is the short name ('A', 'B'), column.comment the comment, column.type its designation: liborigin.SpreadColumn.X, Y, Z, XErr, YErr, Label or NONE. column.dataset_name is '<Sheet>_<Column>', the name graph curves use.
- column.data is the raw list of Variant cells: cell.type is liborigin.Variant.V_DOUBLE or V_STRING, cell.value() the float or str. values() is simpler.
- column.valueType is a liborigin.ValueType (Numeric, Text, TextNumeric, Time, Date, ...); numericDisplayType, decimalPlaces and significantDigits are the display format.
- liborigin.ONAN is the raw number Origin stores for an empty cell; values() already turns it into None.
- For numpy: numpy.array([v if v is not None else numpy.nan for v in column.values()], dtype=float).
- Date and Time columns (column.valueType liborigin.ValueType.Date / Time) hold numbers: column.datetimes() converts the cells to datetime / time (None stays None); liborigin.origin_datetime(v) and origin_time(v) convert one value (Origin's date value is the Julian day number minus 0.5).
- liborigin.qt_datetime_format(column) is a Date / Time / Month / Day column's display format as a Qt format string ('dd.MM.yyyy HH:mm'); '' for numeric and text columns.

Example:
```python
f = liborigin.OriginFile(str(EXAMPLES / 'data+graph-7.0.opj'))
f.parse()
sheet = f.spread(0)
for column in sheet.columns:
    data = [v for v in column.values() if v is not None]
    print(sheet.name, column.name, column.type.name, len(data), 'rows', 'sum', sum(data))
```

- enum `liborigin.ValueType`: Numeric, Text, Time, Date, Month, Day, ColumnHeading, TickIndexedDataset, TextNumeric, Categorical
- enum `liborigin.NumericFormat`: Decimal, Scientific, Engineering, DecimalWithMarks
- enum `liborigin.TimeFormat`: TIME_HH_MM, TIME_HH, TIME_HH_MM_SS, TIME_HH_MM_SS_ZZ, TIME_HH_AP, TIME_HH_MM_AP, TIME_MM_SS, TIME_MM_SS_ZZ, TIME_HHMM, TIME_HHMMSS, TIME_HH_MM_SS_ZZZ
- enum `liborigin.DateFormat`: DATE_DD_MM_YYYY, DATE_DD_MM_YYYY_HH_MM, DATE_DD_MM_YYYY_HH_MM_SS, DATE_DDMMYYYY, DATE_Y, DATE_MMM_D, DATE_M_D, DATE_D, DATE_DDD, DATE_DAY_LETTER, DATE_YYYY, DATE_YY, DATE_DDMMYYYY_HH_MM, DATE_DDMMYYYY_HH_MM_SS, DATE_YYMMDD, DATE_YYMMDD_HH_MM, DATE_YYMMDD_HH_MM_SS, DATE_YYMMDD_HHMM, DATE_YYMMDD_HHMMSS, DATE_MMM, DATE_MONTH_LETTER, DATE_Q, DATE_M_D_YYYY, DATE_HH_MM_SS_ZZZZ
- enum `liborigin.MonthFormat`: MONTH_MMM, MONTH_MMMM, MONTH_LETTER
- enum `liborigin.DayOfWeekFormat`: DAY_DDD, DAY_DDDD, DAY_LETTER
- enum `liborigin.NumericDisplayType`: DefaultDecimalDigits, DecimalPlaces, SignificantDigits

- `liborigin.qt_datetime_format(column: SpreadColumn) -> str` — The display format of a Date, Time, Month or Day column as a Qt date/time format string (what QDateTime::toString and QtiSAS take, e.g. "dd.MM.yyyy HH:mm"); "" for numeric and text columns.
- `liborigin.origin_datetime(value: float) -> datetime.datetime` — An Origin date value (a Date column's cell: the Julian day number minus 0.5, Origin's default date system) as a datetime; the fraction is the time of day.
- `liborigin.origin_time(value: float) -> datetime.time` — An Origin time value (a Time column's cell: a fraction of a day) as a time of day (whole days dropped).

### liborigin.SpreadSheet(Window)
- attribute `maxRows: int`
- attribute `loose: bool`
- attribute `sheets: int`
- attribute `columns: list[SpreadColumn]`
- `liborigin.SpreadSheet(name: str = "")`

### liborigin.Excel(Window)
- attribute `maxRows: int`
- attribute `loose: bool`
- attribute `sheets: list[SpreadSheet]`
- `liborigin.Excel(name: str = "", label: str = "", maxRows: int = 0, hidden: bool = False, loose: bool = True)`

### liborigin.SpreadColumn
- enum `liborigin.SpreadColumn.ColumnType`: X, Y, Z, XErr, YErr, Label, NONE
- attribute `name: str`
- attribute `dataset_name: str`
- attribute `type: SpreadColumn.ColumnType`
- attribute `valueType: ValueType`
- attribute `valueTypeSpecification: int`
- attribute `significantDigits: int`
- attribute `decimalPlaces: int`
- attribute `numericDisplayType: NumericDisplayType`
- attribute `command: str`
- attribute `comment: str`
- attribute `width: int`
- attribute `index: int`
- attribute `colIndex: int`
- attribute `sheet: int`
- attribute `numRows: int`
- attribute `beginRow: int`
- attribute `endRow: int`
- attribute `data: list[Variant]`
- `liborigin.SpreadColumn(name: str = "", index: int = 0)`
- `values() -> list[float | str | None]` — the cells as a list: float or str, None for an empty cell (liborigin.ONAN, or an empty text cell as newer Origin versions store them); trailing empty cells included (data has the sheet's maxRows entries)
- `datetimes() -> list[datetime.datetime | datetime.time | str | None]` — The cells of a Date column as datetime, of a Time column as time (None for an empty cell); ValueError for

### liborigin.Variant
Variant type with boost-free functions see https://github.com/highperformancecoder/scidavis/commit/7c6e07dfad80dbe190af29ffa8a56c82a8aa9180 see https://www.ojdip.net/2013/10/implementing-a-variant-type-in-cpp/ https://stackoverflow.com/questions/35648390/tagged-union-c https://books.google.de/books?id=PSUNAAAAQBAJ&pg=PA217&lpg=PA217&dq=c%2B%2B+tagged+union+string&source=bl&ots=DqArIieZ8H&sig=k2a6okxxgUuEkLw48hFJChkIG9o&hl=en&sa=X&ved=0ahUKEwjylreR08DUAhWBVRoKHWPSBqE4ChDoAQhUMAg#v=onepage&q=c%2B%2B%20tagged%20union%20string&f=false
- enum `liborigin.Variant.vtype`: V_DOUBLE, V_STRING
- `liborigin.Variant()`
- `liborigin.Variant(d: float)`
- `liborigin.Variant(s: str)`
- `type() -> Variant.vtype`
- `as_double() -> float`
- `as_string() -> str`
- `__lt__(v: Variant) -> bool`
- `value() -> float | str` — the cell's value: a float (type() V_DOUBLE) or a str (V_STRING); an empty cell is the float liborigin.ONAN (-1.23456789e-300)

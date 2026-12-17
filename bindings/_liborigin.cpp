// Python bindings of liborigin (pybind11), generated from the liborigin headers; the parts marked
// in comments are written by hand.
// change the config or an overlay and generate again.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/stl_bind.h>
#include <iterator>

#include <liborigin/OriginObj.h>
#include <liborigin/OriginFile.h>
#include <fstream>
#include <stdexcept>

namespace py = pybind11;

// the library's text: UTF-8 when valid, else cp1252 (its 8-bit text); never raises
[[maybe_unused]] static py::str py_text(const std::string &s)
{
    PyObject *o = PyUnicode_DecodeUTF8(s.data(), (Py_ssize_t)s.size(), nullptr);
    if (!o)
    {
        PyErr_Clear();
        o = PyUnicode_Decode(s.data(), (Py_ssize_t)s.size(), "cp1252", "replace");
    }
    if (!o)
        throw py::error_already_set();
    return py::reinterpret_steal<py::str>(o);
}

// str to the library's text (cp1252; characters it lacks become ?)
[[maybe_unused]] static std::string py_bytes(const py::str &s)
{
    return s.attr("encode")("cp1252", "replace").cast<std::string>();
}

PYBIND11_MAKE_OPAQUE(std::vector<Origin::Variant>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::SpreadColumn>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::SpreadSheet>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::MatrixSheet>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::TextBox>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::Line>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::Figure>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::Bitmap>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::GraphCurve>)
PYBIND11_MAKE_OPAQUE(std::vector<Origin::GraphLayer>)

PYBIND11_MODULE(_liborigin, m)
{
    m.doc() = "liborigin: Python bindings of liborigin (OriginLab OPJ project files)";

    py::class_<Origin::Color> c_Origin_Color(m, "Color");
    py::class_<Origin::Rect> c_Origin_Rect(m, "Rect");
    py::class_<Origin::ColorMapLevel> c_Origin_ColorMapLevel(m, "ColorMapLevel");
    py::class_<Origin::ColorMap> c_Origin_ColorMap(m, "ColorMap");
    py::class_<Origin::Window> c_Origin_Window(m, "Window");
    py::class_<Origin::Variant> c_Origin_Variant(m, "Variant", "Variant type with boost-free functions see https://github.com/highperformancecoder/scidavis/commit/7c6e07dfad80dbe190af29ffa8a56c82a8aa9180 see https://www.ojdip.net/2013/10/implementing-a-variant-type-in-cpp/ https://stackoverflow.com/questions/35648390/tagged-union-c https://books.google.de/books?id=PSUNAAAAQBAJ&pg=PA217&lpg=PA217&dq=c%2B%2B+tagged+union+string&source=bl&ots=DqArIieZ8H&sig=k2a6okxxgUuEkLw48hFJChkIG9o&hl=en&sa=X&ved=0ahUKEwjylreR08DUAhWBVRoKHWPSBqE4ChDoAQhUMAg#v=onepage&q=c%2B%2B%20tagged%20union%20string&f=false");
    py::class_<Origin::SpreadColumn> c_Origin_SpreadColumn(m, "SpreadColumn");
    py::class_<Origin::SpreadSheet, Origin::Window> c_Origin_SpreadSheet(m, "SpreadSheet");
    py::class_<Origin::Excel, Origin::Window> c_Origin_Excel(m, "Excel");
    py::class_<Origin::MatrixSheet> c_Origin_MatrixSheet(m, "MatrixSheet");
    py::class_<Origin::Matrix, Origin::Window> c_Origin_Matrix(m, "Matrix");
    py::class_<Origin::Function> c_Origin_Function(m, "Function");
    py::class_<Origin::TextBox> c_Origin_TextBox(m, "TextBox");
    py::class_<Origin::PieProperties> c_Origin_PieProperties(m, "PieProperties");
    py::class_<Origin::VectorProperties> c_Origin_VectorProperties(m, "VectorProperties");
    py::class_<Origin::TextProperties> c_Origin_TextProperties(m, "TextProperties");
    py::class_<Origin::SurfaceProperties> c_Origin_SurfaceProperties(m, "SurfaceProperties");
    py::class_<Origin::SurfaceProperties::SurfaceColoration> c_Origin_SurfaceProperties_SurfaceColoration(m, "SurfaceColoration");
    py::class_<Origin::PercentileProperties> c_Origin_PercentileProperties(m, "PercentileProperties");
    py::class_<Origin::GraphCurve> c_Origin_GraphCurve(m, "GraphCurve");
    py::class_<Origin::GraphAxisBreak> c_Origin_GraphAxisBreak(m, "GraphAxisBreak");
    py::class_<Origin::GraphGrid> c_Origin_GraphGrid(m, "GraphGrid");
    py::class_<Origin::GraphAxisFormat> c_Origin_GraphAxisFormat(m, "GraphAxisFormat");
    py::class_<Origin::GraphAxisTick> c_Origin_GraphAxisTick(m, "GraphAxisTick");
    py::class_<Origin::GraphAxis> c_Origin_GraphAxis(m, "GraphAxis");
    py::class_<Origin::Figure> c_Origin_Figure(m, "Figure");
    py::class_<Origin::LineVertex> c_Origin_LineVertex(m, "LineVertex");
    py::class_<Origin::Line> c_Origin_Line(m, "Line");
    py::class_<Origin::Bitmap> c_Origin_Bitmap(m, "Bitmap");
    py::class_<Origin::ColorScale> c_Origin_ColorScale(m, "ColorScale");
    py::class_<Origin::GraphLayer> c_Origin_GraphLayer(m, "GraphLayer");
    py::class_<Origin::GraphLayerRange> c_Origin_GraphLayerRange(m, "GraphLayerRange");
    py::class_<Origin::Graph, Origin::Window> c_Origin_Graph(m, "Graph");
    py::class_<Origin::Note, Origin::Window> c_Origin_Note(m, "Note");
    py::class_<Origin::ProjectNode> c_Origin_ProjectNode(m, "ProjectNode");
    py::class_<OriginFile> c_OriginFile(m, "OriginFile");
    py::bind_vector<std::vector<Origin::Variant>>(m, "VariantVector");
    py::bind_vector<std::vector<Origin::SpreadColumn>>(m, "SpreadColumnVector");
    py::bind_vector<std::vector<Origin::SpreadSheet>>(m, "SpreadSheetVector");
    py::bind_vector<std::vector<Origin::MatrixSheet>>(m, "MatrixSheetVector");
    py::bind_vector<std::vector<Origin::TextBox>>(m, "TextBoxVector");
    py::bind_vector<std::vector<Origin::Line>>(m, "LineVector");
    py::bind_vector<std::vector<Origin::Figure>>(m, "FigureVector");
    py::bind_vector<std::vector<Origin::Bitmap>>(m, "BitmapVector");
    py::bind_vector<std::vector<Origin::GraphCurve>>(m, "GraphCurveVector");
    py::bind_vector<std::vector<Origin::GraphLayer>>(m, "GraphLayerVector");

    py::enum_<Origin::ValueType>(m, "ValueType")
        .value("Numeric", Origin::ValueType::Numeric)
        .value("Text", Origin::ValueType::Text)
        .value("Time", Origin::ValueType::Time)
        .value("Date", Origin::ValueType::Date)
        .value("Month", Origin::ValueType::Month)
        .value("Day", Origin::ValueType::Day)
        .value("ColumnHeading", Origin::ValueType::ColumnHeading)
        .value("TickIndexedDataset", Origin::ValueType::TickIndexedDataset)
        .value("TextNumeric", Origin::ValueType::TextNumeric)
        .value("Categorical", Origin::ValueType::Categorical)
        .export_values();
    py::enum_<Origin::NumericFormat>(m, "NumericFormat")
        .value("Decimal", Origin::NumericFormat::Decimal)
        .value("Scientific", Origin::NumericFormat::Scientific)
        .value("Engineering", Origin::NumericFormat::Engineering)
        .value("DecimalWithMarks", Origin::NumericFormat::DecimalWithMarks)
        .export_values();
    py::enum_<Origin::TimeFormat>(m, "TimeFormat")
        .value("TIME_HH_MM", Origin::TimeFormat::TIME_HH_MM)
        .value("TIME_HH", Origin::TimeFormat::TIME_HH)
        .value("TIME_HH_MM_SS", Origin::TimeFormat::TIME_HH_MM_SS)
        .value("TIME_HH_MM_SS_ZZ", Origin::TimeFormat::TIME_HH_MM_SS_ZZ)
        .value("TIME_HH_AP", Origin::TimeFormat::TIME_HH_AP)
        .value("TIME_HH_MM_AP", Origin::TimeFormat::TIME_HH_MM_AP)
        .value("TIME_MM_SS", Origin::TimeFormat::TIME_MM_SS)
        .value("TIME_MM_SS_ZZ", Origin::TimeFormat::TIME_MM_SS_ZZ)
        .value("TIME_HHMM", Origin::TimeFormat::TIME_HHMM)
        .value("TIME_HHMMSS", Origin::TimeFormat::TIME_HHMMSS)
        .value("TIME_HH_MM_SS_ZZZ", Origin::TimeFormat::TIME_HH_MM_SS_ZZZ)
        .export_values();
    py::enum_<Origin::DateFormat>(m, "DateFormat")
        .value("DATE_DD_MM_YYYY", Origin::DateFormat::DATE_DD_MM_YYYY)
        .value("DATE_DD_MM_YYYY_HH_MM", Origin::DateFormat::DATE_DD_MM_YYYY_HH_MM)
        .value("DATE_DD_MM_YYYY_HH_MM_SS", Origin::DateFormat::DATE_DD_MM_YYYY_HH_MM_SS)
        .value("DATE_DDMMYYYY", Origin::DateFormat::DATE_DDMMYYYY)
        .value("DATE_Y", Origin::DateFormat::DATE_Y)
        .value("DATE_MMM_D", Origin::DateFormat::DATE_MMM_D)
        .value("DATE_M_D", Origin::DateFormat::DATE_M_D)
        .value("DATE_D", Origin::DateFormat::DATE_D)
        .value("DATE_DDD", Origin::DateFormat::DATE_DDD)
        .value("DATE_DAY_LETTER", Origin::DateFormat::DATE_DAY_LETTER)
        .value("DATE_YYYY", Origin::DateFormat::DATE_YYYY)
        .value("DATE_YY", Origin::DateFormat::DATE_YY)
        .value("DATE_DDMMYYYY_HH_MM", Origin::DateFormat::DATE_DDMMYYYY_HH_MM)
        .value("DATE_DDMMYYYY_HH_MM_SS", Origin::DateFormat::DATE_DDMMYYYY_HH_MM_SS)
        .value("DATE_YYMMDD", Origin::DateFormat::DATE_YYMMDD)
        .value("DATE_YYMMDD_HH_MM", Origin::DateFormat::DATE_YYMMDD_HH_MM)
        .value("DATE_YYMMDD_HH_MM_SS", Origin::DateFormat::DATE_YYMMDD_HH_MM_SS)
        .value("DATE_YYMMDD_HHMM", Origin::DateFormat::DATE_YYMMDD_HHMM)
        .value("DATE_YYMMDD_HHMMSS", Origin::DateFormat::DATE_YYMMDD_HHMMSS)
        .value("DATE_MMM", Origin::DateFormat::DATE_MMM)
        .value("DATE_MONTH_LETTER", Origin::DateFormat::DATE_MONTH_LETTER)
        .value("DATE_Q", Origin::DateFormat::DATE_Q)
        .value("DATE_M_D_YYYY", Origin::DateFormat::DATE_M_D_YYYY)
        .value("DATE_HH_MM_SS_ZZZZ", Origin::DateFormat::DATE_HH_MM_SS_ZZZZ)
        .export_values();
    py::enum_<Origin::MonthFormat>(m, "MonthFormat")
        .value("MONTH_MMM", Origin::MonthFormat::MONTH_MMM)
        .value("MONTH_MMMM", Origin::MonthFormat::MONTH_MMMM)
        .value("MONTH_LETTER", Origin::MonthFormat::MONTH_LETTER)
        .export_values();
    py::enum_<Origin::DayOfWeekFormat>(m, "DayOfWeekFormat")
        .value("DAY_DDD", Origin::DayOfWeekFormat::DAY_DDD)
        .value("DAY_DDDD", Origin::DayOfWeekFormat::DAY_DDDD)
        .value("DAY_LETTER", Origin::DayOfWeekFormat::DAY_LETTER)
        .export_values();
    py::enum_<Origin::NumericDisplayType>(m, "NumericDisplayType")
        .value("DefaultDecimalDigits", Origin::NumericDisplayType::DefaultDecimalDigits)
        .value("DecimalPlaces", Origin::NumericDisplayType::DecimalPlaces)
        .value("SignificantDigits", Origin::NumericDisplayType::SignificantDigits)
        .export_values();
    py::enum_<Origin::Attach>(m, "Attach")
        .value("Frame", Origin::Attach::Frame)
        .value("Page", Origin::Attach::Page)
        .value("Scale", Origin::Attach::Scale)
        .value("End_", Origin::Attach::End_)
        .export_values();
    py::enum_<Origin::BorderType>(m, "BorderType")
        .value("BlackLine", Origin::BorderType::BlackLine)
        .value("Shadow", Origin::BorderType::Shadow)
        .value("DarkMarble", Origin::BorderType::DarkMarble)
        .value("WhiteOut", Origin::BorderType::WhiteOut)
        .value("BlackOut", Origin::BorderType::BlackOut)
        .value("None_", Origin::BorderType::None)
        .export_values();
    py::enum_<Origin::FillPattern>(m, "FillPattern")
        .value("NoFill", Origin::FillPattern::NoFill)
        .value("BDiagDense", Origin::FillPattern::BDiagDense)
        .value("BDiagMedium", Origin::FillPattern::BDiagMedium)
        .value("BDiagSparse", Origin::FillPattern::BDiagSparse)
        .value("FDiagDense", Origin::FillPattern::FDiagDense)
        .value("FDiagMedium", Origin::FillPattern::FDiagMedium)
        .value("FDiagSparse", Origin::FillPattern::FDiagSparse)
        .value("DiagCrossDense", Origin::FillPattern::DiagCrossDense)
        .value("DiagCrossMedium", Origin::FillPattern::DiagCrossMedium)
        .value("DiagCrossSparse", Origin::FillPattern::DiagCrossSparse)
        .value("HorizontalDense", Origin::FillPattern::HorizontalDense)
        .value("HorizontalMedium", Origin::FillPattern::HorizontalMedium)
        .value("HorizontalSparse", Origin::FillPattern::HorizontalSparse)
        .value("VerticalDense", Origin::FillPattern::VerticalDense)
        .value("VerticalMedium", Origin::FillPattern::VerticalMedium)
        .value("VerticalSparse", Origin::FillPattern::VerticalSparse)
        .value("CrossDense", Origin::FillPattern::CrossDense)
        .value("CrossMedium", Origin::FillPattern::CrossMedium)
        .value("CrossSparse", Origin::FillPattern::CrossSparse)
        .export_values();
    py::enum_<Origin::ColorGradientDirection>(m, "ColorGradientDirection")
        .value("NoGradient", Origin::ColorGradientDirection::NoGradient)
        .value("TopLeft", Origin::ColorGradientDirection::TopLeft)
        .value("Left", Origin::ColorGradientDirection::Left)
        .value("BottomLeft", Origin::ColorGradientDirection::BottomLeft)
        .value("Top", Origin::ColorGradientDirection::Top)
        .value("Center", Origin::ColorGradientDirection::Center)
        .value("Bottom", Origin::ColorGradientDirection::Bottom)
        .value("TopRight", Origin::ColorGradientDirection::TopRight)
        .value("Right", Origin::ColorGradientDirection::Right)
        .value("BottomRight", Origin::ColorGradientDirection::BottomRight)
        .export_values();
    py::enum_<Origin::Color::ColorType>(c_Origin_Color, "ColorType")
        .value("None_", Origin::Color::ColorType::None)
        .value("Automatic", Origin::Color::ColorType::Automatic)
        .value("Regular", Origin::Color::ColorType::Regular)
        .value("Custom", Origin::Color::ColorType::Custom)
        .value("Increment", Origin::Color::ColorType::Increment)
        .value("Indexing", Origin::Color::ColorType::Indexing)
        .value("RGB", Origin::Color::ColorType::RGB)
        .value("Mapping", Origin::Color::ColorType::Mapping)
        .export_values();
    py::enum_<Origin::Color::RegularColor>(c_Origin_Color, "RegularColor")
        .value("Black", Origin::Color::RegularColor::Black)
        .value("Red", Origin::Color::RegularColor::Red)
        .value("Green", Origin::Color::RegularColor::Green)
        .value("Blue", Origin::Color::RegularColor::Blue)
        .value("Cyan", Origin::Color::RegularColor::Cyan)
        .value("Magenta", Origin::Color::RegularColor::Magenta)
        .value("Yellow", Origin::Color::RegularColor::Yellow)
        .value("DarkYellow", Origin::Color::RegularColor::DarkYellow)
        .value("Navy", Origin::Color::RegularColor::Navy)
        .value("Purple", Origin::Color::RegularColor::Purple)
        .value("Wine", Origin::Color::RegularColor::Wine)
        .value("Olive", Origin::Color::RegularColor::Olive)
        .value("DarkCyan", Origin::Color::RegularColor::DarkCyan)
        .value("Royal", Origin::Color::RegularColor::Royal)
        .value("Orange", Origin::Color::RegularColor::Orange)
        .value("Violet", Origin::Color::RegularColor::Violet)
        .value("Pink", Origin::Color::RegularColor::Pink)
        .value("White", Origin::Color::RegularColor::White)
        .value("LightGray", Origin::Color::RegularColor::LightGray)
        .value("Gray", Origin::Color::RegularColor::Gray)
        .value("LTYellow", Origin::Color::RegularColor::LTYellow)
        .value("LTCyan", Origin::Color::RegularColor::LTCyan)
        .value("LTMagenta", Origin::Color::RegularColor::LTMagenta)
        .value("DarkGray", Origin::Color::RegularColor::DarkGray)
        .value("SpecialV7Axis", Origin::Color::RegularColor::SpecialV7Axis)
        .export_values();
    py::enum_<Origin::Window::State>(c_Origin_Window, "State")
        .value("Normal", Origin::Window::State::Normal)
        .value("Minimized", Origin::Window::State::Minimized)
        .value("Maximized", Origin::Window::State::Maximized)
        .export_values();
    py::enum_<Origin::Window::Title>(c_Origin_Window, "Title")
        .value("Name", Origin::Window::Title::Name)
        .value("Label", Origin::Window::Title::Label)
        .value("Both", Origin::Window::Title::Both)
        .export_values();
    py::enum_<Origin::Variant::vtype>(c_Origin_Variant, "vtype")
        .value("V_DOUBLE", Origin::Variant::vtype::V_DOUBLE)
        .value("V_STRING", Origin::Variant::vtype::V_STRING)
        .export_values();
    py::enum_<Origin::SpreadColumn::ColumnType>(c_Origin_SpreadColumn, "ColumnType")
        .value("X", Origin::SpreadColumn::ColumnType::X)
        .value("Y", Origin::SpreadColumn::ColumnType::Y)
        .value("Z", Origin::SpreadColumn::ColumnType::Z)
        .value("XErr", Origin::SpreadColumn::ColumnType::XErr)
        .value("YErr", Origin::SpreadColumn::ColumnType::YErr)
        .value("Label", Origin::SpreadColumn::ColumnType::Label)
        .value("NONE", Origin::SpreadColumn::ColumnType::NONE)
        .export_values();
    py::enum_<Origin::MatrixSheet::ViewType>(c_Origin_MatrixSheet, "ViewType")
        .value("DataView", Origin::MatrixSheet::ViewType::DataView)
        .value("ImageView", Origin::MatrixSheet::ViewType::ImageView)
        .export_values();
    py::enum_<Origin::Matrix::HeaderViewType>(c_Origin_Matrix, "HeaderViewType")
        .value("ColumnRow", Origin::Matrix::HeaderViewType::ColumnRow)
        .value("XY", Origin::Matrix::HeaderViewType::XY)
        .export_values();
    py::enum_<Origin::Function::FunctionType>(c_Origin_Function, "FunctionType")
        .value("Normal", Origin::Function::FunctionType::Normal)
        .value("Polar", Origin::Function::FunctionType::Polar)
        .export_values();
    py::enum_<Origin::VectorProperties::VectorPosition>(c_Origin_VectorProperties, "VectorPosition")
        .value("Tail", Origin::VectorProperties::VectorPosition::Tail)
        .value("Midpoint", Origin::VectorProperties::VectorPosition::Midpoint)
        .value("Head", Origin::VectorProperties::VectorPosition::Head)
        .export_values();
    py::enum_<Origin::TextProperties::Justify>(c_Origin_TextProperties, "Justify")
        .value("Left", Origin::TextProperties::Justify::Left)
        .value("Center", Origin::TextProperties::Justify::Center)
        .value("Right", Origin::TextProperties::Justify::Right)
        .export_values();
    py::enum_<Origin::SurfaceProperties::Type>(c_Origin_SurfaceProperties, "Type")
        .value("ColorMap3D", Origin::SurfaceProperties::Type::ColorMap3D)
        .value("ColorFill", Origin::SurfaceProperties::Type::ColorFill)
        .value("WireFrame", Origin::SurfaceProperties::Type::WireFrame)
        .value("Bars", Origin::SurfaceProperties::Type::Bars)
        .export_values();
    py::enum_<Origin::SurfaceProperties::Grids>(c_Origin_SurfaceProperties, "Grids")
        .value("None_", Origin::SurfaceProperties::Grids::None)
        .value("X", Origin::SurfaceProperties::Grids::X)
        .value("Y", Origin::SurfaceProperties::Grids::Y)
        .value("XY", Origin::SurfaceProperties::Grids::XY)
        .export_values();
    py::enum_<Origin::GraphCurve::Plot>(c_Origin_GraphCurve, "Plot")
        .value("Scatter3D", Origin::GraphCurve::Plot::Scatter3D)
        .value("Surface3D", Origin::GraphCurve::Plot::Surface3D)
        .value("Vector3D", Origin::GraphCurve::Plot::Vector3D)
        .value("ScatterAndErrorBar3D", Origin::GraphCurve::Plot::ScatterAndErrorBar3D)
        .value("TernaryContour", Origin::GraphCurve::Plot::TernaryContour)
        .value("PolarXrYTheta", Origin::GraphCurve::Plot::PolarXrYTheta)
        .value("SmithChart", Origin::GraphCurve::Plot::SmithChart)
        .value("Polar", Origin::GraphCurve::Plot::Polar)
        .value("BubbleIndexed", Origin::GraphCurve::Plot::BubbleIndexed)
        .value("BubbleColorMapped", Origin::GraphCurve::Plot::BubbleColorMapped)
        .value("Line", Origin::GraphCurve::Plot::Line)
        .value("Scatter", Origin::GraphCurve::Plot::Scatter)
        .value("LineSymbol", Origin::GraphCurve::Plot::LineSymbol)
        .value("Column", Origin::GraphCurve::Plot::Column)
        .value("Area", Origin::GraphCurve::Plot::Area)
        .value("HiLoClose", Origin::GraphCurve::Plot::HiLoClose)
        .value("Box", Origin::GraphCurve::Plot::Box)
        .value("ColumnFloat", Origin::GraphCurve::Plot::ColumnFloat)
        .value("Vector", Origin::GraphCurve::Plot::Vector)
        .value("PlotDot", Origin::GraphCurve::Plot::PlotDot)
        .value("Wall3D", Origin::GraphCurve::Plot::Wall3D)
        .value("Ribbon3D", Origin::GraphCurve::Plot::Ribbon3D)
        .value("Bar3D", Origin::GraphCurve::Plot::Bar3D)
        .value("ColumnStack", Origin::GraphCurve::Plot::ColumnStack)
        .value("AreaStack", Origin::GraphCurve::Plot::AreaStack)
        .value("Bar", Origin::GraphCurve::Plot::Bar)
        .value("BarStack", Origin::GraphCurve::Plot::BarStack)
        .value("FlowVector", Origin::GraphCurve::Plot::FlowVector)
        .value("Histogram", Origin::GraphCurve::Plot::Histogram)
        .value("MatrixImage", Origin::GraphCurve::Plot::MatrixImage)
        .value("Pie", Origin::GraphCurve::Plot::Pie)
        .value("Contour", Origin::GraphCurve::Plot::Contour)
        .value("Unknown", Origin::GraphCurve::Plot::Unknown)
        .value("ErrorBar", Origin::GraphCurve::Plot::ErrorBar)
        .value("TextPlot", Origin::GraphCurve::Plot::TextPlot)
        .value("XErrorBar", Origin::GraphCurve::Plot::XErrorBar)
        .value("SurfaceColorMap", Origin::GraphCurve::Plot::SurfaceColorMap)
        .value("SurfaceColorFill", Origin::GraphCurve::Plot::SurfaceColorFill)
        .value("SurfaceWireframe", Origin::GraphCurve::Plot::SurfaceWireframe)
        .value("SurfaceBars", Origin::GraphCurve::Plot::SurfaceBars)
        .value("Line3D", Origin::GraphCurve::Plot::Line3D)
        .value("Text3D", Origin::GraphCurve::Plot::Text3D)
        .value("Mesh3D", Origin::GraphCurve::Plot::Mesh3D)
        .value("XYZContour", Origin::GraphCurve::Plot::XYZContour)
        .value("XYZTriangular", Origin::GraphCurve::Plot::XYZTriangular)
        .value("LineSeries", Origin::GraphCurve::Plot::LineSeries)
        .value("YErrorBar", Origin::GraphCurve::Plot::YErrorBar)
        .value("XYErrorBar", Origin::GraphCurve::Plot::XYErrorBar)
        .export_values();
    py::enum_<Origin::GraphCurve::LineStyle>(c_Origin_GraphCurve, "LineStyle")
        .value("Solid", Origin::GraphCurve::LineStyle::Solid)
        .value("Dash", Origin::GraphCurve::LineStyle::Dash)
        .value("Dot", Origin::GraphCurve::LineStyle::Dot)
        .value("DashDot", Origin::GraphCurve::LineStyle::DashDot)
        .value("DashDotDot", Origin::GraphCurve::LineStyle::DashDotDot)
        .value("ShortDash", Origin::GraphCurve::LineStyle::ShortDash)
        .value("ShortDot", Origin::GraphCurve::LineStyle::ShortDot)
        .value("ShortDashDot", Origin::GraphCurve::LineStyle::ShortDashDot)
        .export_values();
    py::enum_<Origin::GraphCurve::LineConnect>(c_Origin_GraphCurve, "LineConnect")
        .value("NoLine", Origin::GraphCurve::LineConnect::NoLine)
        .value("Straight", Origin::GraphCurve::LineConnect::Straight)
        .value("TwoPointSegment", Origin::GraphCurve::LineConnect::TwoPointSegment)
        .value("ThreePointSegment", Origin::GraphCurve::LineConnect::ThreePointSegment)
        .value("BSpline", Origin::GraphCurve::LineConnect::BSpline)
        .value("Spline", Origin::GraphCurve::LineConnect::Spline)
        .value("StepHorizontal", Origin::GraphCurve::LineConnect::StepHorizontal)
        .value("StepVertical", Origin::GraphCurve::LineConnect::StepVertical)
        .value("StepHCenter", Origin::GraphCurve::LineConnect::StepHCenter)
        .value("StepVCenter", Origin::GraphCurve::LineConnect::StepVCenter)
        .value("Bezier", Origin::GraphCurve::LineConnect::Bezier)
        .export_values();
    py::enum_<Origin::GraphAxis::AxisPosition>(c_Origin_GraphAxis, "AxisPosition")
        .value("Left", Origin::GraphAxis::AxisPosition::Left)
        .value("Bottom", Origin::GraphAxis::AxisPosition::Bottom)
        .value("Right", Origin::GraphAxis::AxisPosition::Right)
        .value("Top", Origin::GraphAxis::AxisPosition::Top)
        .value("Front", Origin::GraphAxis::AxisPosition::Front)
        .value("Back", Origin::GraphAxis::AxisPosition::Back)
        .export_values();
    py::enum_<Origin::GraphAxis::Scale>(c_Origin_GraphAxis, "Scale")
        .value("Linear", Origin::GraphAxis::Scale::Linear)
        .value("Log10", Origin::GraphAxis::Scale::Log10)
        .value("Probability", Origin::GraphAxis::Scale::Probability)
        .value("Probit", Origin::GraphAxis::Scale::Probit)
        .value("Reciprocal", Origin::GraphAxis::Scale::Reciprocal)
        .value("OffsetReciprocal", Origin::GraphAxis::Scale::OffsetReciprocal)
        .value("Logit", Origin::GraphAxis::Scale::Logit)
        .value("Ln", Origin::GraphAxis::Scale::Ln)
        .value("Log2", Origin::GraphAxis::Scale::Log2)
        .export_values();
    py::enum_<Origin::Figure::FigureType>(c_Origin_Figure, "FigureType")
        .value("Rectangle", Origin::Figure::FigureType::Rectangle)
        .value("Circle", Origin::Figure::FigureType::Circle)
        .export_values();
    py::enum_<Origin::ProjectNode::NodeType>(c_Origin_ProjectNode, "NodeType")
        .value("SpreadSheet", Origin::ProjectNode::NodeType::SpreadSheet)
        .value("Matrix", Origin::ProjectNode::NodeType::Matrix)
        .value("Excel", Origin::ProjectNode::NodeType::Excel)
        .value("Graph", Origin::ProjectNode::NodeType::Graph)
        .value("Graph3D", Origin::ProjectNode::NodeType::Graph3D)
        .value("Note", Origin::ProjectNode::NodeType::Note)
        .value("Folder", Origin::ProjectNode::NodeType::Folder)
        .export_values();

    c_Origin_Color.def(py::init<>());
    c_Origin_Color.def_readwrite("type", &Origin::Color::type);
    c_Origin_Color.def_readwrite("regular", &Origin::Color::regular);
    c_Origin_Color.def_property_readonly("custom", [](const Origin::Color &o) { return std::vector<unsigned char>(std::begin(o.custom), std::end(o.custom)); });
    c_Origin_Color.def_readwrite("starting", &Origin::Color::starting);
    c_Origin_Color.def_readwrite("column", &Origin::Color::column);

    c_Origin_Rect.def(py::init<short, short>(), py::arg("width") = 0, py::arg("height") = 0);
    c_Origin_Rect.def("height", &Origin::Rect::height);
    c_Origin_Rect.def("width", &Origin::Rect::width);
    c_Origin_Rect.def("isValid", &Origin::Rect::isValid);
    c_Origin_Rect.def_readwrite("left", &Origin::Rect::left);
    c_Origin_Rect.def_readwrite("top", &Origin::Rect::top);
    c_Origin_Rect.def_readwrite("right", &Origin::Rect::right);
    c_Origin_Rect.def_readwrite("bottom", &Origin::Rect::bottom);

    c_Origin_ColorMapLevel.def(py::init<>());
    c_Origin_ColorMapLevel.def_readwrite("fillColor", &Origin::ColorMapLevel::fillColor);
    c_Origin_ColorMapLevel.def_readwrite("fillPattern", &Origin::ColorMapLevel::fillPattern);
    c_Origin_ColorMapLevel.def_readwrite("fillPatternColor", &Origin::ColorMapLevel::fillPatternColor);
    c_Origin_ColorMapLevel.def_readwrite("fillPatternLineWidth", &Origin::ColorMapLevel::fillPatternLineWidth);
    c_Origin_ColorMapLevel.def_readwrite("lineVisible", &Origin::ColorMapLevel::lineVisible);
    c_Origin_ColorMapLevel.def_readwrite("lineColor", &Origin::ColorMapLevel::lineColor);
    c_Origin_ColorMapLevel.def_readwrite("lineStyle", &Origin::ColorMapLevel::lineStyle);
    c_Origin_ColorMapLevel.def_readwrite("lineWidth", &Origin::ColorMapLevel::lineWidth);
    c_Origin_ColorMapLevel.def_readwrite("labelVisible", &Origin::ColorMapLevel::labelVisible);

    c_Origin_ColorMap.def(py::init<>());
    c_Origin_ColorMap.def_readwrite("fillEnabled", &Origin::ColorMap::fillEnabled);
    c_Origin_ColorMap.def_readwrite("levels", &Origin::ColorMap::levels);

    c_Origin_Window.def(py::init<const std::string &, const std::string &, bool>(), py::arg("name") = std::string(), py::arg("label") = std::string(), py::arg("hidden") = false);
    c_Origin_Window.def_property("name", [](const Origin::Window &o) { return py_text(o.name); }, [](Origin::Window &o, const py::str &v) { o.name = py_bytes(v); });
    c_Origin_Window.def_property("label", [](const Origin::Window &o) { return py_text(o.label); }, [](Origin::Window &o, const py::str &v) { o.label = py_bytes(v); });
    c_Origin_Window.def_readwrite("objectID", &Origin::Window::objectID);
    c_Origin_Window.def_readwrite("hidden", &Origin::Window::hidden);
    c_Origin_Window.def_readwrite("state", &Origin::Window::state);
    c_Origin_Window.def_readwrite("title", &Origin::Window::title);
    c_Origin_Window.def_readwrite("frameRect", &Origin::Window::frameRect);
    c_Origin_Window.def_readwrite("creationDate", &Origin::Window::creationDate);
    c_Origin_Window.def_readwrite("modificationDate", &Origin::Window::modificationDate);
    c_Origin_Window.def_readwrite("windowBackgroundColorGradient", &Origin::Window::windowBackgroundColorGradient);
    c_Origin_Window.def_readwrite("windowBackgroundColorBase", &Origin::Window::windowBackgroundColorBase);
    c_Origin_Window.def_readwrite("windowBackgroundColorEnd", &Origin::Window::windowBackgroundColorEnd);

    c_Origin_Variant.def(py::init<>());
    c_Origin_Variant.def(py::init<const double>(), py::arg("d"));
    c_Origin_Variant.def(py::init<const std::string &>(), py::arg("s"));
    c_Origin_Variant.def("type", &Origin::Variant::type);
    c_Origin_Variant.def("as_double", &Origin::Variant::as_double);
    c_Origin_Variant.def("as_string", &Origin::Variant::as_string);
    c_Origin_Variant.def("__lt__", [](const Origin::Variant &a, const Origin::Variant & b) { return a < b; }, py::is_operator());
    {
        auto &cls = c_Origin_Variant;
        (void)cls;
        // a spreadsheet cell's value as a Python value

        // the cell's value: a float (type() V_DOUBLE) or a str (V_STRING); an empty cell is the float
        // liborigin.ONAN (-1.23456789e-300)
        //: object value() const /TypeHint="float | str"/;
        cls.def("value", [](const Origin::Variant &v) -> py::object {
            if (v.type() == Origin::Variant::V_STRING)
                return py_text(v.as_string());
            return py::float_(v.as_double());
        });
        cls.def("__repr__", [](const Origin::Variant &v) {
            if (v.type() == Origin::Variant::V_STRING)
                return "Variant(" + std::string(py::repr(py_text(v.as_string()))) + ")";
            return "Variant(" + std::string(py::repr(py::float_(v.as_double()))) + ")";
        });
    }

    c_Origin_SpreadColumn.def(py::init<const std::string &, unsigned int>(), py::arg("name") = std::string(), py::arg("index") = 0);
    c_Origin_SpreadColumn.def_property("name", [](const Origin::SpreadColumn &o) { return py_text(o.name); }, [](Origin::SpreadColumn &o, const py::str &v) { o.name = py_bytes(v); });
    c_Origin_SpreadColumn.def_property("dataset_name", [](const Origin::SpreadColumn &o) { return py_text(o.dataset_name); }, [](Origin::SpreadColumn &o, const py::str &v) { o.dataset_name = py_bytes(v); });
    c_Origin_SpreadColumn.def_readwrite("type", &Origin::SpreadColumn::type);
    c_Origin_SpreadColumn.def_readwrite("valueType", &Origin::SpreadColumn::valueType);
    c_Origin_SpreadColumn.def_readwrite("valueTypeSpecification", &Origin::SpreadColumn::valueTypeSpecification);
    c_Origin_SpreadColumn.def_readwrite("significantDigits", &Origin::SpreadColumn::significantDigits);
    c_Origin_SpreadColumn.def_readwrite("decimalPlaces", &Origin::SpreadColumn::decimalPlaces);
    c_Origin_SpreadColumn.def_readwrite("numericDisplayType", &Origin::SpreadColumn::numericDisplayType);
    c_Origin_SpreadColumn.def_property("command", [](const Origin::SpreadColumn &o) { return py_text(o.command); }, [](Origin::SpreadColumn &o, const py::str &v) { o.command = py_bytes(v); });
    c_Origin_SpreadColumn.def_property("comment", [](const Origin::SpreadColumn &o) { return py_text(o.comment); }, [](Origin::SpreadColumn &o, const py::str &v) { o.comment = py_bytes(v); });
    c_Origin_SpreadColumn.def_readwrite("width", &Origin::SpreadColumn::width);
    c_Origin_SpreadColumn.def_readwrite("index", &Origin::SpreadColumn::index);
    c_Origin_SpreadColumn.def_readwrite("colIndex", &Origin::SpreadColumn::colIndex);
    c_Origin_SpreadColumn.def_readwrite("sheet", &Origin::SpreadColumn::sheet);
    c_Origin_SpreadColumn.def_readwrite("numRows", &Origin::SpreadColumn::numRows);
    c_Origin_SpreadColumn.def_readwrite("beginRow", &Origin::SpreadColumn::beginRow);
    c_Origin_SpreadColumn.def_readwrite("endRow", &Origin::SpreadColumn::endRow);
    c_Origin_SpreadColumn.def_readwrite("data", &Origin::SpreadColumn::data);
    {
        auto &cls = c_Origin_SpreadColumn;
        (void)cls;
        // a column's cells as Python values

        // the cells as a list: float or str, None for an empty cell (liborigin.ONAN, or an empty text cell
        // as newer Origin versions store them); trailing empty cells included (data has the sheet's maxRows entries)
        //: object values() const /TypeHint="list[float | str | None]"/;
        cls.def("values", [](const Origin::SpreadColumn &column) {
            py::list out;
            for (const auto &v : column.data)
            {
                if (v.type() == Origin::Variant::V_STRING)
                {
                    const char *text = v.as_string();
                    if (text == nullptr || *text == '\0')
                        out.append(py::none());
                    else
                        out.append(py_text(text));
                }
                else if (v.as_double() == _ONAN)
                    out.append(py::none());
                else
                    out.append(py::float_(v.as_double()));
            }
            return out;
        });
    }

    c_Origin_SpreadSheet.def(py::init<const std::string &>(), py::arg("name") = std::string());
    c_Origin_SpreadSheet.def_readwrite("maxRows", &Origin::SpreadSheet::maxRows);
    c_Origin_SpreadSheet.def_readwrite("loose", &Origin::SpreadSheet::loose);
    c_Origin_SpreadSheet.def_readwrite("sheets", &Origin::SpreadSheet::sheets);
    c_Origin_SpreadSheet.def_readwrite("columns", &Origin::SpreadSheet::columns);

    c_Origin_Excel.def(py::init<const std::string &, const std::string &, int, bool, bool>(), py::arg("name") = std::string(), py::arg("label") = std::string(), py::arg("maxRows") = 0, py::arg("hidden") = false, py::arg("loose") = true);
    c_Origin_Excel.def_readwrite("maxRows", &Origin::Excel::maxRows);
    c_Origin_Excel.def_readwrite("loose", &Origin::Excel::loose);
    c_Origin_Excel.def_readwrite("sheets", &Origin::Excel::sheets);

    c_Origin_MatrixSheet.def(py::init<const std::string &, unsigned int>(), py::arg("name") = std::string(), py::arg("index") = 0);
    c_Origin_MatrixSheet.def_property("name", [](const Origin::MatrixSheet &o) { return py_text(o.name); }, [](Origin::MatrixSheet &o, const py::str &v) { o.name = py_bytes(v); });
    c_Origin_MatrixSheet.def_readwrite("rowCount", &Origin::MatrixSheet::rowCount);
    c_Origin_MatrixSheet.def_readwrite("columnCount", &Origin::MatrixSheet::columnCount);
    c_Origin_MatrixSheet.def_readwrite("valueTypeSpecification", &Origin::MatrixSheet::valueTypeSpecification);
    c_Origin_MatrixSheet.def_readwrite("significantDigits", &Origin::MatrixSheet::significantDigits);
    c_Origin_MatrixSheet.def_readwrite("decimalPlaces", &Origin::MatrixSheet::decimalPlaces);
    c_Origin_MatrixSheet.def_readwrite("numericDisplayType", &Origin::MatrixSheet::numericDisplayType);
    c_Origin_MatrixSheet.def_property("command", [](const Origin::MatrixSheet &o) { return py_text(o.command); }, [](Origin::MatrixSheet &o, const py::str &v) { o.command = py_bytes(v); });
    c_Origin_MatrixSheet.def_readwrite("width", &Origin::MatrixSheet::width);
    c_Origin_MatrixSheet.def_readwrite("index", &Origin::MatrixSheet::index);
    c_Origin_MatrixSheet.def_readwrite("view", &Origin::MatrixSheet::view);
    c_Origin_MatrixSheet.def_readwrite("colorMap", &Origin::MatrixSheet::colorMap);
    c_Origin_MatrixSheet.def_readwrite("data", &Origin::MatrixSheet::data);
    c_Origin_MatrixSheet.def_readwrite("coordinates", &Origin::MatrixSheet::coordinates);

    c_Origin_Matrix.def(py::init<const std::string &>(), py::arg("name") = std::string());
    c_Origin_Matrix.def_readwrite("activeSheet", &Origin::Matrix::activeSheet);
    c_Origin_Matrix.def_readwrite("header", &Origin::Matrix::header);
    c_Origin_Matrix.def_readwrite("sheets", &Origin::Matrix::sheets);

    c_Origin_Function.def(py::init<const std::string &, unsigned int>(), py::arg("name") = std::string(), py::arg("index") = 0);
    c_Origin_Function.def_property("name", [](const Origin::Function &o) { return py_text(o.name); }, [](Origin::Function &o, const py::str &v) { o.name = py_bytes(v); });
    c_Origin_Function.def_readwrite("type", &Origin::Function::type);
    c_Origin_Function.def_property("formula", [](const Origin::Function &o) { return py_text(o.formula); }, [](Origin::Function &o, const py::str &v) { o.formula = py_bytes(v); });
    c_Origin_Function.def_readwrite("begin", &Origin::Function::begin);
    c_Origin_Function.def_readwrite("end", &Origin::Function::end);
    c_Origin_Function.def_readwrite("totalPoints", &Origin::Function::totalPoints);
    c_Origin_Function.def_readwrite("index", &Origin::Function::index);

    c_Origin_TextBox.def(py::init<const std::string &>(), py::arg("text") = std::string());
    c_Origin_TextBox.def(py::init<const std::string &, Origin::Rect, Origin::Color, unsigned short, int, int, Origin::BorderType, Origin::Attach, bool>(), py::arg("text"), py::arg("clientRect"), py::arg("color"), py::arg("fontSize"), py::arg("rotation"), py::arg("tab"), py::arg("borderType"), py::arg("attach"), py::arg("shown") = true);
    c_Origin_TextBox.def_property("text", [](const Origin::TextBox &o) { return py_text(o.text); }, [](Origin::TextBox &o, const py::str &v) { o.text = py_bytes(v); });
    c_Origin_TextBox.def_readwrite("clientRect", &Origin::TextBox::clientRect);
    c_Origin_TextBox.def_readwrite("color", &Origin::TextBox::color);
    c_Origin_TextBox.def_readwrite("fontSize", &Origin::TextBox::fontSize);
    c_Origin_TextBox.def_readwrite("rotation", &Origin::TextBox::rotation);
    c_Origin_TextBox.def_readwrite("tab", &Origin::TextBox::tab);
    c_Origin_TextBox.def_readwrite("borderType", &Origin::TextBox::borderType);
    c_Origin_TextBox.def_readwrite("attach", &Origin::TextBox::attach);
    c_Origin_TextBox.def_readwrite("shown", &Origin::TextBox::shown);

    c_Origin_PieProperties.def(py::init<>());
    c_Origin_PieProperties.def_readwrite("viewAngle", &Origin::PieProperties::viewAngle);
    c_Origin_PieProperties.def_readwrite("thickness", &Origin::PieProperties::thickness);
    c_Origin_PieProperties.def_readwrite("clockwiseRotation", &Origin::PieProperties::clockwiseRotation);
    c_Origin_PieProperties.def_readwrite("rotation", &Origin::PieProperties::rotation);
    c_Origin_PieProperties.def_readwrite("radius", &Origin::PieProperties::radius);
    c_Origin_PieProperties.def_readwrite("horizontalOffset", &Origin::PieProperties::horizontalOffset);
    c_Origin_PieProperties.def_readwrite("displacedSectionCount", &Origin::PieProperties::displacedSectionCount);
    c_Origin_PieProperties.def_readwrite("displacement", &Origin::PieProperties::displacement);
    c_Origin_PieProperties.def_readwrite("formatAutomatic", &Origin::PieProperties::formatAutomatic);
    c_Origin_PieProperties.def_readwrite("formatValues", &Origin::PieProperties::formatValues);
    c_Origin_PieProperties.def_readwrite("formatPercentages", &Origin::PieProperties::formatPercentages);
    c_Origin_PieProperties.def_readwrite("formatCategories", &Origin::PieProperties::formatCategories);
    c_Origin_PieProperties.def_readwrite("positionAssociate", &Origin::PieProperties::positionAssociate);
    c_Origin_PieProperties.def_readwrite("distance", &Origin::PieProperties::distance);

    c_Origin_VectorProperties.def(py::init<>());
    c_Origin_VectorProperties.def_readwrite("color", &Origin::VectorProperties::color);
    c_Origin_VectorProperties.def_readwrite("width", &Origin::VectorProperties::width);
    c_Origin_VectorProperties.def_readwrite("arrowLength", &Origin::VectorProperties::arrowLength);
    c_Origin_VectorProperties.def_readwrite("arrowAngle", &Origin::VectorProperties::arrowAngle);
    c_Origin_VectorProperties.def_readwrite("arrowClosed", &Origin::VectorProperties::arrowClosed);
    c_Origin_VectorProperties.def_property("endXColumnName", [](const Origin::VectorProperties &o) { return py_text(o.endXColumnName); }, [](Origin::VectorProperties &o, const py::str &v) { o.endXColumnName = py_bytes(v); });
    c_Origin_VectorProperties.def_property("endYColumnName", [](const Origin::VectorProperties &o) { return py_text(o.endYColumnName); }, [](Origin::VectorProperties &o, const py::str &v) { o.endYColumnName = py_bytes(v); });
    c_Origin_VectorProperties.def_readwrite("position", &Origin::VectorProperties::position);
    c_Origin_VectorProperties.def_property("angleColumnName", [](const Origin::VectorProperties &o) { return py_text(o.angleColumnName); }, [](Origin::VectorProperties &o, const py::str &v) { o.angleColumnName = py_bytes(v); });
    c_Origin_VectorProperties.def_property("magnitudeColumnName", [](const Origin::VectorProperties &o) { return py_text(o.magnitudeColumnName); }, [](Origin::VectorProperties &o, const py::str &v) { o.magnitudeColumnName = py_bytes(v); });
    c_Origin_VectorProperties.def_readwrite("multiplier", &Origin::VectorProperties::multiplier);
    c_Origin_VectorProperties.def_readwrite("constAngle", &Origin::VectorProperties::constAngle);
    c_Origin_VectorProperties.def_readwrite("constMagnitude", &Origin::VectorProperties::constMagnitude);

    c_Origin_TextProperties.def(py::init<>());
    c_Origin_TextProperties.def_readwrite("color", &Origin::TextProperties::color);
    c_Origin_TextProperties.def_readwrite("fontBold", &Origin::TextProperties::fontBold);
    c_Origin_TextProperties.def_readwrite("fontItalic", &Origin::TextProperties::fontItalic);
    c_Origin_TextProperties.def_readwrite("fontUnderline", &Origin::TextProperties::fontUnderline);
    c_Origin_TextProperties.def_readwrite("whiteOut", &Origin::TextProperties::whiteOut);
    c_Origin_TextProperties.def_readwrite("justify", &Origin::TextProperties::justify);
    c_Origin_TextProperties.def_readwrite("rotation", &Origin::TextProperties::rotation);
    c_Origin_TextProperties.def_readwrite("xOffset", &Origin::TextProperties::xOffset);
    c_Origin_TextProperties.def_readwrite("yOffset", &Origin::TextProperties::yOffset);
    c_Origin_TextProperties.def_readwrite("fontSize", &Origin::TextProperties::fontSize);

    c_Origin_SurfaceProperties.def(py::init<>());
    c_Origin_SurfaceProperties.def_readwrite("type", &Origin::SurfaceProperties::type);
    c_Origin_SurfaceProperties.def_readwrite("grids", &Origin::SurfaceProperties::grids);
    c_Origin_SurfaceProperties.def_readwrite("gridLineWidth", &Origin::SurfaceProperties::gridLineWidth);
    c_Origin_SurfaceProperties.def_readwrite("gridColor", &Origin::SurfaceProperties::gridColor);
    c_Origin_SurfaceProperties.def_readwrite("backColorEnabled", &Origin::SurfaceProperties::backColorEnabled);
    c_Origin_SurfaceProperties.def_readwrite("frontColor", &Origin::SurfaceProperties::frontColor);
    c_Origin_SurfaceProperties.def_readwrite("backColor", &Origin::SurfaceProperties::backColor);
    c_Origin_SurfaceProperties.def_readwrite("sideWallEnabled", &Origin::SurfaceProperties::sideWallEnabled);
    c_Origin_SurfaceProperties.def_readwrite("xSideWallColor", &Origin::SurfaceProperties::xSideWallColor);
    c_Origin_SurfaceProperties.def_readwrite("ySideWallColor", &Origin::SurfaceProperties::ySideWallColor);
    c_Origin_SurfaceProperties.def_readwrite("surface", &Origin::SurfaceProperties::surface);
    c_Origin_SurfaceProperties.def_readwrite("topContour", &Origin::SurfaceProperties::topContour);
    c_Origin_SurfaceProperties.def_readwrite("bottomContour", &Origin::SurfaceProperties::bottomContour);
    c_Origin_SurfaceProperties.def_readwrite("colorMap", &Origin::SurfaceProperties::colorMap);

    c_Origin_SurfaceProperties_SurfaceColoration.def(py::init<>());
    c_Origin_SurfaceProperties_SurfaceColoration.def_readwrite("fill", &Origin::SurfaceProperties::SurfaceColoration::fill);
    c_Origin_SurfaceProperties_SurfaceColoration.def_readwrite("contour", &Origin::SurfaceProperties::SurfaceColoration::contour);
    c_Origin_SurfaceProperties_SurfaceColoration.def_readwrite("lineColor", &Origin::SurfaceProperties::SurfaceColoration::lineColor);
    c_Origin_SurfaceProperties_SurfaceColoration.def_readwrite("lineWidth", &Origin::SurfaceProperties::SurfaceColoration::lineWidth);

    c_Origin_PercentileProperties.def(py::init<>());
    c_Origin_PercentileProperties.def_readwrite("maxSymbolType", &Origin::PercentileProperties::maxSymbolType);
    c_Origin_PercentileProperties.def_readwrite("p99SymbolType", &Origin::PercentileProperties::p99SymbolType);
    c_Origin_PercentileProperties.def_readwrite("meanSymbolType", &Origin::PercentileProperties::meanSymbolType);
    c_Origin_PercentileProperties.def_readwrite("p1SymbolType", &Origin::PercentileProperties::p1SymbolType);
    c_Origin_PercentileProperties.def_readwrite("minSymbolType", &Origin::PercentileProperties::minSymbolType);
    c_Origin_PercentileProperties.def_readwrite("symbolColor", &Origin::PercentileProperties::symbolColor);
    c_Origin_PercentileProperties.def_readwrite("symbolFillColor", &Origin::PercentileProperties::symbolFillColor);
    c_Origin_PercentileProperties.def_readwrite("symbolSize", &Origin::PercentileProperties::symbolSize);
    c_Origin_PercentileProperties.def_readwrite("boxRange", &Origin::PercentileProperties::boxRange);
    c_Origin_PercentileProperties.def_readwrite("whiskersRange", &Origin::PercentileProperties::whiskersRange);
    c_Origin_PercentileProperties.def_readwrite("boxCoeff", &Origin::PercentileProperties::boxCoeff);
    c_Origin_PercentileProperties.def_readwrite("whiskersCoeff", &Origin::PercentileProperties::whiskersCoeff);
    c_Origin_PercentileProperties.def_readwrite("diamondBox", &Origin::PercentileProperties::diamondBox);
    c_Origin_PercentileProperties.def_readwrite("labels", &Origin::PercentileProperties::labels);

    c_Origin_GraphCurve.def(py::init<>());
    c_Origin_GraphCurve.def_readwrite("hidden", &Origin::GraphCurve::hidden);
    c_Origin_GraphCurve.def_readwrite("type", &Origin::GraphCurve::type);
    c_Origin_GraphCurve.def_property("dataName", [](const Origin::GraphCurve &o) { return py_text(o.dataName); }, [](Origin::GraphCurve &o, const py::str &v) { o.dataName = py_bytes(v); });
    c_Origin_GraphCurve.def_property("xDataName", [](const Origin::GraphCurve &o) { return py_text(o.xDataName); }, [](Origin::GraphCurve &o, const py::str &v) { o.xDataName = py_bytes(v); });
    c_Origin_GraphCurve.def_property("xColumnName", [](const Origin::GraphCurve &o) { return py_text(o.xColumnName); }, [](Origin::GraphCurve &o, const py::str &v) { o.xColumnName = py_bytes(v); });
    c_Origin_GraphCurve.def_property("yColumnName", [](const Origin::GraphCurve &o) { return py_text(o.yColumnName); }, [](Origin::GraphCurve &o, const py::str &v) { o.yColumnName = py_bytes(v); });
    c_Origin_GraphCurve.def_property("zColumnName", [](const Origin::GraphCurve &o) { return py_text(o.zColumnName); }, [](Origin::GraphCurve &o, const py::str &v) { o.zColumnName = py_bytes(v); });
    c_Origin_GraphCurve.def_readwrite("lineColor", &Origin::GraphCurve::lineColor);
    c_Origin_GraphCurve.def_readwrite("lineTransparency", &Origin::GraphCurve::lineTransparency);
    c_Origin_GraphCurve.def_readwrite("lineStyle", &Origin::GraphCurve::lineStyle);
    c_Origin_GraphCurve.def_readwrite("lineConnect", &Origin::GraphCurve::lineConnect);
    c_Origin_GraphCurve.def_readwrite("boxWidth", &Origin::GraphCurve::boxWidth);
    c_Origin_GraphCurve.def_readwrite("lineWidth", &Origin::GraphCurve::lineWidth);
    c_Origin_GraphCurve.def_readwrite("fillArea", &Origin::GraphCurve::fillArea);
    c_Origin_GraphCurve.def_readwrite("fillAreaType", &Origin::GraphCurve::fillAreaType);
    c_Origin_GraphCurve.def_readwrite("fillAreaPattern", &Origin::GraphCurve::fillAreaPattern);
    c_Origin_GraphCurve.def_readwrite("fillAreaColor", &Origin::GraphCurve::fillAreaColor);
    c_Origin_GraphCurve.def_readwrite("fillAreaTransparency", &Origin::GraphCurve::fillAreaTransparency);
    c_Origin_GraphCurve.def_readwrite("fillAreaWithLineTransparency", &Origin::GraphCurve::fillAreaWithLineTransparency);
    c_Origin_GraphCurve.def_readwrite("fillAreaPatternColor", &Origin::GraphCurve::fillAreaPatternColor);
    c_Origin_GraphCurve.def_readwrite("fillAreaPatternWidth", &Origin::GraphCurve::fillAreaPatternWidth);
    c_Origin_GraphCurve.def_readwrite("fillAreaPatternBorderStyle", &Origin::GraphCurve::fillAreaPatternBorderStyle);
    c_Origin_GraphCurve.def_readwrite("fillAreaPatternBorderColor", &Origin::GraphCurve::fillAreaPatternBorderColor);
    c_Origin_GraphCurve.def_readwrite("fillAreaPatternBorderWidth", &Origin::GraphCurve::fillAreaPatternBorderWidth);
    c_Origin_GraphCurve.def_readwrite("symbolInterior", &Origin::GraphCurve::symbolInterior);
    c_Origin_GraphCurve.def_readwrite("symbolShape", &Origin::GraphCurve::symbolShape);
    c_Origin_GraphCurve.def_readwrite("symbolColor", &Origin::GraphCurve::symbolColor);
    c_Origin_GraphCurve.def_readwrite("symbolFillColor", &Origin::GraphCurve::symbolFillColor);
    c_Origin_GraphCurve.def_readwrite("symbolFillTransparency", &Origin::GraphCurve::symbolFillTransparency);
    c_Origin_GraphCurve.def_readwrite("symbolSize", &Origin::GraphCurve::symbolSize);
    c_Origin_GraphCurve.def_readwrite("symbolThickness", &Origin::GraphCurve::symbolThickness);
    c_Origin_GraphCurve.def_readwrite("pointOffset", &Origin::GraphCurve::pointOffset);
    c_Origin_GraphCurve.def_readwrite("connectSymbols", &Origin::GraphCurve::connectSymbols);
    c_Origin_GraphCurve.def_readwrite("pie", &Origin::GraphCurve::pie);
    c_Origin_GraphCurve.def_readwrite("vector", &Origin::GraphCurve::vector);
    c_Origin_GraphCurve.def_readwrite("text", &Origin::GraphCurve::text);
    c_Origin_GraphCurve.def_readwrite("surface", &Origin::GraphCurve::surface);
    c_Origin_GraphCurve.def_readwrite("colorMap", &Origin::GraphCurve::colorMap);

    c_Origin_GraphAxisBreak.def(py::init<>());
    c_Origin_GraphAxisBreak.def_readwrite("show", &Origin::GraphAxisBreak::show);
    c_Origin_GraphAxisBreak.def_readwrite("log10", &Origin::GraphAxisBreak::log10);
    c_Origin_GraphAxisBreak.def_readwrite("from_", &Origin::GraphAxisBreak::from);
    c_Origin_GraphAxisBreak.def_readwrite("to", &Origin::GraphAxisBreak::to);
    c_Origin_GraphAxisBreak.def_readwrite("position", &Origin::GraphAxisBreak::position);
    c_Origin_GraphAxisBreak.def_readwrite("scaleIncrementBefore", &Origin::GraphAxisBreak::scaleIncrementBefore);
    c_Origin_GraphAxisBreak.def_readwrite("scaleIncrementAfter", &Origin::GraphAxisBreak::scaleIncrementAfter);
    c_Origin_GraphAxisBreak.def_readwrite("minorTicksBefore", &Origin::GraphAxisBreak::minorTicksBefore);
    c_Origin_GraphAxisBreak.def_readwrite("minorTicksAfter", &Origin::GraphAxisBreak::minorTicksAfter);

    c_Origin_GraphGrid.def(py::init<>());
    c_Origin_GraphGrid.def_readwrite("hidden", &Origin::GraphGrid::hidden);
    c_Origin_GraphGrid.def_readwrite("color", &Origin::GraphGrid::color);
    c_Origin_GraphGrid.def_readwrite("style", &Origin::GraphGrid::style);
    c_Origin_GraphGrid.def_readwrite("width", &Origin::GraphGrid::width);

    c_Origin_GraphAxisFormat.def(py::init<>());
    c_Origin_GraphAxisFormat.def_readwrite("hidden", &Origin::GraphAxisFormat::hidden);
    c_Origin_GraphAxisFormat.def_readwrite("color", &Origin::GraphAxisFormat::color);
    c_Origin_GraphAxisFormat.def_readwrite("thickness", &Origin::GraphAxisFormat::thickness);
    c_Origin_GraphAxisFormat.def_readwrite("majorTickLength", &Origin::GraphAxisFormat::majorTickLength);
    c_Origin_GraphAxisFormat.def_readwrite("majorTicksType", &Origin::GraphAxisFormat::majorTicksType);
    c_Origin_GraphAxisFormat.def_readwrite("minorTicksType", &Origin::GraphAxisFormat::minorTicksType);
    c_Origin_GraphAxisFormat.def_readwrite("axisPosition", &Origin::GraphAxisFormat::axisPosition);
    c_Origin_GraphAxisFormat.def_readwrite("axisPositionValue", &Origin::GraphAxisFormat::axisPositionValue);
    c_Origin_GraphAxisFormat.def_readwrite("label", &Origin::GraphAxisFormat::label);
    c_Origin_GraphAxisFormat.def_property("prefix", [](const Origin::GraphAxisFormat &o) { return py_text(o.prefix); }, [](Origin::GraphAxisFormat &o, const py::str &v) { o.prefix = py_bytes(v); });
    c_Origin_GraphAxisFormat.def_property("suffix", [](const Origin::GraphAxisFormat &o) { return py_text(o.suffix); }, [](Origin::GraphAxisFormat &o, const py::str &v) { o.suffix = py_bytes(v); });
    c_Origin_GraphAxisFormat.def_property("factor", [](const Origin::GraphAxisFormat &o) { return py_text(o.factor); }, [](Origin::GraphAxisFormat &o, const py::str &v) { o.factor = py_bytes(v); });

    c_Origin_GraphAxisTick.def(py::init<>());
    c_Origin_GraphAxisTick.def_readwrite("showMajorLabels", &Origin::GraphAxisTick::showMajorLabels);
    c_Origin_GraphAxisTick.def_readwrite("color", &Origin::GraphAxisTick::color);
    c_Origin_GraphAxisTick.def_readwrite("valueType", &Origin::GraphAxisTick::valueType);
    c_Origin_GraphAxisTick.def_readwrite("valueTypeSpecification", &Origin::GraphAxisTick::valueTypeSpecification);
    c_Origin_GraphAxisTick.def_readwrite("decimalPlaces", &Origin::GraphAxisTick::decimalPlaces);
    c_Origin_GraphAxisTick.def_readwrite("fontSize", &Origin::GraphAxisTick::fontSize);
    c_Origin_GraphAxisTick.def_readwrite("fontBold", &Origin::GraphAxisTick::fontBold);
    c_Origin_GraphAxisTick.def_property("dataName", [](const Origin::GraphAxisTick &o) { return py_text(o.dataName); }, [](Origin::GraphAxisTick &o, const py::str &v) { o.dataName = py_bytes(v); });
    c_Origin_GraphAxisTick.def_property("columnName", [](const Origin::GraphAxisTick &o) { return py_text(o.columnName); }, [](Origin::GraphAxisTick &o, const py::str &v) { o.columnName = py_bytes(v); });
    c_Origin_GraphAxisTick.def_readwrite("rotation", &Origin::GraphAxisTick::rotation);

    c_Origin_GraphAxis.def(py::init<>());
    c_Origin_GraphAxis.def_readwrite("position", &Origin::GraphAxis::position);
    c_Origin_GraphAxis.def_readwrite("zeroLine", &Origin::GraphAxis::zeroLine);
    c_Origin_GraphAxis.def_readwrite("oppositeLine", &Origin::GraphAxis::oppositeLine);
    c_Origin_GraphAxis.def_readwrite("min", &Origin::GraphAxis::min);
    c_Origin_GraphAxis.def_readwrite("max", &Origin::GraphAxis::max);
    c_Origin_GraphAxis.def_readwrite("step", &Origin::GraphAxis::step);
    c_Origin_GraphAxis.def_readwrite("anchor", &Origin::GraphAxis::anchor);
    c_Origin_GraphAxis.def_readwrite("majorTicks", &Origin::GraphAxis::majorTicks);
    c_Origin_GraphAxis.def_readwrite("minorTicks", &Origin::GraphAxis::minorTicks);
    c_Origin_GraphAxis.def_readwrite("scale", &Origin::GraphAxis::scale);
    c_Origin_GraphAxis.def_readwrite("majorGrid", &Origin::GraphAxis::majorGrid);
    c_Origin_GraphAxis.def_readwrite("minorGrid", &Origin::GraphAxis::minorGrid);
    c_Origin_GraphAxis.def_property_readonly("formatAxis", [](py::object self) { py::list out; for (auto &item : self.cast<Origin::GraphAxis &>().formatAxis) out.append(py::cast(&item, py::return_value_policy::reference_internal, self)); return out; });
    c_Origin_GraphAxis.def_property_readonly("tickAxis", [](py::object self) { py::list out; for (auto &item : self.cast<Origin::GraphAxis &>().tickAxis) out.append(py::cast(&item, py::return_value_policy::reference_internal, self)); return out; });

    c_Origin_Figure.def(py::init<Origin::Figure::FigureType>(), py::arg("type") = Origin::Figure::Rectangle);
    c_Origin_Figure.def_readwrite("type", &Origin::Figure::type);
    c_Origin_Figure.def_readwrite("clientRect", &Origin::Figure::clientRect);
    c_Origin_Figure.def_readwrite("attach", &Origin::Figure::attach);
    c_Origin_Figure.def_readwrite("color", &Origin::Figure::color);
    c_Origin_Figure.def_readwrite("style", &Origin::Figure::style);
    c_Origin_Figure.def_readwrite("width", &Origin::Figure::width);
    c_Origin_Figure.def_readwrite("fillAreaColor", &Origin::Figure::fillAreaColor);
    c_Origin_Figure.def_readwrite("fillAreaPattern", &Origin::Figure::fillAreaPattern);
    c_Origin_Figure.def_readwrite("fillAreaPatternColor", &Origin::Figure::fillAreaPatternColor);
    c_Origin_Figure.def_readwrite("fillAreaPatternWidth", &Origin::Figure::fillAreaPatternWidth);
    c_Origin_Figure.def_readwrite("useBorderColor", &Origin::Figure::useBorderColor);

    c_Origin_LineVertex.def(py::init<>());
    c_Origin_LineVertex.def_readwrite("shapeType", &Origin::LineVertex::shapeType);
    c_Origin_LineVertex.def_readwrite("shapeWidth", &Origin::LineVertex::shapeWidth);
    c_Origin_LineVertex.def_readwrite("shapeLength", &Origin::LineVertex::shapeLength);
    c_Origin_LineVertex.def_readwrite("x", &Origin::LineVertex::x);
    c_Origin_LineVertex.def_readwrite("y", &Origin::LineVertex::y);

    c_Origin_Line.def(py::init<>());
    c_Origin_Line.def_readwrite("clientRect", &Origin::Line::clientRect);
    c_Origin_Line.def_readwrite("color", &Origin::Line::color);
    c_Origin_Line.def_readwrite("attach", &Origin::Line::attach);
    c_Origin_Line.def_readwrite("width", &Origin::Line::width);
    c_Origin_Line.def_readwrite("style", &Origin::Line::style);
    c_Origin_Line.def_readwrite("begin", &Origin::Line::begin);
    c_Origin_Line.def_readwrite("end", &Origin::Line::end);

    c_Origin_Bitmap.def(py::init<const std::string &>(), py::arg("name") = std::string());
    c_Origin_Bitmap.def_readwrite("clientRect", &Origin::Bitmap::clientRect);
    c_Origin_Bitmap.def_readwrite("attach", &Origin::Bitmap::attach);
    c_Origin_Bitmap.def_readwrite("size", &Origin::Bitmap::size);
    c_Origin_Bitmap.def_property("windowName", [](const Origin::Bitmap &o) { return py_text(o.windowName); }, [](Origin::Bitmap &o, const py::str &v) { o.windowName = py_bytes(v); });
    c_Origin_Bitmap.def_readwrite("borderType", &Origin::Bitmap::borderType);

    c_Origin_ColorScale.def(py::init<>());
    c_Origin_ColorScale.def_readwrite("visible", &Origin::ColorScale::visible);
    c_Origin_ColorScale.def_readwrite("reverseOrder", &Origin::ColorScale::reverseOrder);
    c_Origin_ColorScale.def_readwrite("labelGap", &Origin::ColorScale::labelGap);
    c_Origin_ColorScale.def_readwrite("colorBarThickness", &Origin::ColorScale::colorBarThickness);
    c_Origin_ColorScale.def_readwrite("labelsColor", &Origin::ColorScale::labelsColor);

    c_Origin_GraphLayer.def(py::init<>());
    c_Origin_GraphLayer.def("is3D", &Origin::GraphLayer::is3D);
    c_Origin_GraphLayer.def_readwrite("clientRect", &Origin::GraphLayer::clientRect);
    c_Origin_GraphLayer.def_readwrite("legend", &Origin::GraphLayer::legend);
    c_Origin_GraphLayer.def_readwrite("backgroundColor", &Origin::GraphLayer::backgroundColor);
    c_Origin_GraphLayer.def_readwrite("borderType", &Origin::GraphLayer::borderType);
    c_Origin_GraphLayer.def_readwrite("xAxis", &Origin::GraphLayer::xAxis);
    c_Origin_GraphLayer.def_readwrite("yAxis", &Origin::GraphLayer::yAxis);
    c_Origin_GraphLayer.def_readwrite("zAxis", &Origin::GraphLayer::zAxis);
    c_Origin_GraphLayer.def_readwrite("xAxisBreak", &Origin::GraphLayer::xAxisBreak);
    c_Origin_GraphLayer.def_readwrite("yAxisBreak", &Origin::GraphLayer::yAxisBreak);
    c_Origin_GraphLayer.def_readwrite("zAxisBreak", &Origin::GraphLayer::zAxisBreak);
    c_Origin_GraphLayer.def_readwrite("histogramBin", &Origin::GraphLayer::histogramBin);
    c_Origin_GraphLayer.def_readwrite("histogramBegin", &Origin::GraphLayer::histogramBegin);
    c_Origin_GraphLayer.def_readwrite("histogramEnd", &Origin::GraphLayer::histogramEnd);
    c_Origin_GraphLayer.def_readwrite("percentile", &Origin::GraphLayer::percentile);
    c_Origin_GraphLayer.def_readwrite("colorScale", &Origin::GraphLayer::colorScale);
    c_Origin_GraphLayer.def_readwrite("colorMap", &Origin::GraphLayer::colorMap);
    c_Origin_GraphLayer.def_readwrite("texts", &Origin::GraphLayer::texts);
    c_Origin_GraphLayer.def_readwrite("pieTexts", &Origin::GraphLayer::pieTexts);
    c_Origin_GraphLayer.def_readwrite("lines", &Origin::GraphLayer::lines);
    c_Origin_GraphLayer.def_readwrite("figures", &Origin::GraphLayer::figures);
    c_Origin_GraphLayer.def_readwrite("bitmaps", &Origin::GraphLayer::bitmaps);
    c_Origin_GraphLayer.def_readwrite("curves", &Origin::GraphLayer::curves);
    c_Origin_GraphLayer.def_readwrite("xAngle", &Origin::GraphLayer::xAngle);
    c_Origin_GraphLayer.def_readwrite("yAngle", &Origin::GraphLayer::yAngle);
    c_Origin_GraphLayer.def_readwrite("zAngle", &Origin::GraphLayer::zAngle);
    c_Origin_GraphLayer.def_readwrite("xLength", &Origin::GraphLayer::xLength);
    c_Origin_GraphLayer.def_readwrite("yLength", &Origin::GraphLayer::yLength);
    c_Origin_GraphLayer.def_readwrite("zLength", &Origin::GraphLayer::zLength);
    c_Origin_GraphLayer.def_readwrite("imageProfileTool", &Origin::GraphLayer::imageProfileTool);
    c_Origin_GraphLayer.def_readwrite("vLine", &Origin::GraphLayer::vLine);
    c_Origin_GraphLayer.def_readwrite("hLine", &Origin::GraphLayer::hLine);
    c_Origin_GraphLayer.def_readwrite("isWaterfall", &Origin::GraphLayer::isWaterfall);
    c_Origin_GraphLayer.def_readwrite("xOffset", &Origin::GraphLayer::xOffset);
    c_Origin_GraphLayer.def_readwrite("yOffset", &Origin::GraphLayer::yOffset);
    c_Origin_GraphLayer.def_readwrite("gridOnTop", &Origin::GraphLayer::gridOnTop);
    c_Origin_GraphLayer.def_readwrite("exchangedAxes", &Origin::GraphLayer::exchangedAxes);
    c_Origin_GraphLayer.def_readwrite("isXYY3D", &Origin::GraphLayer::isXYY3D);
    c_Origin_GraphLayer.def_readwrite("orthographic3D", &Origin::GraphLayer::orthographic3D);

    c_Origin_GraphLayerRange.def(py::init<double, double, double>(), py::arg("min") = 0.0, py::arg("max") = 0.0, py::arg("step") = 0.0);
    c_Origin_GraphLayerRange.def_readwrite("min", &Origin::GraphLayerRange::min);
    c_Origin_GraphLayerRange.def_readwrite("max", &Origin::GraphLayerRange::max);
    c_Origin_GraphLayerRange.def_readwrite("step", &Origin::GraphLayerRange::step);

    c_Origin_Graph.def(py::init<const std::string &>(), py::arg("name") = std::string());
    c_Origin_Graph.def_readwrite("layers", &Origin::Graph::layers);
    c_Origin_Graph.def_readwrite("width", &Origin::Graph::width);
    c_Origin_Graph.def_readwrite("height", &Origin::Graph::height);
    c_Origin_Graph.def_readwrite("is3D", &Origin::Graph::is3D);
    c_Origin_Graph.def_readwrite("isLayout", &Origin::Graph::isLayout);
    c_Origin_Graph.def_readwrite("connectMissingData", &Origin::Graph::connectMissingData);
    c_Origin_Graph.def_property("templateName", [](const Origin::Graph &o) { return py_text(o.templateName); }, [](Origin::Graph &o, const py::str &v) { o.templateName = py_bytes(v); });

    c_Origin_Note.def(py::init<const std::string &>(), py::arg("name") = std::string());
    c_Origin_Note.def_property("text", [](const Origin::Note &o) { return py_text(o.text); }, [](Origin::Note &o, const py::str &v) { o.text = py_bytes(v); });

    c_Origin_ProjectNode.def(py::init<const std::string &, Origin::ProjectNode::NodeType, const long, const long, bool>(), py::arg("name") = std::string(), py::arg("type") = Origin::ProjectNode::Folder, py::arg("creationDate") = time(nullptr), py::arg("modificationDate") = time(nullptr), py::arg("active") = false);
    c_Origin_ProjectNode.def_readwrite("type", &Origin::ProjectNode::type);
    c_Origin_ProjectNode.def_property("name", [](const Origin::ProjectNode &o) { return py_text(o.name); }, [](Origin::ProjectNode &o, const py::str &v) { o.name = py_bytes(v); });
    c_Origin_ProjectNode.def_readwrite("creationDate", &Origin::ProjectNode::creationDate);
    c_Origin_ProjectNode.def_readwrite("modificationDate", &Origin::ProjectNode::modificationDate);
    c_Origin_ProjectNode.def_readwrite("active", &Origin::ProjectNode::active);
    {
        auto &cls = c_Origin_ProjectNode;
        (void)cls;
        // a folder's name is stored with its terminating NUL byte(s); name returns it without them.
        cls.def_property("name",
            [](const Origin::ProjectNode &node) {
                std::string name = node.name;
                name.erase(name.find_last_not_of('\0') + 1);
                return py_text(name);
            },
            [](Origin::ProjectNode &node, const std::string &name) { node.name = name; });
    }

    c_OriginFile.def("parse", &OriginFile::parse);
    c_OriginFile.def("version", &OriginFile::version);
    c_OriginFile.def("datasetCount", &OriginFile::datasetCount);
    c_OriginFile.def("spreadCount", &OriginFile::spreadCount);
    c_OriginFile.def("matrixCount", &OriginFile::matrixCount);
    c_OriginFile.def("functionCount", &OriginFile::functionCount);
    c_OriginFile.def("functionIndex", &OriginFile::functionIndex, py::arg("name"));
    c_OriginFile.def("graphCount", &OriginFile::graphCount);
    c_OriginFile.def("noteCount", &OriginFile::noteCount);
    c_OriginFile.def("excelCount", &OriginFile::excelCount);
    c_OriginFile.def("resultsLogString", [](const OriginFile &self) { return py_text(self.resultsLogString()); });
    {
        auto &cls = c_OriginFile;
        (void)cls;
        // OriginFile's constructor and indexed accessors with checks. The library's own constructor
        // leaves the object without a parser when the file cannot be opened (every later call then crashes), and the
        // accessors index without a range check: both are skipped in config.json and replaced here.

        // Open an Origin project file (call parse() next); FileNotFoundError when it cannot be read,
        // ValueError when it is not an Origin project
        //: OriginFile(const std::string &fileName);
        cls.def(py::init([](const std::string &fileName) {
            std::ifstream probe(fileName, std::ios::binary);
            if (!probe.is_open())
            {
                PyErr_SetString(PyExc_FileNotFoundError, ("cannot open " + fileName).c_str());
                throw py::error_already_set();
            }
            std::string first;
            std::getline(probe, first);
            if (first.rfind("CPYA", 0) != 0)
                throw py::value_error(fileName + " is not an Origin project file (no CPYA header)");
            return std::make_unique<OriginFile>(fileName);
        }), py::arg("fileName"));

        #define CHECKED_ACCESSOR(NAME, COUNT, TYPE)                                                              \
            cls.def(#NAME, [](const OriginFile &file, std::size_t index) -> TYPE & {                             \
                if (index >= file.COUNT())                                                                       \
                    throw py::index_error(#NAME "(" + std::to_string(index) + "): the project has " +            \
                                          std::to_string(file.COUNT()) + " (" #COUNT "())");                    \
                return file.NAME(index);                                                                         \
            }, py::return_value_policy::reference_internal, py::arg("index"));

        // the dataset (a column of any spreadsheet) number index, from 0; IndexError past datasetCount()
        //: SpreadColumn dataset(unsigned long index);
        CHECKED_ACCESSOR(dataset, datasetCount, Origin::SpreadColumn)
        // the spreadsheet number index, from 0; IndexError past spreadCount()
        //: SpreadSheet spread(unsigned long index);
        CHECKED_ACCESSOR(spread, spreadCount, Origin::SpreadSheet)
        // the matrix window number index, from 0; IndexError past matrixCount()
        //: Matrix matrix(unsigned long index);
        CHECKED_ACCESSOR(matrix, matrixCount, Origin::Matrix)
        // the function number index, from 0; IndexError past functionCount()
        //: Function function(unsigned long index);
        CHECKED_ACCESSOR(function, functionCount, Origin::Function)
        // the graph window number index, from 0; IndexError past graphCount()
        //: Graph graph(unsigned long index);
        CHECKED_ACCESSOR(graph, graphCount, Origin::Graph)
        // the note window number index, from 0; IndexError past noteCount()
        //: Note note(unsigned long index);
        CHECKED_ACCESSOR(note, noteCount, Origin::Note)
        // the workbook (Excel) window number index, from 0; IndexError past excelCount()
        //: Excel excel(unsigned long index);
        CHECKED_ACCESSOR(excel, excelCount, Origin::Excel)
        #undef CHECKED_ACCESSOR

        // the project explorer's tree in pre-order: (depth, ProjectNode) pairs, depth 0 the project itself;
        // node.type is ProjectNode.NodeType.Folder for a folder, else a window (node.name names it)
        //: object projectTree() const /TypeHint="list[tuple[int, ProjectNode]]"/;
        cls.def("projectTree", [](const OriginFile &file) {
            py::list out;
            const tree<Origin::ProjectNode> *nodes = file.project();
            for (auto it = nodes->begin(); it != nodes->end(); ++it)
                out.append(py::make_tuple(nodes->depth(it), *it));
            return out;
        });

        // the Results Log's text without the terminating NUL bytes the file stores ("" when the log is empty)
        cls.def("resultsLogString", [](const OriginFile &file) {
            std::string log = file.resultsLogString();
            log.erase(log.find_last_not_of('\0') + 1);
            return py_text(log);
        });
    }

    m.def("liboriginVersionString", []() { return py_text(liboriginVersionString()); });
    m.def("liboriginVersion", &liboriginVersion);
    m.def("liboriginVersionMajor", &liboriginVersionMajor);
    m.def("liboriginVersionMinor", &liboriginVersionMinor);

    {
        // liborigin 3.0.4 declares liboriginVersionBugfix() in OriginFile.h but defines
        // liboriginVersionPatch() (declared nowhere): the declared one is skipped (config.json), the defined one bound here.
        unsigned int liboriginVersionPatch();
        m.def("liboriginVersionPatch", &liboriginVersionPatch, "the patch number of the liborigin version");
        // the value liborigin stores for an empty cell (its _ONAN macro)
        m.attr("ONAN") = _ONAN;
    }
}

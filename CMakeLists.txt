# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: builds liborigin (cpp/) static into the Python module liborigin._liborigin (pybind11)
# **************************************************************************** #
# liborigin-mcp: the liborigin library (cpp/, upstream liborigin) built static into the
# Python module liborigin._liborigin (pybind11). Driven by scikit-build-core (pyproject.toml): pip install .
cmake_minimum_required(VERSION 3.18)
project(liborigin_mcp LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# --- liborigin, static (its own CMakeLists.txt also builds a shared library and opj2dat: not needed here)
set(LIBORIGIN_DIR ${CMAKE_CURRENT_SOURCE_DIR}/cpp)
file(STRINGS ${LIBORIGIN_DIR}/CMakeLists.txt _version_line REGEX "^[ \t]*VERSION [0-9]+\\.[0-9]+\\.[0-9]+")
string(REGEX MATCH "([0-9]+)\\.([0-9]+)\\.([0-9]+)" PROJECT_VERSION "${_version_line}")
set(PROJECT_VERSION_MAJOR ${CMAKE_MATCH_1})
set(PROJECT_VERSION_MINOR ${CMAKE_MATCH_2})
set(PROJECT_VERSION_PATCH ${CMAKE_MATCH_3})
configure_file(${LIBORIGIN_DIR}/config.h.in ${CMAKE_CURRENT_BINARY_DIR}/config.h)

# the bindings include <liborigin/OriginFile.h>, as installed headers are named
file(COPY ${LIBORIGIN_DIR}/OriginObj.h ${LIBORIGIN_DIR}/OriginFile.h ${LIBORIGIN_DIR}/OriginParser.h
     ${LIBORIGIN_DIR}/tree.hh DESTINATION ${CMAKE_CURRENT_BINARY_DIR}/include/liborigin)

add_library(origin STATIC
    ${LIBORIGIN_DIR}/OriginFile.cpp
    ${LIBORIGIN_DIR}/OriginParser.cpp
    ${LIBORIGIN_DIR}/OriginAnyParser.cpp)
target_include_directories(origin
    PRIVATE ${CMAKE_CURRENT_BINARY_DIR}
    PUBLIC ${LIBORIGIN_DIR} ${CMAKE_CURRENT_BINARY_DIR}/include)
if(MSVC)
    target_compile_options(origin PRIVATE /EHsc /wd4456 /wd4458)
    target_compile_definitions(origin PRIVATE _CRT_SECURE_NO_WARNINGS
                               _SILENCE_CXX17_OLD_ALLOCATOR_MEMBERS_DEPRECATION_WARNING)
endif()

# --- the Python module
find_package(Python REQUIRED COMPONENTS Interpreter Development.Module)
# pybind11 of the Python building this (pip's build environment), not an older one of the system, e.g. in /usr/local,
# which CMake would find first through PATH
execute_process(COMMAND "${Python_EXECUTABLE}" -c "import pybind11; print(pybind11.get_cmake_dir())"
                OUTPUT_VARIABLE _pybind11_dir OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET RESULT_VARIABLE _pybind11_r)
if(_pybind11_r EQUAL 0 AND EXISTS "${_pybind11_dir}")
    set(pybind11_DIR "${_pybind11_dir}")
endif()
find_package(pybind11 CONFIG REQUIRED)
message(STATUS "pybind11 ${pybind11_VERSION}: ${pybind11_DIR}")
if(pybind11_VERSION VERSION_LESS 2.13)
    message(FATAL_ERROR "pybind11 ${pybind11_VERSION} (${pybind11_DIR}) is too old: 2.13 or later")
endif()
pybind11_add_module(_liborigin MODULE bindings/_liborigin.cpp)
# pybind11's and Python's headers as -I, not -isystem: searched before any -I of CXXFLAGS or CPATH, which may name an
# older pybind11 (/usr/local/include)
set_target_properties(_liborigin PROPERTIES NO_SYSTEM_FROM_IMPORTED ON)
target_link_libraries(_liborigin PRIVATE origin)
if(MSVC)
    target_compile_options(_liborigin PRIVATE /bigobj)
endif()
install(TARGETS _liborigin DESTINATION liborigin)

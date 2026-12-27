cmake_minimum_required(VERSION 3.24)
project(KinetiqResidency LANGUAGES CXX)
foreach(input CORE CORE_BUILD SPATIALDB MUTSEA STORM)
  if(NOT IS_DIRECTORY "${${input}}")
    message(FATAL_ERROR "Provide -D${input}=<absolute directory>")
  endif()
endforeach()
find_package(CURL REQUIRED)
find_package(SQLite3 REQUIRED)
if(NOT TARGET SQLite3::SQLite3)
  add_library(SQLite3::SQLite3 ALIAS SQLite::SQLite3)
endif()
add_executable(residence bridge.cpp
  "${STORM}/src/genesis/procedural.cpp"
  "${SPATIALDB}/native/src/spatial.cpp"
  "${MUTSEA}/native/src/shadow.cpp")
target_compile_features(residence PRIVATE cxx_std_23)
target_compile_options(residence PRIVATE -ffp-contract=off -fno-fast-math)
target_include_directories(residence PRIVATE "${STORM}/include"
  "${SPATIALDB}/native/include" "${MUTSEA}/native/include")
foreach(part core fvp native-sdk civilization agents worldline)
  target_include_directories(residence PRIVATE "${CORE}/${part}/include")
  target_link_directories(residence PRIVATE "${CORE_BUILD}/${part}")
endforeach()
target_link_libraries(residence PRIVATE finalverse_anima finalverse_civilization
  finalverse_conductor finalverse_worldline finalverse_sdk finalverse_fvp
  finalverse_core SQLite3::SQLite3 CURL::libcurl)

add_executable(cohort cohort.cpp)
target_compile_features(cohort PRIVATE cxx_std_23)
foreach(part core fvp civilization)
  target_include_directories(cohort PRIVATE "${CORE}/${part}/include")
  target_link_directories(cohort PRIVATE "${CORE_BUILD}/${part}")
endforeach()
target_link_libraries(cohort PRIVATE finalverse_anima finalverse_civilization finalverse_fvp finalverse_core CURL::libcurl)

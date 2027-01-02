# Compile the production overlays in place of their earlier Host versions.
get_filename_component(work "${CMAKE_CURRENT_LIST_DIR}/work" ABSOLUTE)
set(active "${work}/Release140")
set(shared "${work}/Release136")
set(host "${work}/SingleROM/Host/runtime/src")
get_target_property(units runtime SOURCES)
list(FILTER units EXCLUDE REGEX "/(dump|sdl|fusion|fs|uds|kernel|mods|air|gpu|remaster)\\.cpp$")
set_property(TARGET runtime PROPERTY SOURCES "${units}")
target_sources(runtime PRIVATE
  "${shared}/dump.cpp" "${active}/sdl.cpp" "${shared}/fusion.cpp"
  "${shared}/fs.cpp" "${shared}/kernel.cpp" "${shared}/mods.cpp" "${active}/gpu.cpp"
  "${work}/BlastersOnline/Integrated/air.cpp" "${work}/BlastersOnline/Integrated/uds.cpp"
  "${active}/remaster.cpp")
target_include_directories(runtime PRIVATE
  "${active}" "${shared}" "${work}/PadEightV2" "${host}/frontend" "${work}/BlastersOnline" "${host}/hle"
  "${host}/net" "${host}/kernel" "${host}/video/gpu" "${host}/video" "${work}/Release120")
find_package(SPNG CONFIG REQUIRED)
target_link_libraries(runtime PUBLIC spng::spng)
set_target_properties(clockwork PROPERTIES OUTPUT_NAME Engine)

cmake_minimum_required(VERSION 3.25)
project(TimoxMix3WarmChannel VERSION 0.1.0 LANGUAGES C CXX)
if(NOT WIN32 OR NOT CMAKE_SIZEOF_VOID_P EQUAL 8)
  message(FATAL_ERROR "Initial target: Windows x64 only")
endif()
set(FAUST_EXECUTABLE "" CACHE FILEPATH "Faust 2.95.5 executable")
set(FAUST_INCLUDE "" CACHE PATH "Faust include directory")
set(FAUST_LIB "" CACHE PATH "Faust library directory containing stdfaust.lib")
set(SCDSP_ROOT "" CACHE PATH "Pinned SC-DSP checkout")
set(JUCE_ROOT "" CACHE PATH "Pinned JUCE checkout")
foreach(path IN ITEMS FAUST_EXECUTABLE FAUST_INCLUDE FAUST_LIB SCDSP_ROOT JUCE_ROOT)
  if(NOT EXISTS "${${path}}")
    message(FATAL_ERROR "Missing ${path}: ${${path}}")
  endif()
endforeach()
set(DSP "${SCDSP_ROOT}/Mix3/WarmChannel.dsp")
set(GENERATED "${CMAKE_CURRENT_BINARY_DIR}/generated")
file(MAKE_DIRECTORY "${GENERATED}")
add_custom_command(OUTPUT "${GENERATED}/WarmDSP.hpp"
  COMMAND "${FAUST_EXECUTABLE}" -I "${FAUST_LIB}" -lang cpp -single -cn WarmDSP
          "${DSP}" -o "${GENERATED}/WarmDSP.hpp"
  DEPENDS "${DSP}" VERBATIM)
add_custom_target(warm_faust DEPENDS "${GENERATED}/WarmDSP.hpp")
add_subdirectory("${JUCE_ROOT}" juce)
juce_add_plugin(TimoxWarmChannel
  COMPANY_NAME "Timox"
  COMPANY_WEBSITE "https://timox.github.io"
  BUNDLE_ID "org.timox.mix3warmchannel"
  PLUGIN_MANUFACTURER_CODE TmxA
  PLUGIN_CODE MwC1
  PRODUCT_NAME "Timox Mix3 Warm Channel"
  DESCRIPTION "SC-DSP Mix3 Warm Channel"
  IS_SYNTH FALSE NEEDS_MIDI_INPUT FALSE NEEDS_MIDI_OUTPUT FALSE IS_MIDI_EFFECT FALSE
  COPY_PLUGIN_AFTER_BUILD FALSE
  VST3_CATEGORIES Fx EQ
  FORMATS VST3)
target_sources(TimoxWarmChannel PRIVATE Processor.cpp Editor.cpp)
target_include_directories(TimoxWarmChannel PRIVATE "${GENERATED}" "${FAUST_INCLUDE}")
add_dependencies(TimoxWarmChannel warm_faust)
target_compile_features(TimoxWarmChannel PRIVATE cxx_std_17)
target_compile_definitions(TimoxWarmChannel PUBLIC JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0 JUCE_DISPLAY_SPLASH_SCREEN=0 JUCE_REPORT_APP_USAGE=0)
target_link_libraries(TimoxWarmChannel PRIVATE juce::juce_audio_utils juce::juce_dsp juce::juce_recommended_config_flags)
if(MSVC)
  target_compile_options(TimoxWarmChannel PRIVATE /fp:precise)
endif()
enable_testing()
add_executable(warm_dsp_test DspTest.cpp)
add_dependencies(warm_dsp_test warm_faust)
target_include_directories(warm_dsp_test PRIVATE "${GENERATED}" "${FAUST_INCLUDE}")
target_compile_features(warm_dsp_test PRIVATE cxx_std_17)
add_test(NAME faust_render COMMAND warm_dsp_test)
juce_add_console_app(warm_host_test PRODUCT_NAME "Mix3 VST3 smoke test")
target_sources(warm_host_test PRIVATE HostTest.cpp)
target_compile_features(warm_host_test PRIVATE cxx_std_17)
target_compile_definitions(warm_host_test PRIVATE JUCE_PLUGINHOST_VST3=1 JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
target_link_libraries(warm_host_test PRIVATE juce::juce_audio_utils juce::juce_recommended_config_flags)
add_dependencies(warm_host_test TimoxWarmChannel_VST3)
add_test(NAME vst3_host COMMAND warm_host_test "${CMAKE_CURRENT_BINARY_DIR}/TimoxWarmChannel_artefacts/$<CONFIG>/VST3/Timox Mix3 Warm Channel.vst3")

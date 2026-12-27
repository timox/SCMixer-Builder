// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <juce_audio_processors/juce_audio_processors.h>
#include "Dsp.hpp"
#include <atomic>

class WarmProcessor final : public juce::AudioProcessor {
public:
    WarmProcessor();
    void prepareToPlay(double,int) override;
    void releaseResources() override { ready=false; }
    void processBlock(juce::AudioBuffer<float>&,juce::MidiBuffer&) override;
    bool isBusesLayoutSupported(const BusesLayout&) const override;
    const juce::String getName() const override { return "Timox Mix3 Warm Channel"; }
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    bool isMidiEffect() const override { return false; }
    double getTailLengthSeconds() const override { return 0.; }
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int) override {}
    const juce::String getProgramName(int) override { return {}; }
    void changeProgramName(int,const juce::String&) override {}
    bool hasEditor() const override { return true; }
    juce::AudioProcessorEditor* createEditor() override;
    void getStateInformation(juce::MemoryBlock&) override;
    void setStateInformation(const void*,int) override;

    juce::AudioProcessorValueTreeState state;
    std::array<std::atomic<float>*,6> raw{};
    std::array<std::atomic<float>,2> peak{};
    std::atomic<double> displayRate{48000.};
private:
    static juce::AudioProcessorValueTreeState::ParameterLayout layout();
    warm::Dsp dsp;
    juce::AudioBuffer<float> input,output;
    int capacity=0;
    bool ready=false;
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(WarmProcessor)
};

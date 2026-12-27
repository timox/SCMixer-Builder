// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "Processor.hpp"
#include <juce_gui_basics/juce_gui_basics.h>

class WarmEditor final : public juce::AudioProcessorEditor, private juce::Timer {
    class Controls final : public juce::LookAndFeel_V4 {
    public:
        void drawRotarySlider(juce::Graphics&,int,int,int,int,float,float,float,juce::Slider&) override;
        void drawLinearSlider(juce::Graphics&,int,int,int,int,float,float,float,juce::Slider::SliderStyle,juce::Slider&) override;
    };
    class FilterGraph final : public juce::Component {
    public:
        explicit FilterGraph(WarmProcessor& p):processor(p){setMouseCursor(juce::MouseCursor::LeftRightResizeCursor);}
        ~FilterGraph() override {finish();}
        void paint(juce::Graphics&) override;
        void mouseDown(const juce::MouseEvent&) override;
        void mouseDrag(const juce::MouseEvent&) override;
        void mouseUp(const juce::MouseEvent&) override {finish();}
    private:
        WarmProcessor& processor;
        int active=-1;
        juce::Rectangle<float> plot() const;
        double maxFreq() const;
        float xFor(double) const;
        float yFor(double) const;
        juce::Point<float> marker(int) const;
        void finish();
    };
    WarmProcessor& processor;
    Controls look;
    FilterGraph graph;
    std::array<juce::Slider,6> sliders;
    std::array<std::unique_ptr<juce::AudioProcessorValueTreeState::SliderAttachment>,6> attachments;
    void timerCallback() override {graph.repaint();repaint(798,38,100,450);}
public:
    explicit WarmEditor(WarmProcessor&);
    ~WarmEditor() override;
    void paint(juce::Graphics&) override;
    void resized() override;
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(WarmEditor)
};

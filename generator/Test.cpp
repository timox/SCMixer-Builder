// SPDX-License-Identifier: GPL-3.0-or-later
#define STUDIO_TEST
#include "Plugin.cpp"
#include "public.sdk/source/common/memorystream.h"
#include "public.sdk/source/vst/hosting/parameterchanges.h"
#include <iostream>
#include <numbers>

int main()
{
    Processor processor;
    if (processor.initialize(nullptr) != kResultOk)
        return 1;
    constexpr int frames = 197;
    for (int rate : {44100, 48000, 96000}) {
        const bool key = aux && rate != 44100;
        if (aux && processor.activateBus(kAudio, kInput, 1, key) != kResultOk)
            return 9;
        ProcessSetup setup{kRealtime, kSample32, frames, double(rate)};
        if (processor.setupProcessing(setup) != kResultOk || processor.setActive(true) != kResultOk)
            return 2;
        float source[channels][frames], result[channels][frames]{}, ref[channels][frames]{};
        float *in[graph::inputCount]{}, *out[channels]{};
        for (int c = 0; c < channels; ++c) {
            in[c] = source[c];
            out[c] = result[c];
            for (int i = 0; i < frames; ++i)
                source[c][i] = 0.1f * std::sin((i + 1) * (c + 1) * 0.11f);
        }
        AudioBusBuffers input[1 + aux]{}, output{};
        input[0].numChannels = output.numChannels = channels;
        input[0].channelBuffers32 = in;
        output.channelBuffers32 = out;
        float side[frames];
        std::fill_n(side, frames, 0.9f);
        float *keyChannel = side;
        if constexpr (aux) {
            input[1].numChannels = 1;
            input[1].channelBuffers32 = key ? &keyChannel : nullptr;
        }
        ParameterChanges changes(count + 1);
        int32 index;
        auto bypass = changes.addParameterData(0, index);
        bypass->addPoint(0, 0, index);
        bypass->addPoint(153, 1, index);
        graph::Values values;
        for (int i = 0; i < count; ++i) {
            auto &c = graph::controls[i];
            if (std::strcmp(graph::values[c.value].control, "bypass") == 0) {
                changes.addParameterData(tags[i], index)->addPoint(0, 0, index);
                values.at(c.value) = 0;
            }
        }
        ProcessData d;
        d.numInputs = 1 + aux;
        d.numOutputs = 1;
        d.inputs = input;
        d.outputs = &output;
        d.numSamples = frames;
        d.inputParameterChanges = &changes;
        if (processor.process(d) != kResultOk)
            return 3;
        graph::Executor executor(values, rate);
        float transport[3]{};
        for (int start = 0; start < 153; start += graph::Frames) {
            float *x[graph::inputCount]{};
            float *y[channels]{};
            for (int c = 0; c < channels; ++c) {
                x[c] = source[c] + start;
                y[c] = ref[c] + start;
            }
            if constexpr (aux)
                x[channels] = key ? side + start : nullptr;
            if (!executor.process(x, y, channels, std::min(graph::Frames, 153 - start), transport))
                return 4;
        }
        double energy = 0;
        for (int c = 0; c < channels; ++c)
            for (int i = 0; i < frames; ++i) {
                float expected = i < 153 ? ref[c][i] : source[c][i];
                if (!std::isfinite(result[c][i]) || !std::isfinite(expected)
                    || std::abs(result[c][i] - expected) > 1e-5f)
                    return 5;
                if (i < 153)
                    energy += result[c][i] * result[c][i];
            }
        std::cout << rate << " Hz, energy " << energy << "\n";
        MemoryStream stream;
        if (processor.getState(&stream) != kResultOk)
            return 6;
        stream.seek(0, IBStream::kIBSeekSet, nullptr);
        Controller controller;
        if (controller.initialize(nullptr) != kResultOk || controller.setComponentState(&stream) != kResultOk
            || controller.getParamNormalized(0) != 1)
            return 7;
        // A separate published identity has wider normalized domains. Exercise
        // their exact endpoints via VST3 automation and prove no output ceiling.
        if (std::strcmp(MODEL_NAME, "LowEnd Extended") == 0) {
            ParameterChanges extreme(count + 1);
            extreme.addParameterData(0, index)->addPoint(0, 0, index);
            int found = 0;
            for (int i = 0; i < count; ++i) {
                const auto &c = graph::controls[i];
                const char *name = graph::values[c.value].control;
                if (std::strcmp(name, "punch") == 0 || std::strcmp(name, "sustain") == 0) {
                    if (controller.normalizedParamToPlain(tags[i], 0) != -36 ||
                        controller.normalizedParamToPlain(tags[i], 1) != 36)
                        return 10;
                    extreme.addParameterData(tags[i], index)->addPoint(0, 1, index);
                    ++found;
                } else if (std::strcmp(name, "ratio") == 0) {
                    if (controller.normalizedParamToPlain(tags[i], 0) != 1 ||
                        controller.normalizedParamToPlain(tags[i], 1) != 100)
                        return 11;
                    extreme.addParameterData(tags[i], index)->addPoint(0, 0, index);
                    ++found;
                } else if (std::strcmp(name, "crossover") == 0 || std::strcmp(name, "mix") == 0) {
                    extreme.addParameterData(tags[i], index)->addPoint(0, 1, index);
                    ++found;
                } else if (std::strcmp(name, "threshold") == 0) {
                    if (controller.normalizedParamToPlain(tags[i], 0) != -72 ||
                        controller.normalizedParamToPlain(tags[i], 1) != 0)
                        return 12;
                    ++found;
                }
            }
            if (found != 6)
                return 13;
            double peak = 0;
            d.inputParameterChanges = &extreme;
            for (int n = 0; n < 2 * rate; n += frames) {
                for (int c = 0; c < channels; ++c)
                    for (int i = 0; i < frames; ++i)
                        source[c][i] = float(0.1 * std::sin(2 * std::numbers::pi * 40 * (n + i) / rate));
                if (processor.process(d) != kResultOk)
                    return 14;
                d.inputParameterChanges = nullptr;
                if (n >= rate)
                    for (int c = 0; c < channels; ++c)
                        for (int i = 0; i < frames; ++i) {
                            if (!std::isfinite(result[c][i]))
                                return 15;
                            peak = std::max(peak, double(std::abs(result[c][i])));
                        }
            }
            std::cout << rate << " Hz, LowEnd Extended automated peak " << peak << "\n";
            if (!(peak > 5))
                return 16;
        }
        controller.terminate();
        // Restore the state saved before the extra test; the next sample rate
        // must start with the same model values as the ordinary graph oracle.
        stream.seek(0, IBStream::kIBSeekSet, nullptr);
        if (processor.setState(&stream) != kResultOk)
            return 8;
        processor.setActive(false);
    }
    processor.terminate();
}

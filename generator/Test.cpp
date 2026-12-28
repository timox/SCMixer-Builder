// SPDX-License-Identifier: GPL-3.0-or-later
#define STUDIO_TEST
#include "Plugin.cpp"
#include "public.sdk/source/common/memorystream.h"
#include "public.sdk/source/vst/hosting/parameterchanges.h"
#include <iostream>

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
        controller.terminate();
        stream.seek(0, IBStream::kIBSeekSet, nullptr);
        if (processor.setState(&stream) != kResultOk)
            return 8;
        processor.setActive(false);
    }
    processor.terminate();
}

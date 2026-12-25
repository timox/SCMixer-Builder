// Time the release DLL through the same ABI as the Windows console.
#include "Audio.h"
#include <chrono>
#include <cstdio>
#include <cmath>
#include <cstdint>
#include <vector>

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    __builtin_cpu_init();
    if (std::string(argv[1]) != "x64" && !__builtin_cpu_supports("fma")) return 77;
    if (std::string(argv[1]) == "avx2" && !__builtin_cpu_supports("avx2")) return 77;
    auto lib = LoadLibraryA(("mix-" + std::string(argv[1]) + ".dll").c_str());
    auto create = lib ? reinterpret_cast<Factory>(GetProcAddress(lib, "createAudioFrames")) : nullptr;
    if (!create) return 3;
    constexpr int frames = 64, perSecond = 48000 / frames;
    const int blocks = std::atoi(argv[2]) * perSecond, trials = std::atoi(argv[3]);
    std::vector<int16_t> pcm(48000 * graph::inputCount);
    auto file = std::fopen("input.pcm", "rb");
    if (!file || std::fread(pcm.data(), sizeof(int16_t), pcm.size(), file) != pcm.size()) return 4;
    std::fclose(file);
    std::vector<double> us(blocks);
    float input[graph::inputCount][frames], output[graph::outputCount][frames];
    using Clock = std::chrono::steady_clock;
    for (int trial = 0; trial < trials; ++trial) {
        Data data{};
        data.event = CreateEvent(nullptr, FALSE, FALSE, nullptr);
        auto audio = create(&data);
        if (!data.event || !audio) return 5;
        double energy = 0;
        for (int i = -perSecond; i < blocks; ++i) {
            for (int c = 0; c < graph::inputCount; ++c)
                for (int j = 0; j < frames; ++j)
                    input[c][j] = pcm[(((i+perSecond)%perSecond)*frames+j)*graph::inputCount+c]/32768.f;
            data.pending.store(false);
            auto before = Clock::now();
            audio->process(input, output, 0, frames);
            auto after = Clock::now();
            if (i < 0) continue;
            us[i] = std::chrono::duration<double, std::micro>(after-before).count();
            for (auto &channel : output)
                for (float x : channel) energy += double(x)*x;
        }
        audio->destroy();
        CloseHandle(data.event);
        if (!std::isfinite(energy) || energy < 1e-12) return 6;
        for (double t : us) std::printf("%.3f\n", t);
    }
}

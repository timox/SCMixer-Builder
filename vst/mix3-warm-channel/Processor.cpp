// SPDX-License-Identifier: GPL-3.0-only
#include "Processor.hpp"
#include "Editor.hpp"

juce::AudioProcessorValueTreeState::ParameterLayout WarmProcessor::layout() {
    juce::AudioProcessorValueTreeState::ParameterLayout result;
    for(const auto& p:warm::params) {
        juce::NormalisableRange<float> range(p.lo,p.hi,p.step);
        if(p.hz) {
            range=juce::NormalisableRange<float>(p.lo,p.hi,
                [](float lo,float hi,float t){return lo*std::pow(hi/lo,t);},
                [](float lo,float hi,float v){return std::log(v/lo)/std::log(hi/lo);},
                [](float lo,float hi,float v){return std::clamp(std::round(v),lo,hi);});
        }
        result.add(std::make_unique<juce::AudioParameterFloat>(
            juce::ParameterID{p.id,1},p.label,range,p.def,
            juce::AudioParameterFloatAttributes{}.withLabel(p.hz?"Hz":"dB")));
    }
    return result;
}
WarmProcessor::WarmProcessor()
    : AudioProcessor(BusesProperties().withInput("Input",juce::AudioChannelSet::stereo(),true)
                                     .withOutput("Output",juce::AudioChannelSet::stereo(),true)),
      state(*this,nullptr,"Mix3WarmChannel",layout()) {
    for(size_t i=0;i<raw.size();++i)raw[i]=state.getRawParameterValue(warm::params[i].id);
    static_assert(std::atomic<float>::is_always_lock_free);
    setLatencySamples(0);
}
bool WarmProcessor::isBusesLayoutSupported(const BusesLayout& l) const {
    // Mono uses the same left-channel DSP; no duplication into the output bus.
    const auto out=l.getMainOutputChannelSet();
    return l.getMainInputChannelSet()==out &&
           (out==juce::AudioChannelSet::mono()||out==juce::AudioChannelSet::stereo());
}
void WarmProcessor::prepareToPlay(double sr,int block) {
    ready=false;
    if(!std::isfinite(sr)||sr<8000||sr>384000)return;
    capacity=std::max(1,block);
    input.setSize(2,capacity);output.setSize(2,capacity);
    input.clear();output.clear();
    dsp.prepare(static_cast<int>(std::lround(sr)));
    for(size_t i=0;i<raw.size();++i)dsp.set(i,raw[i]->load(std::memory_order_relaxed));
    for(auto& p:peak)p.store(0,std::memory_order_relaxed);
    displayRate.store(sr,std::memory_order_relaxed);
    ready=true;
}
void WarmProcessor::processBlock(juce::AudioBuffer<float>& b,juce::MidiBuffer&) {
    juce::ScopedNoDenormals noDenormals;
    const int n=b.getNumSamples(), channels=b.getNumChannels();
    if(!ready||channels<1||channels>2){b.clear();return;}
    for(size_t i=0;i<raw.size();++i)dsp.set(i,raw[i]->load(std::memory_order_relaxed));
    std::array<float,2> maxima{};
    for(int offset=0;offset<n;) {
        const int count=std::min(capacity,n-offset);
        for(int ch=0;ch<2;++ch) {
            auto* dst=input.getWritePointer(ch);
            if(ch<channels) {
                const auto* src=b.getReadPointer(ch,offset);
                for(int s=0;s<count;++s)dst[s]=std::isfinite(src[s])?src[s]:0.f;
            }else std::fill_n(dst,count,0.f);
        }
        float* ins[]{input.getWritePointer(0),input.getWritePointer(1)};
        float* outs[]{output.getWritePointer(0),output.getWritePointer(1)};
        dsp.compute(count,ins,outs);
        for(int ch=0;ch<channels;++ch) {
            auto* dst=b.getWritePointer(ch,offset);
            for(int s=0;s<count;++s) {
                const float v=outs[ch][s];dst[s]=std::isfinite(v)?v:0.f;
                maxima[ch]=std::max(maxima[ch],std::abs(dst[s]));
            }
        }
        offset+=count;
    }
    // Output peak with release across blocks; editor consumes atomic snapshots only.
    const auto decay=std::exp(-float(n)/(float(displayRate.load(std::memory_order_relaxed))*.25f));
    for(size_t ch=0;ch<peak.size();++ch)
        peak[ch].store(std::max(maxima[ch],peak[ch].load(std::memory_order_relaxed)*decay),std::memory_order_relaxed);
}
void WarmProcessor::getStateInformation(juce::MemoryBlock& block) {
    if(auto xml=state.copyState().createXml())copyXmlToBinary(*xml,block);
}
void WarmProcessor::setStateInformation(const void* bytes,int size) {
    if(auto xml=getXmlFromBinary(bytes,size))
        if(xml->hasTagName(state.state.getType()))state.replaceState(juce::ValueTree::fromXml(*xml));
}
juce::AudioProcessorEditor* WarmProcessor::createEditor(){return new WarmEditor(*this);}
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter(){return new WarmProcessor();}

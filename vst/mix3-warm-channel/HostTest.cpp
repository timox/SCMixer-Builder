// SPDX-License-Identifier: GPL-3.0-only
#include <juce_audio_utils/juce_audio_utils.h>
#include <cmath>
#include <iostream>

int main(int argc,char** argv){
    using namespace juce;
    if(argc!=2)return 1;
    ScopedJuceInitialiser_GUI gui;
    AudioPluginFormatManager fm;
    fm.addDefaultFormats();
    AudioPluginFormat* vst=nullptr;
    for(int i=0;i<fm.getNumFormats();++i)if(fm.getFormat(i)->getName()=="VST3")vst=fm.getFormat(i);
    if(!vst)return 2;
    OwnedArray<PluginDescription> types;
    vst->findAllTypesForFile(types,String::fromUTF8(argv[1]));
    if(types.size()!=1){std::cerr<<"Plugin discovery failed\n";return 3;}
    String error;
    auto inst=fm.createPluginInstance(*types[0],48000,128,error);
    if(!inst){std::cerr<<error<<'\n';return 4;}
    auto* out=inst->getBus(false,0);auto* in=inst->getBus(true,0);
    if(!in||!out||in->getNumberOfChannels()!=2||out->getNumberOfChannels()!=2)return 5;
    AudioProcessorParameter* output=nullptr;
    for(auto* p:inst->getParameters())if(p->getName(64)=="Output")output=p;
    if(!output)return 6;
    auto render=[&](){
        inst->prepareToPlay(48000,128);
        AudioBuffer<float> data(2,128);MidiBuffer midi;
        double sum=0;
        for(int block=0;block<750;++block){
            for(int i=0;i<128;++i){data.setSample(0,i,float(.1*std::sin(MathConstants<double>::twoPi*990*(block*128+i)/48000.)));data.setSample(1,i,0);}
            inst->processBlock(data,midi);
            for(int i=0;i<128;++i){auto l=data.getSample(0,i),r=data.getSample(1,i);if(!std::isfinite(l)||!std::isfinite(r)||std::abs(r)>1e-6)return -1.;if(block>=375)sum+=double(l)*l;}
        }
        inst->releaseResources();return sum;
    };
    double neutral=render();
    if(neutral<=0||inst->getLatencySamples()!=0)return 7;
    // Output -12 dB maps to (-12+36)/42.
    output->setValueNotifyingHost(24.f/42.f);
    double reduced=render();
    if(reduced<=0||std::abs(10*std::log10(reduced/neutral)+12)>.15)return 8;
    MemoryBlock state;inst->getStateInformation(state);
    output->setValueNotifyingHost(36.f/42.f);
    inst->setStateInformation(state.getData(),int(state.getSize()));
    if(std::abs(output->getValue()-24.f/42.f)>.002)return 9;
    if(!inst->hasEditor())return 10;
    std::unique_ptr<AudioProcessorEditor> editor(inst->createEditorIfNeeded());
    if(!editor||editor->getWidth()<500||editor->getHeight()<200)return 11;
    std::cout<<"VST3 discovered, stereo audio, gain automation, state and editor OK\n";
}

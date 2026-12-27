// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
#include <faust/dsp/dsp.h>
#include <faust/gui/MapUI.h>
#include <faust/gui/meta.h>
#include "WarmDSP.hpp"

namespace warm {
struct Param { const char* id; const char* label; const char* ui; float lo,hi,def,step; bool hz; };
inline constexpr std::array<Param,6> params{{
    {"bassDb","Bass","BASS",-30,10,0,.1f,false},
    {"midDb","Mid","MID",-25,10,0,.1f,false},
    {"trebleDb","Treble","TREBLE",-30,10,0,.1f,false},
    {"hpHz","HP","HP",15,16000,15,1,true},
    {"lpHz","LP","LP",30,20000,20000,1,true},
    {"levelDb","Output","LEVEL",-36,6,0,.1f,false}
}};
inline float bounded(float v,const Param& p) noexcept {
    return std::isfinite(v) ? std::clamp(v,p.lo,p.hi) : p.def;
}
class Dsp {
    WarmDSP dsp;
    std::array<FAUSTFLOAT*,6> zones{};
public:
    Dsp() {
        MapUI ui; dsp.buildUserInterface(&ui);
        if(dsp.getNumInputs()!=2 || dsp.getNumOutputs()!=2 || ui.getParamsCount()!=6)
            throw std::runtime_error("unexpected Faust I/O contract");
        for(size_t i=0;i<params.size();++i) {
            zones[i]=ui.getParamZone(params[i].label);
            if(!zones[i]) throw std::runtime_error("missing Faust parameter");
        }
    }
    void prepare(int sr) { dsp.init(sr); }
    void set(size_t i,float v) noexcept { *zones[i]=bounded(v,params[i]); }
    void compute(int n,float** in,float** out) noexcept { dsp.compute(n,in,out); }
};
// Exact steady-state magnitude of Butterworth SVF high/low at the effective
// cutoffs from WarmChannel.dsp. Excludes EQ and output trim; no audio-thread work.
inline double filterDb(double f,double cutoff,bool hp,double sr) noexcept {
    if((hp && cutoff<=15)||(!hp && cutoff>=20000))return 0;
    constexpr double pi=3.14159265358979323846;
    cutoff=std::min(.45*sr,std::max(15.,cutoff));
    f=std::clamp(f,1.,.499*sr);
    double r=std::tan(pi*f/sr)/std::tan(pi*cutoff/sr);
    if(hp)r=1/r;
    return -10*std::log10(1+r*r*r*r);
}
inline double responseDb(double f,double hp,double lp,double sr) noexcept {
    return filterDb(f,hp,true,sr)+filterDb(f,lp,false,sr);
}
}

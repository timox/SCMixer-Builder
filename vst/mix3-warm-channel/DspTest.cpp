// SPDX-License-Identifier: GPL-3.0-only
#include "Dsp.hpp"
#include <iostream>
#include <vector>

double measure(int sr,double f,int param,float value,int block) {
    warm::Dsp dsp; dsp.prepare(sr);
    if(param>=0)dsp.set(size_t(param),value);
    constexpr double pi=3.14159265358979323846;
    std::vector<float> l(block),r(block),ol(block),orr(block);
    float* in[]{l.data(),r.data()}; float* out[]{ol.data(),orr.data()};
    double sumIn=0,sumOut=0;
    for(int offset=0;offset<sr*2;){
        int n=std::min(block,sr*2-offset);
        for(int i=0;i<n;++i){l[i]=float(.1*std::sin(2*pi*f*(offset+i)/sr));r[i]=0;}
        dsp.compute(n,in,out);
        for(int i=0;i<n;++i){
            if(!std::isfinite(ol[i])||!std::isfinite(orr[i])||std::abs(orr[i])>1e-8)throw std::runtime_error("nonfinite or stereo crosstalk");
            if(offset+i>=sr){sumIn+=double(l[i])*l[i];sumOut+=double(ol[i])*ol[i];}
        }
        offset+=n;
    }
    return 10*std::log10(sumOut/sumIn);
}
int main(){
    try{
        // Reference points from SC-DSP tests/mix3_render.py, steady state.
        struct Point{double f;int p;float v;double ref;};
        for(auto point:{Point{40,0,10,9.768},Point{990,1,-25,-19.202},Point{12000,2,10,8.822}}){
            const auto v=measure(48000,point.f,point.p,point.v,127);
            std::cout<<point.f<<" Hz: "<<v<<" dB (reference "<<point.ref<<")\n";
            if(std::abs(v-point.ref)>.15)return 1;
        }
        for(int sr:{44100,48000,96000}){
            const auto a=measure(sr,990,-1,0,64),b=measure(sr,990,-1,0,257);
            const auto gain=measure(sr,990,5,-12,64);
            const auto hp=measure(sr,100,3,700,127);
            if(std::abs(a)>.1||std::abs(a-b)>.001||std::abs(gain-a+12)>.1||hp>-25)return 2;
            std::cout<<sr<<" Hz: neutral "<<a<<" dB, output "<<gain<<" dB, HP "<<hp<<" dB\n";
        }
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 3;}
}

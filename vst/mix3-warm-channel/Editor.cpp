// SPDX-License-Identifier: GPL-3.0-only
#include "Editor.hpp"
using namespace juce;
namespace {
const Colour background(0xff171717), line(0xff999999), white(0xffeeeeee);
void label(Graphics& g,const String& s,Rectangle<int> r,float size,bool bold=false,Justification j=Justification::centred){
    g.setColour(white);g.setFont(Font(size,bold?Font::bold:Font::plain));g.drawText(s,r,j,false);
}
}
void WarmEditor::Controls::drawRotarySlider(Graphics& g,int x,int y,int w,int h,float pos,float start,float end,Slider& slider) {
    const auto centre=Point<float>(x+w*.5f,y+h*.5f);
    const float r=std::min(w,h)*.32f;
    const auto polar=[&](float a,float radius){return centre+Point<float>(std::sin(a)*radius,-std::cos(a)*radius);};
    for(int i=0;i<=36;++i){const float a=start+(end-start)*i/36.f;g.setColour(white);g.drawLine(Line<float>(polar(a,r+6),polar(a,r+(i%3==0?13:10))),i%3==0?1.5f:1.f);}
    const auto min=slider.getMinimum(),max=slider.getMaximum();
    auto tick=[&](double v,String t){const float a=start+(end-start)*float(slider.valueToProportionOfLength(v));auto p=polar(a,r+22);g.setColour(white);g.setFont(12.f);g.drawText(t,Rectangle<float>(p.x-22,p.y-8,44,16),Justification::centred,false);};
    if(min<0){for(int v=int(min);v<=int(max);v+=5)tick(v,v>0?"+"+String(v):String(v));}
    else {tick(min,String(int(min)));tick(max,String(int(max)));}
    Rectangle<float> disk(centre.x-r,centre.y-r,2*r,2*r);
    g.setGradientFill(ColourGradient(Colour(0xff393939),disk.getTopLeft(),Colour(0xff222222),disk.getBottomLeft(),false));g.fillEllipse(disk);
    g.setColour(Colour(0xff777777));g.drawEllipse(disk,1.4f);
    const auto a=start+pos*(end-start);g.setColour(white);g.drawLine(Line<float>(polar(a,r*.65f),polar(a,r-3)),3.5f);
}
void WarmEditor::Controls::drawLinearSlider(Graphics& g,int x,int y,int w,int h,float sliderPos,float,float,Slider::SliderStyle,Slider&) {
    const float cx=x+w*.62f;
    g.setColour(line);g.drawRoundedRectangle(cx-4,y,8.f,float(h),3.f,1.f);
    for(int v=6;v>=-36;v-=6){const float yy=y+(6-v)/42.f*h;g.setColour(white);g.setFont(13);g.drawText((v>0?"+":"")+String(v),Rectangle<float>(x,yy-9,cx-x-18,18),Justification::centredRight,false);g.drawLine(cx-15,yy,cx-7,yy,1.f);}
    g.setColour(Colour(0xff888888));g.fillRect(cx-20.f,sliderPos-10.f,40.f,20.f);g.setColour(white);g.drawRect(cx-20.f,sliderPos-10.f,40.f,20.f,1.f);g.fillRect(cx-20.f,sliderPos-1.f,40.f,2.f);
}
Rectangle<float> WarmEditor::FilterGraph::plot() const {return getLocalBounds().toFloat().reduced(10,9).withTrimmedLeft(41).withTrimmedBottom(19);}
double WarmEditor::FilterGraph::maxFreq() const {return std::min(20000.,.499*processor.displayRate.load());}
float WarmEditor::FilterGraph::xFor(double f) const {auto a=plot();return a.getX()+a.getWidth()*float(std::clamp(std::log(f/15.)/std::log(maxFreq()/15.),0.,1.));}
float WarmEditor::FilterGraph::yFor(double db) const {auto a=plot();return a.getY()+a.getHeight()*float((3-std::clamp(db,-30.,3.))/33);}
Point<float> WarmEditor::FilterGraph::marker(int i) const {
    double f=processor.raw[size_t(i)]->load();
    return {xFor(f),yFor(warm::responseDb(std::min(f,maxFreq()),processor.raw[3]->load(),processor.raw[4]->load(),processor.displayRate.load()))};
}
void WarmEditor::FilterGraph::paint(Graphics& g){
    auto a=plot();g.setColour(line);g.drawRect(a,0.8f);g.setFont(12.f);
    for(int db=0;db>=-30;db-=6){const float y=yFor(db);g.setColour(db==0?line:Colour(0xff444444));g.drawHorizontalLine(int(y),a.getX(),a.getRight());if(db%12==0){g.setColour(white);g.drawText(String(db)+" dB",Rectangle<float>(0,y-8,a.getX()-5,16),Justification::centredRight,false);}}
    for(int base=10;base<=10000;base*=10)for(int m=1;m<=9;++m){int f=base*m;if(f<15||f>maxFreq())continue;g.setColour(m==1?line:Colour(0xff444444));g.drawVerticalLine(int(xFor(f)),a.getY(),a.getBottom());}
    for(double f:{20.,100.,1000.,10000.,20000.})if(f<=maxFreq()){const auto x=xFor(f);g.setColour(white);g.drawText(f>=1000?String(int(f/1000))+" kHz":String(int(f))+" Hz",Rectangle<float>(std::clamp(x-24,a.getX(),a.getRight()-48),a.getBottom()+2,48,17),Justification::centred,false);}
    Path path;
    double hp=processor.raw[3]->load(),lp=processor.raw[4]->load(),sr=processor.displayRate.load();
    for(int i=0;i<=320;++i){double f=15*std::pow(maxFreq()/15.,i/320.);auto x=xFor(f);auto y=yFor(warm::responseDb(f,hp,lp,sr));if(i==0)path.startNewSubPath(x,y);else path.lineTo(x,y);}
    g.setColour(white);g.strokePath(path,PathStrokeType(1.7f));
    for(int i:{3,4}){auto p=marker(i);g.setColour(white);g.fillEllipse(p.x-5,p.y-5,10,10);g.setColour(background);g.drawEllipse(p.x-5,p.y-5,10,10,1.f);g.setColour(white);g.setFont(Font(12,Font::bold));g.drawText(i==3?"HP":"LP",Rectangle<float>(std::clamp(p.x-14,a.getX(),a.getRight()-28),std::max(a.getY(),p.y-21),28,15),Justification::centred,false);}
}
void WarmEditor::FilterGraph::mouseDown(const MouseEvent& e){
    finish();auto p=e.position;active=p.getDistanceFrom(marker(3))<=p.getDistanceFrom(marker(4))?3:4;
    processor.state.getParameter(warm::params[size_t(active)].id)->beginChangeGesture();
    mouseDrag(e);
}
void WarmEditor::FilterGraph::mouseDrag(const MouseEvent& e){
    if(active<0)return;auto a=plot();const auto& spec=warm::params[size_t(active)];auto* p=processor.state.getParameter(spec.id);
    float t=std::clamp((e.position.x-a.getX())/a.getWidth(),0.f,1.f);
    double f=15.*std::pow(maxFreq()/15.,t);
    // LP bypass remains accessible even on hosts with a lower Nyquist.
    if(t>=1.f && active==4)f=spec.hi;
    p->setValueNotifyingHost(p->convertTo0to1(warm::bounded(float(std::round(f)),spec)));
    repaint();
}
void WarmEditor::FilterGraph::finish(){if(active>=0){processor.state.getParameter(warm::params[size_t(active)].id)->endChangeGesture();active=-1;}}
WarmEditor::WarmEditor(WarmProcessor& p):AudioProcessorEditor(p),processor(p),graph(p){
    for(size_t i=0;i<sliders.size();++i){
        auto& s=sliders[i];const auto& spec=warm::params[i];
        s.setName(spec.ui);s.setLookAndFeel(&look);s.setSliderStyle(i==5?Slider::LinearVertical:Slider::RotaryHorizontalVerticalDrag);
        s.setRotaryParameters(MathConstants<float>::pi*1.25f,MathConstants<float>::pi*2.75f,true);
        s.setTextBoxStyle(Slider::TextBoxBelow,false,95,25);s.setColour(Slider::textBoxTextColourId,white);s.setColour(Slider::textBoxBackgroundColourId,background);s.setColour(Slider::textBoxOutlineColourId,line);
        s.setTextValueSuffix(spec.hz?" Hz":" dB");s.setDoubleClickReturnValue(true,spec.def);
        addAndMakeVisible(s);attachments[i]=std::make_unique<AudioProcessorValueTreeState::SliderAttachment>(p.state,spec.id,s);
    }
    addAndMakeVisible(graph);setSize(900,490);startTimerHz(30);
}
WarmEditor::~WarmEditor(){stopTimer();for(auto& a:attachments)a.reset();for(auto& s:sliders)s.setLookAndFeel(nullptr);}
void WarmEditor::resized(){
    for(int i=0;i<3;++i)sliders[size_t(i)].setBounds(i*225+8,64,209,148);
    graph.setBounds(0,218,675,139);
    for(int i=0;i<2;++i)sliders[size_t(i+3)].setBounds(i*337+80,378,177,106);
    sliders[5].setBounds(686,67,103,333);
}
void WarmEditor::paint(Graphics& g){
    g.fillAll(background);g.setColour(line);g.drawRect(getLocalBounds(),1);
    label(g,"TIMOX",{12,0,110,36},29,true,Justification::centredLeft);
    g.drawVerticalLine(126,5,31);label(g,"MIX3 WARM CHANNEL",{137,0,440,36},21,false,Justification::centredLeft);
    label(g,"SCMixer SC-DSP",{746,0,146,36},12,false,Justification::centredRight);
    g.setColour(line);g.drawHorizontalLine(36,0,900);g.drawVerticalLine(675,36,490);g.drawVerticalLine(798,36,490);g.drawVerticalLine(225,36,218);g.drawVerticalLine(450,36,218);g.drawVerticalLine(337,357,490);g.drawHorizontalLine(218,0,675);g.drawHorizontalLine(357,0,675);
    for(int i=0;i<3;++i)label(g,warm::params[size_t(i)].ui,{i*225,41,225,25},19,true);
    label(g,"HP",{0,359,337,23},19,true);label(g,"LP",{337,359,338,23},19,true);label(g,"LEVEL",{676,41,122,25},19,true);
    for(int ch=0;ch<2;++ch){
        const int x=848+ch*21;
        label(g,ch?"R":"L",{x,44,16,19},14);
        float db=Decibels::gainToDecibels(processor.peak[size_t(ch)].load(),-80.f);
        for(int seg=0;seg<24;++seg){float threshold=-36.f+(23-seg)*36.f/23;g.setColour(db>=threshold?white:Colour(0xff393939));g.fillRect(x,73+seg*11,15,9);}
    }
    for(int db=0;db>=-36;db-=6)label(g,String(db),{803,65+int(-db*253/36.f),35,18},12,false,Justification::centredRight);
    label(g,"dBFS",{812,346,75,18},11);
}

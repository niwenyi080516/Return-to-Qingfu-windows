#pragma once
#include <cmath>
#include <algorithm>

// UE-independent functions are used DIRECTLY by the audio subsystem and by native/source conformance tests.
namespace QingfuAudioMath {
inline float Unit(float T){return std::clamp(T,0.f,1.f);}
inline float Ease(float T){T=Unit(T);return T*T*(3.f-2.f*T);}
inline float StepLengthM(float Speed,bool Low){
    const float WalkRun=.91f+(1.75f-.91f)*Ease((Speed-2.75f)/2.75f);
    return (Low?.58f:WalkRun)*(.38f+.62f*Ease(Speed/1.45f));
}
inline bool InPassage(double X,double Z,double FootY){
    constexpr double Portal=14.5,Mouth=14.5+3.*8.*.345+2.*1.3;
    const double Az=std::abs(Z);
    if(Az>=Mouth||(Az<Portal&&FootY>-.68))return false;
    const double K=Az>=Portal?0.:(1.+std::cos(3.14159265358979323846*Z/Portal))*.5;
    return std::abs(X-(-64.+2.38*K))<=2.4||std::abs(X-(43.3-2.38*K))<=2.4;
}
enum class EBank {Hard,Grass,Land,GrassLand,Asphalt,Rubber,HardRun,GrassRun};
struct FProfile { EBank Group; float Gain,Cut,Rate; };
inline FProfile Profile(int Surface,bool Land,float Speed,bool Low,float Impact){
    const bool Grass=Surface==1,Rubber=Surface==2,Asphalt=Surface==3,Fast=Speed>=4.35f&&!Low;
    const auto G=Land?(Grass?EBank::GrassLand:Rubber?EBank::Rubber:EBank::Land):
        Grass?(Fast?EBank::GrassRun:EBank::Grass):Rubber?EBank::Rubber:Asphalt?EBank::Asphalt:Fast?EBank::HardRun:EBank::Hard;
    const float Run=Unit((Speed-2.75f)/3.25f);
    const float Strength=Land?.66f+.17f*Unit(Impact):Low?.26f:.43f+.12f*Unit(Speed/2.75f)+.14f*Run;
    return {G,.5f*Strength*(Grass?.85f:Rubber?.80f:Asphalt?.92f:1.f),
        (Grass?11200.f:Rubber?3550.f:Asphalt?6200.f:11700.f)*(Low?.78f:1.f),
        (Land?.97f:Low?.965f:1.f+.025f*Run)*(Rubber?.98f:1.f)};
}
inline float DistanceGain(float DM,bool Self){
    return Self?1.f/(1.f+.075f*std::max(0.f,DM-1.75f)):DM>=22.f?0.f:.48f*Unit((22.f-DM)/5.f)/(1.f+.22f*std::max(0.f,DM-1.1f));
}
}

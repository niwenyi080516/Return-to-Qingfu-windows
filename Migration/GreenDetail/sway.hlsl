// Horizontal coordinates are stable across adjacent 1 m tiles. Distances in cm.
bool north=PosCm.y<0.0;
float baseZ=north?154.0:2.9;
float h=max(0.0,PosCm.z-baseZ);
float2 p=abs(PosCm.xy-(north?float2(-15500,-9200):float2(-14000,15000)));
float2 limits=north?float2(2450,4600):float2(3250,5300);
float edge=min(limits.x-p.x,limits.y-p.y);
float2 flag=abs(PosCm.xy-float2(-17600,-9200))-float2(320,560);
float clear=min(edge,max(flag.x,flag.y));
float live=smoothstep(1.,5.,clear)*(1.-smoothstep(245.,405.,distance(PosCm.xy,EyeCm.xy)));
// Short turf only flexes at its tips. No shadow invalidation on this layer.
float phase=dot(PosCm.xy,float2(.024,.013))+TSeconds*1.7;
float bend=h*h*.026*(sin(phase)+.37*sin(phase*2.13))*live;
return float3(bend,.36*bend,-(h+.65)*(1.-live));

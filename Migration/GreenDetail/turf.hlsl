// Web v1.22 pitch.ts, in Unreal centimetres. Match the existing two
// Windows turf pigments and apply the same paint to tips and roots.
bool north=PosCm.y<0.0;
float2 center=north?float2(-155,-92):float2(-140,150);
float2 size=north?float2(24.5,46):float2(32.5,53);
float2 q=PosCm.xy*.01-center, p=abs(q);
float distToPaint=min(abs(max(p.x-size.x,p.y-size.y)),p.y);
float radius=size.y*.17;
distToPaint=min(distToPaint,abs(length(p)-radius));
distToPaint=min(distToPaint,length(p)-.105);
float2 goal=float2(p.x,size.y-p.y);
float2 box=size*float2(.60,.32);
distToPaint=min(distToPaint,abs(max(goal.x-box.x,goal.y-box.y)));
distToPaint=min(distToPaint,abs(max(goal.x-size.x*.29,goal.y-size.y*.11)));
float pen=length(goal-float2(0,size.y*.215));
distToPaint=min(distToPaint,pen-.065);
distToPaint=min(distToPaint,max(abs(pen-radius),box.y-goal.y));
distToPaint=min(distToPaint,abs(length(size-p)-.87));
float paint=1.-smoothstep(.048,.067,distToPaint);
float row=smoothstep(-.088,.088,sin(q.y*25.13274123/size.y));
float3 col=lerp(float3(.021,.155,.020),float3(.036,.235,.028),row);
float2 g=goal*float2(.205,.37);
float wear=exp(-dot(g,g))+.48*exp(-dot(q,q)*.14);
col=lerp(col,float3(.18,.19,.065),wear*.25);
return lerp(col*Pigment*1.38,float3(.80,.83,.75)*(.6+.4*Pigment.g),paint);

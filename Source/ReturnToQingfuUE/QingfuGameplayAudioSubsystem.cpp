#include "QingfuGameplayAudioSubsystem.h"
#include "QingfuGameplayAudioMath.h"
#include "QingfuStudentAnim.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

DEFINE_LOG_CATEGORY_STATIC(LogQingfuAudio,Log,All);

namespace QingfuSound {
struct FGroup { const TCHAR* Id;int32 Count; };
static constexpr FGroup Groups[]={{TEXT("hard"),4},{TEXT("grass"),4},{TEXT("land"),2},{TEXT("grassLand"),2},{TEXT("asphalt"),4},{TEXT("rubber"),4},{TEXT("hardRun"),4},{TEXT("grassRun"),4}};
static FName Name(const FName Group,const int32 Take) {return FName(*FString::Printf(TEXT("QF_%s_%02d"),*Group.ToString(),Take));}
static FString Package(const FName Id){return TEXT("/Game/Qingfu/Audio/")+Id.ToString();}
static FSoftObjectPath Path(const FName Id){return FSoftObjectPath(Package(Id)+TEXT(".")+Id.ToString());}
static float S(float R){R=FMath::Clamp(R,0.f,1.f);return R*R*(3.f-2.f*R);}
static FVector Feet(ACharacter* C){return C->GetActorLocation()-FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());}

}

bool UQingfuGameplayAudioSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
    const UWorld* W=Cast<UWorld>(Outer);
    return W && (W->WorldType==EWorldType::Game||W->WorldType==EWorldType::PIE) && !FParse::Param(FCommandLine::Get(),TEXT("QingfuBench")) && Super::ShouldCreateSubsystem(Outer);
}
bool UQingfuGameplayAudioSubsystem::CampusMap() const
{
    const UWorld* W=GetWorld(); if(!W||W->GetNetMode()==NM_DedicatedServer)return false;
    const FString N=W->GetMapName();return N.Contains(TEXT("CampusDesktop"))||N.Contains(TEXT("NorthPlaza"));
}
void UQingfuGameplayAudioSubsystem::SetCompanionActor(ACharacter* C){if(Companion.Get()!=C){Companion=C;CompanionTrack=FGait{};}}
void UQingfuGameplayAudioSubsystem::SetMenuDucked(bool bIn){bDucked=bIn;NextBedSample=0.;}
void UQingfuGameplayAudioSubsystem::SetListenerSeated(bool bIn){bSeated=bIn;}
void UQingfuGameplayAudioSubsystem::SetCampusAudioLevels(float M,float A){
    Master=FMath::IsFinite(M)?FMath::Clamp(M,0.f,1.f):0.f;Wind=FMath::IsFinite(A)?FMath::Clamp(A,0.f,1.f):0.f;
    if(Master<=0){for(auto V:ActiveSteps)if(IsValid(V.Get()))V->Stop();ActiveSteps.Reset();}
    if(Master<=0||Wind<=0)StopBeds();
}
void UQingfuGameplayAudioSubsystem::SetFootstepsFromNotifies(ACharacter* C,bool bEnabled){if(!C)return;const TWeakObjectPtr<ACharacter> K(C);if(bEnabled)NotifyActors.Add(K);else NotifyActors.Remove(K);}

bool UQingfuGameplayAudioSubsystem::LoadField(){
    TArray<uint8> B;if(!FFileHelper::LoadFileToArray(B,*(FPaths::ProjectContentDir()/TEXT("CampusData/QingfuAudio.bin"))) || B.Num()<36 || FMemory::Memcmp(B.GetData(),"QFA1",4)!=0)return false;
    FMemoryReader R(B,true);R.Seek(4);uint32 W=0,H=0,S=0,N=0;double X=0,Z=0;R<<W<<H<<S<<X<<Z<<N;
    if(R.IsError()||W!=1616||H!=1987||S!=4||N!=1492||X!=-279.||FMath::Abs(Z+251.6)>1e-5)return false;
    const int32 Bytes=(int32(W)*int32(H)+3)/4;if(36+Bytes+12*int32(N)!=B.Num())return false;
    Width=W;Height=H;Resolution=S;MinX=X;MinZ=Z;PackedSurfaces.SetNumUninitialized(Bytes);R.Serialize(PackedSurfaces.GetData(),Bytes);
    for(uint32 I=0;I<N;I++){float Tx=0,Ty=0,Tz=0;R<<Tx<<Ty<<Tz;if(R.IsError()||!FMath::IsFinite(Tx)||!FMath::IsFinite(Ty)||!FMath::IsFinite(Tz))return false;
        const FIntPoint Cell(FMath::FloorToInt(Tx/18.f),FMath::FloorToInt(Tz/18.f));Canopy.FindOrAdd(Cell).Add(FVector(Tx,Tz,Ty));}
    return !R.IsError();
}
void UQingfuGameplayAudioSubsystem::StartRuntime(){
    bRuntimeStarted=true;OriginYOffset=GetWorld()->GetMapName().Contains(TEXT("NorthPlaza"))?5950.:0.;
    bDataOK=LoadField();if(!bDataOK)UE_LOG(LogQingfuAudio,Warning,TEXT("Missing or invalid staged QingfuAudio.bin; disabling native sound to avoid wrong surfaces."));
    if(!bDataOK)return;TArray<FSoftObjectPath> Paths;
    auto Add=[&Paths](FName Id){if(FPackageName::DoesPackageExist(QingfuSound::Package(Id)))Paths.Add(QingfuSound::Path(Id));};
    for(const auto& G:QingfuSound::Groups)for(int32 I=0;I<G.Count;I++)Add(QingfuSound::Name(G.Id,I));
    Add(FName(TEXT("QF_air")));Add(FName(TEXT("QF_leaves")));
    if(!Paths.Num()){UE_LOG(LogQingfuAudio,Warning,TEXT("No Qingfu SoundWave assets imported/cooked; subsystem silent."));return;}
    LoadHandle=UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths,FStreamableDelegate::CreateUObject(this,&UQingfuGameplayAudioSubsystem::BankLoaded));
}
void UQingfuGameplayAudioSubsystem::BankLoaded(){
    auto Add=[this](FName Id){if(USoundWave* W=Cast<USoundWave>(QingfuSound::Path(Id).ResolveObject()))Bank.Add(Id,W);};
    for(const auto& G:QingfuSound::Groups)for(int32 I=0;I<G.Count;I++)Add(QingfuSound::Name(G.Id,I));Add(FName(TEXT("QF_air")));Add(FName(TEXT("QF_leaves")));
    bReady=Bank.Num()>0;UE_LOG(LogQingfuAudio,Log,TEXT("Ready: %d/30 authored sounds; %d x %d foot material cells."),Bank.Num(),Width,Height);
}
int32 UQingfuGameplayAudioSubsystem::MaterialAt(const FVector& Pos,const FVector& ActorFeet) const{
    const double X=Pos.X/100.,Z=(Pos.Y-OriginYOffset)/100.;if(QingfuAudioMath::InPassage(X,Z,ActorFeet.Z/100.))return 0;
    const int32 C=FMath::Clamp(FMath::FloorToInt((X-MinX)*Resolution),0,Width-1),R=FMath::Clamp(FMath::FloorToInt((Z-MinZ)*Resolution),0,Height-1);
    const int32 K=R*Width+C;return PackedSurfaces.IsValidIndex(K/4)?((PackedSurfaces[K/4]>>((K&3)*2))&3):0;
}
USoundWave* UQingfuGameplayAudioSubsystem::NextTake(const FName& G,int32 N){
    FBag& Bag=Bags.FindOrAdd(G);if(!Bag.Remaining.Num()){
        for(int32 I=0;I<N;I++)if(Bank.Contains(QingfuSound::Name(G,I)))Bag.Remaining.Add(I);if(!Bag.Remaining.Num())return nullptr;
        for(int32 I=Bag.Remaining.Num()-1;I>0;I--)Bag.Remaining.Swap(I,FMath::RandRange(0,I));
        if(Bag.Remaining.Num()>1&&Bag.Remaining.Last()==Bag.Last)Bag.Remaining.Swap(0,Bag.Remaining.Num()-1);
    }Bag.Last=Bag.Remaining.Pop(EAllowShrinking::No);return Bank.FindRef(QingfuSound::Name(G,Bag.Last)).Get();
}
UAudioComponent* UQingfuGameplayAudioSubsystem::NewVoice(USoundWave* Wave,bool bSpatial,bool bTransient,const FVector& At,float Volume,float Pitch,float Cutoff){
    if(!Wave||!GetWorld()||Master<=0)return nullptr;UAudioComponent* V=NewObject<UAudioComponent>(this);
    V->bAutoActivate=false;V->bAutoDestroy=bTransient;V->bAllowSpatialization=bSpatial;
    V->bOverrideAttenuation=bSpatial;V->AttenuationOverrides.bAttenuate=false;V->AttenuationOverrides.bSpatialize=bSpatial;
    V->SetSound(Wave);V->SetVolumeMultiplier(Volume);V->SetPitchMultiplier(Pitch);
    V->RegisterComponentWithWorld(GetWorld());V->SetWorldLocation(At);
    V->SetLowPassFilterEnabled(true);V->SetLowPassFilterFrequency(Cutoff);V->Play(bTransient?0.f:FMath::FRandRange(0.f,FMath::Max(0.f,Wave->GetDuration()-.01f)));
    return V;
}
void UQingfuGameplayAudioSubsystem::Emit(ACharacter* C,FGait& Track,bool bSelf,bool bLand,bool bRight,float Speed,float Impact,const FVector* Socket){
    if(!C||!bReady||Master<=0||bDucked||(bSelf&&bSeated)||!C->GetCharacterMovement()->IsMovingOnGround())return;
    const FVector Feet=QingfuSound::Feet(C);const bool bLow=C->bIsCrouched;const float GaitRun=bLow?0.f:QingfuSound::S((Speed-2.75f)/2.75f);
    const float Advance=bLand?0.f:FMath::Lerp(.419f,.31f,GaitRun)*(.38f+.62f*QingfuSound::S(Speed/1.45f))*FMath::Min(1.f,Speed/.7f)*(bLow?.58f/.91f:1.f);
    FVector At=Socket?*Socket:Feet+C->GetActorForwardVector()*double(100.f*Advance)+C->GetActorRightVector()*double(bLand?0.f:(bRight?9.5f:-9.5f));
    At.Z=Feet.Z+3.5;const int32 S=MaterialAt(At,Feet);
    const auto Profile=QingfuAudioMath::Profile(S,bLand,Speed,bLow,Impact);
    const auto& G=QingfuSound::Groups[static_cast<int32>(Profile.Group)];
    const float D=float(FVector::Distance(Eye,At)*.01),Transfer=QingfuAudioMath::DistanceGain(D,bSelf);if(Transfer<.012f)return;
    const float Volume=Master*Profile.Gain*Transfer*FMath::FRandRange(.95f,1.f);
    const float Rate=Profile.Rate*FMath::FRandRange(.985f,1.015f);
    float Cut=Profile.Cut/(bSelf?1.f:1.f+.035f*D);
    if(!bSelf&&D>1.5f){
        // One trace per audible companion contact, never a trace per voice per frame.
        FCollisionQueryParams Query(SCENE_QUERY_STAT(QingfuFootOcclusion),false,C);
        if(const auto* PC=GetWorld()->GetFirstPlayerController())Query.AddIgnoredActor(PC->GetPawn());
        if(GetWorld()->LineTraceTestByChannel(Eye,At+FVector(0,0,85),ECC_Visibility,Query))
            Cut=FMath::Min(Cut,1750.f);
    }
    USoundWave* W=NextTake(FName(G.Id),G.Count);if(!W)return;
    ActiveSteps.RemoveAll([](const TObjectPtr<UAudioComponent>& V){return !IsValid(V.Get())||!V->IsPlaying();});
    if(ActiveSteps.Num()>=8){if(auto* Old=ActiveSteps[0].Get())Old->Stop();ActiveSteps.RemoveAt(0);}
    if(auto* V=NewVoice(W,true,true,At,Volume,Rate,Cut))ActiveSteps.Add(V);
}
void UQingfuGameplayAudioSubsystem::Advance(ACharacter* C,FGait& T,bool bSelf,float Dt){
    if(!C||!C->GetCharacterMovement()){T=FGait{};return;}
    auto* Move=C->GetCharacterMovement();const FVector Loc=C->GetActorLocation();const bool Ground=Move->IsMovingOnGround();
    const auto* Native=C->GetMesh()?Cast<UQingfuStudentAnim>(C->GetMesh()->GetAnimInstance()):nullptr;
    const uint32 Contact=Native?Native->ContactSerial:0;
    if(!T.bValid||T.Actor.Get()!=C){T=FGait{};T.Actor=C;T.bValid=true;T.Previous=Loc;T.bGround=Ground;T.LastContact=Contact;return;}
    const bool bNewContact=Contact!=T.LastContact;
    T.LastContact=Contact; // Consume even while ducked or seated. Never replay stale contacts.
    const float Dx=FVector::Dist2D(Loc,T.Previous)*.01;T.Previous=Loc;
    const bool Before=T.bGround;T.bGround=Ground;
    if(!Ground){T.FallSpeed=FMath::Max(T.FallSpeed,float(-C->GetVelocity().Z*.01));T.Phase=0;return;}
    const float Impact=T.FallSpeed;T.FallSpeed=0;
    if(Dt<.001f||Dt>.20f||Dx>3.f||bDucked||(bSelf&&bSeated)){T.Phase=0;return;}
    const float Speed=Dx/Dt;if(!Before&&Impact>3.f){T.LastLand=GetWorld()->GetTimeSeconds();Emit(C,T,bSelf,true,false,Speed,Impact/5.5f);return;}
    if(NotifyActors.Contains(TWeakObjectPtr<ACharacter>(C))||GetWorld()->GetTimeSeconds()-T.LastLand<.14)return;
    if(Native){
        if(!bNewContact||Native->GroundSpeedMps<=.08f||Native->GroundSpeedMps>=14.f)return;
        static const FName LeftFoot(TEXT("FootL")),RightFoot(TEXT("FootR"));
        const FName Bone=Native->bContactRight?RightFoot:LeftFoot;
        FVector Point;
        const bool HasBone=C->GetMesh()->DoesSocketExist(Bone);
        if(HasBone)Point=C->GetMesh()->GetSocketLocation(Bone);
        Emit(C,T,bSelf,false,Native->bContactRight,Native->GroundSpeedMps,0.f,HasBone?&Point:nullptr);
        return;
    }
    if(Speed<=.08f||Speed>14.f)return;
    const float Step=QingfuAudioMath::StepLengthM(Speed,C->bIsCrouched);
    T.Phase+=Dx/Step;if(T.Phase>=1.){T.Phase-=double(FMath::FloorToInt(T.Phase));T.bRight=!T.bRight;Emit(C,T,bSelf,false,T.bRight,Speed,0.f);}
}
void UQingfuGameplayAudioSubsystem::NotifyFootContact(ACharacter* C,FName Bone,bool bRight){
    if(!C||!bReady||!NotifyActors.Contains(TWeakObjectPtr<ACharacter>(C)))return;
    const bool bSelf=GetWorld()->GetFirstPlayerController() && GetWorld()->GetFirstPlayerController()->GetPawn()==C;
    if(!bSelf&&Companion.Get()!=C)return;
    FGait& T=bSelf?PlayerTrack:CompanionTrack;
    const float S=C->GetVelocity().Size2D()*.01f;const double Now=GetWorld()->GetTimeSeconds();
    if(S<=.08f||!C->GetCharacterMovement()->IsMovingOnGround()||!T.bGround||Now-T.LastLand<.16||Now-T.LastNotify<.10)return;
    T.LastNotify=Now;FVector P;bool bSocket=false;if(C->GetMesh()&&!Bone.IsNone()&&C->GetMesh()->DoesSocketExist(Bone)){P=C->GetMesh()->GetSocketLocation(Bone);bSocket=true;}
    Emit(C,T,bSelf,false,bRight,S,0.f,bSocket?&P:nullptr);
}
void UQingfuGameplayAudioSubsystem::SampleBed(const FVector& E,const FVector& Feet){
    // Same eighteen-metre neighbourhood and density kernel as campus-acoustics.ts. Travel through the road never makes the above-ground listener underground.
    const FVector P(E.X*.01,(E.Y-OriginYOffset)*.01,E.Z*.01);
    const FIntPoint Base(FMath::FloorToInt(P.X/18.),FMath::FloorToInt(P.Y/18.));
    double Density=0.;FVector Offset=FVector::ZeroVector;
    for(int32 X=-1;X<=1;X++)for(int32 Z=-1;Z<=1;Z++){
        const auto* Trees=Canopy.Find(FIntPoint(Base.X+X,Base.Y+Z));if(!Trees)continue;
        for(const auto& Root:*Trees){const FVector D=Root+FVector(0,0,4.3)-P;const double D2=D.SizeSquared();if(D2>=324.)continue;
            const double V=1.-D2/324.,Weight=V*V*V/(1.+.014*D2);Density+=Weight;Offset+=D*Weight;}
    }
    const float Cover=QingfuAudioMath::InPassage(Feet.X/100.,(Feet.Y-OriginYOffset)/100.,Feet.Z/100.)?FMath::Clamp(float((-Feet.Z/100.-.06)/2.9),0.f,1.f):0.f;
    const float Open=1.f-.93f*Cover,Green=float(1.-FMath::Exp(-1.45*Density));const float Mix=Master*Wind*(bDucked?.4f:1.f);
    AirTarget=(.020f+.009f*(1.f-Green))*Open*Mix;LeafTarget=.047f*Green*Open*Mix;TargetCut=10400.f-8600.f*Cover;
    LeafPoint=Density>1e-8?E+100.*Offset/Density:E;
}
void UQingfuGameplayAudioSubsystem::UpdateBed(float Dt){
    if(Master<=0.f||Wind<=0.f){StopBeds();return;}
    const float D=1.f-FMath::Exp(-FMath::Max(0.f,Dt)/.32f);
    AirVolume=FMath::Lerp(AirVolume,AirTarget,D);LeafVolume=FMath::Lerp(LeafVolume,LeafTarget,D);
    CanopyCut=FMath::Lerp(CanopyCut,TargetCut,D);
    auto Update=[&](TObjectPtr<UAudioComponent>& V,FName Id,const FVector& At,float Vol,bool Spatial){
        if(Vol<.00004f){if(IsValid(V.Get())){V->Stop();V->DestroyComponent();}V=nullptr;return;}
        if(!IsValid(V.Get())){V=NewVoice(Bank.FindRef(Id).Get(),Spatial,false,At,Vol,1.f,CanopyCut);return;}
        V->SetVolumeMultiplier(Vol);V->SetLowPassFilterFrequency(CanopyCut);
        if(Spatial)V->SetWorldLocation(FMath::Lerp(V->GetComponentLocation(),At,1.f-FMath::Exp(-4.f*Dt)));
    };
    Update(Air,FName(TEXT("QF_air")),Eye,AirVolume,false);Update(Leaves,FName(TEXT("QF_leaves")),LeafPoint,LeafVolume,true);
}
void UQingfuGameplayAudioSubsystem::StopBeds(){
    for(UAudioComponent* V:{Air.Get(),Leaves.Get()})if(IsValid(V)){V->Stop();V->DestroyComponent();}
    Air=nullptr;Leaves=nullptr;AirVolume=0;LeafVolume=0;
}
void UQingfuGameplayAudioSubsystem::Tick(float Dt){
    UWorld* W=GetWorld();if(!W||!W->HasBegunPlay()||(!bRuntimeStarted&&!CampusMap()))return;
    APlayerController* PC=W->GetFirstPlayerController();if(!PC||!PC->IsLocalController()){StopBeds();return;}
    auto* Player=Cast<ACharacter>(PC->GetPawn());if(!Player){StopBeds();PlayerTrack=FGait{};return;}
    if(!bRuntimeStarted)StartRuntime();if(!bReady)return;
    const FVector PreviousEye=Eye;
    FRotator V;PC->GetPlayerViewPoint(Eye,V);const double Now=W->GetTimeSeconds();
    if(FVector::DistSquared(Eye,PreviousEye)>FMath::Square(1800.)){
        NextBedSample=0.;
        if(IsValid(Leaves.Get()))Leaves->SetWorldLocation(Eye);
    }
    if(Now>=NextCompanionSearch){NextCompanionSearch=Now+2.;
        if(!Companion.IsValid())for(TActorIterator<ACharacter> It(W);It;++It)if(*It!=Player&&It->ActorHasTag(TEXT("QF.Ni"))){SetCompanionActor(*It);break;}
        for(auto It=NotifyActors.CreateIterator();It;++It)if(!It->IsValid())It.RemoveCurrent();
    }
    Advance(Player,PlayerTrack,true,Dt);if(auto* C=Companion.Get())Advance(C,CompanionTrack,false,Dt);
    if(Now>=NextBedSample){NextBedSample=Now+.18;SampleBed(Eye,QingfuSound::Feet(Player));}
    UpdateBed(Dt);
}
void UQingfuGameplayAudioSubsystem::Deinitialize(){
    if(LoadHandle.IsValid()){LoadHandle->CancelHandle();LoadHandle.Reset();}
    StopBeds();for(auto V:ActiveSteps)if(IsValid(V.Get()))V->Stop();ActiveSteps.Reset();Bank.Reset();Canopy.Reset();PackedSurfaces.Reset();NotifyActors.Reset();Bags.Reset();bReady=false;
    Super::Deinitialize();
}

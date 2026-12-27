#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "QingfuGameplayAudioSubsystem.generated.h"

class ACharacter;
class UAudioComponent;
class USoundWave;
struct FStreamableHandle;

// Single-player campus ambience and footfalls. Does not change pawn, controller, skeletal mesh or input.
UCLASS()
class RETURNTOQINGFUUE_API UQingfuGameplayAudioSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UQingfuGameplayAudioSubsystem,STATGROUP_Tickables); }
    virtual void Deinitialize() override;

    UFUNCTION(BlueprintCallable, Category="Qingfu|Audio") void SetCompanionActor(ACharacter* Character);
    UFUNCTION(BlueprintCallable, Category="Qingfu|Audio") void SetMenuDucked(bool bDucked);
    UFUNCTION(BlueprintCallable, Category="Qingfu|Audio") void SetListenerSeated(bool bSeated);
    UFUNCTION(BlueprintCallable, Category="Qingfu|Audio") void SetCampusAudioLevels(float MasterLevel,float AmbienceLevel);
    // If true, footsteps for this character come ONLY from author-placed QF footfall animation notifies.
    // Landing remains movement-driven. Default uses native gait contacts or distance for other rigs.
    UFUNCTION(BlueprintCallable, Category="Qingfu|Audio") void SetFootstepsFromNotifies(ACharacter* Character,bool bEnabled);
    UFUNCTION(BlueprintCallable, Category="Qingfu|Audio") void NotifyFootContact(ACharacter* Character,FName FootBone,bool bRightFoot);
private:
    struct FGait
    {
        TWeakObjectPtr<ACharacter> Actor; FVector Previous=FVector::ZeroVector;
        bool bValid=false,bGround=false,bRight=false; double Phase=0;
        uint32 LastContact=0;
        float FallSpeed=0; double LastNotify=-100,LastLand=-100;
    }; FGait PlayerTrack; FGait CompanionTrack;
    struct FBag { TArray<int32> Remaining; int32 Last=INDEX_NONE; };
    TMap<FName,FBag> Bags;
    TWeakObjectPtr<ACharacter> Companion;
    TSet<TWeakObjectPtr<ACharacter>> NotifyActors;
    TSharedPtr<FStreamableHandle> LoadHandle;
    UPROPERTY(Transient) TMap<FName,TObjectPtr<USoundWave>> Bank;
    UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> ActiveSteps;
    UPROPERTY(Transient) TObjectPtr<UAudioComponent> Air=nullptr;
    UPROPERTY(Transient) TObjectPtr<UAudioComponent> Leaves=nullptr;
    TArray<uint8> PackedSurfaces;
    TMap<FIntPoint,TArray<FVector>> Canopy; // source metres mapped to Unreal axis order (x,z,height)
    FVector Eye=FVector::ZeroVector;
    int32 Width=0,Height=0,Resolution=4;
    double MinX=-279,MinZ=-251.6,OriginYOffset=0,NextBedSample=0,NextCompanionSearch=0;
    float Master=.55f,Wind=.75f,AirVolume=0,LeafVolume=0,AirTarget=0,LeafTarget=0,CanopyCut=10400,TargetCut=10400;
    FVector LeafPoint=FVector::ZeroVector;
    bool bRuntimeStarted=false,bReady=false,bDucked=false,bSeated=false,bDataOK=false;
    bool CampusMap() const;
    void StartRuntime();
    void BankLoaded();
    bool LoadField();
    void Advance(ACharacter* Actor,FGait& Track,bool bSelf,float Dt);
    void Emit(ACharacter* Actor,FGait& Track,bool bSelf,bool bLand,bool bRight,float Speed,float Impact,const FVector* Socket=nullptr);
    void SampleBed(const FVector& Listener,const FVector& PlayerFeet);
    void UpdateBed(float Dt);
    void StopBeds();
    int32 MaterialAt(const FVector& Point,const FVector& ActorFeet) const;
    USoundWave* NextTake(const FName& Group,int32 Count);
    UAudioComponent* NewVoice(USoundWave* Wave,bool bSpatial,bool bTransient,const FVector& At,float Volume,float Pitch,float Cutoff);
};

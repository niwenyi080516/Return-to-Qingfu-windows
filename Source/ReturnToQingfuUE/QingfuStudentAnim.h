#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Subsystems/WorldSubsystem.h"
#include "QingfuStudentAnim.generated.h"
class UAnimSequence;
class USkeletalMesh;
class ACharacter;
UCLASS(Transient)
class RETURNTOQINGFUUE_API UQingfuStudentAnim : public UAnimInstance {
 GENERATED_BODY()
public:
 virtual void NativeInitializeAnimation() override;
 virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
 virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
 UPROPERTY(Transient) TObjectPtr<UAnimSequence> Idle;
 UPROPERTY(Transient) TObjectPtr<UAnimSequence> Walk;
 UPROPERTY(Transient) TObjectPtr<UAnimSequence> Run;
 UPROPERTY(Transient) TObjectPtr<UAnimSequence> JumpClip;
 UPROPERTY(Transient) TObjectPtr<UAnimSequence> CrouchWalk;
 // Game-thread handoff. Worker evaluation reads only the proxy snapshot.
 UPROPERTY(Transient) TObjectPtr<UAnimSequence> GestureClip;
 bool bLoopGesture=false;
 uint32 ContactSerial=0;
 bool bContactRight=false;
 float GroundSpeedMps=0.f;
};
UCLASS()
class RETURNTOQINGFUUE_API UQingfuAvatarSubsystem : public UTickableWorldSubsystem {
 GENERATED_BODY()
public:
 virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override {return Type==EWorldType::PIE||Type==EWorldType::Game;}
 virtual void Tick(float DeltaSeconds) override;
 virtual TStatId GetStatId() const override {RETURN_QUICK_DECLARE_CYCLE_STAT(UQingfuAvatarSubsystem,STATGROUP_Tickables);}
private:
 TWeakObjectPtr<ACharacter> Applied; float Retry=0.f;
};

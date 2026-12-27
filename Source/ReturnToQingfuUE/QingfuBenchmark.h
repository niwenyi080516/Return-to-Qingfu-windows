#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "QingfuBenchmark.generated.h"
// Disabled in ordinary play; exercise the very same possessed pawn and render path used by the player.
UCLASS()
class RETURNTOQINGFUUE_API UQingfuBenchmark : public UTickableWorldSubsystem {
 GENERATED_BODY()
public:
 virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type==EWorldType::Game || Type==EWorldType::PIE; }
 virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
 virtual void Tick(float DeltaTime) override;
 virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UQingfuBenchmark,STATGROUP_Tickables); }
private:
 double First=0., Prev=0., Mark=0.; bool bJump=false,bReleased=false,bClosed=false; int32 Shots=0;
 FVector Start=FVector::ZeroVector, BeforeJump=FVector::ZeroVector, AfterWalk=FVector::ZeroVector;
 bool bWalkMeasured=false; double Peak=-1.e10; TArray<double> Samples, GpuSamples, GameMs, RenderMs, Draws, ResidentMiB;
};

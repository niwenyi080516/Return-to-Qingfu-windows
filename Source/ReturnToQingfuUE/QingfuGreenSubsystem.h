#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "QingfuGreenSubsystem.generated.h"

class UInstancedStaticMeshComponent;

// Additive close range geometry. Never edits campus actors, navigation or saves.
UCLASS()
class RETURNTOQINGFUUE_API UQingfuGreenSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual TStatId GetStatId() const override;
    virtual void Deinitialize() override;
private:
    UPROPERTY(Transient) TObjectPtr<AActor> Host;
    UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Grass;
    FIntPoint LastTile = FIntPoint(MAX_int32, MAX_int32);
    bool bEnabled = false;
    bool bOnField = false;
};

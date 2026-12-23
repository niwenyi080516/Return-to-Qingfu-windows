#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GameFramework/Character.h"
#include "GameFramework/SaveGame.h"
#include "QingfuGameplaySubsystem.generated.h"

struct FQingfuGameplayState;
UCLASS()
class RETURNTOQINGFUUE_API UQingfuGameplayProgress : public USaveGame
{
 GENERATED_BODY()
public:
 UPROPERTY(SaveGame) TArray<FString> Stamps;
};

// Native NPC only; never replaces the existing player pawn, controller, camera or game mode.
UCLASS()
class RETURNTOQINGFUUE_API AQingfuGameplayNPC : public ACharacter
{
 GENERATED_BODY()
public: AQingfuGameplayNPC();
};

UCLASS()
class RETURNTOQINGFUUE_API UQingfuGameplaySubsystem : public UTickableWorldSubsystem
{
 GENERATED_BODY()
public:
 virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
 virtual void Initialize(FSubsystemCollectionBase& Collection) override;
 virtual void Deinitialize() override;
 virtual void Tick(float DeltaTime) override;
 virtual TStatId GetStatId() const override;
 UFUNCTION(BlueprintCallable, Category="Qingfu|Campus") void Interact();
 UFUNCTION(BlueprintCallable, Category="Qingfu|Campus") void OpenCampusMap();
 UFUNCTION(BlueprintCallable, Category="Qingfu|Campus") void OpenJournal();
 UFUNCTION(BlueprintCallable, Category="Qingfu|Campus") void ClosePanel();
 UFUNCTION(BlueprintCallable, Category="Qingfu|Campus") void Choose(int32 ZeroBasedIndex);
 UFUNCTION(BlueprintPure, Category="Qingfu|Campus") bool IsMenuOpen() const;
 UFUNCTION(BlueprintPure, Category="Qingfu|Campus") bool IsSeated() const;
 UFUNCTION(BlueprintPure, Category="Qingfu|Campus") ACharacter* GetCompanionActor() const;
 UFUNCTION(BlueprintPure, Category="Qingfu|Campus") FString DescribeState() const;
 // External integrations may jump/warp their own pawn. Clear stale follow trails in that case.
 UFUNCTION(BlueprintCallable, Category="Qingfu|Campus") void OnExternalTeleport();
 TSharedPtr<FQingfuGameplayState> State;
 UPROPERTY(Transient) TArray<TObjectPtr<UObject>> ResidentAssets;
protected:
 virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
};

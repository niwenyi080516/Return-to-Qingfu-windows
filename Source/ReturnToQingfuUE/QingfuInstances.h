#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "QingfuInstances.generated.h"
class UHierarchicalInstancedStaticMeshComponent;
// One stable native HISM component per prototype/spatial cell. Source transforms are already UE centimetres.
UCLASS()
class RETURNTOQINGFUUE_API AQingfuInstances : public AActor {
 GENERATED_BODY()
public:
 AQingfuInstances();
 UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Qingfu") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Instances;
};
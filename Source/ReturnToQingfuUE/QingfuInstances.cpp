#include "QingfuInstances.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
AQingfuInstances::AQingfuInstances() {
 PrimaryActorTick.bCanEverTick=false;
 Instances=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("CampusInstances"));
 SetRootComponent(Instances);
 Instances->SetMobility(EComponentMobility::Static);
 Instances->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 Instances->SetGenerateOverlapEvents(false);
 Instances->SetCanEverAffectNavigation(false);
}
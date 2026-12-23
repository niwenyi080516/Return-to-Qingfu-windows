#pragma once
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "Engine/World.h"
inline void QFApplyUniformFinish(USkeletalMeshComponent* Mesh, const TCHAR* CharacterKey)
{
 if(!Mesh || !Mesh->GetWorld() || !Mesh->GetWorld()->GetMapName().Contains(TEXT("CampusDesktop_Blender_PhysicalFinish"))) return;
 const FString Old=FString::Printf(TEXT("M_QF_%s_Uniform"),CharacterKey);
 const FString N=FString::Printf(TEXT("M_QF_Weave_%s"),CharacterKey);
 for(int32 Slot=0;Slot<Mesh->GetNumMaterials();++Slot){
  auto* Existing=Mesh->GetMaterial(Slot);if(!Existing || Existing->GetName()!=Old)continue;
  const FString Path=FString::Printf(TEXT("/Game/Qingfu/PhysicalFinishV2/Characters/%s.%s"),*N,*N);
  if(auto* Finish=LoadObject<UMaterialInterface>(nullptr,*Path)){
   Mesh->SetMaterial(Slot,Finish);UE_LOG(LogTemp,Display,TEXT("QF_PHYSICAL_UNIFORM %s slot=%d original=%s finish=%s"),CharacterKey,Slot,*Old,*N);
  }
 }
}

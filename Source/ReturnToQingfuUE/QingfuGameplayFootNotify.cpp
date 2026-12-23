#include "QingfuGameplayFootNotify.h"
#include "QingfuGameplayAudioSubsystem.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
void UQingfuGameplayFootNotify::Notify(USkeletalMeshComponent* MeshComp,UAnimSequenceBase* Animation,const FAnimNotifyEventReference& EventReference)
{
    Super::Notify(MeshComp,Animation,EventReference);
    if (!MeshComp || !MeshComp->GetWorld() || !MeshComp->GetWorld()->IsGameWorld()) return;
    if (auto* Audio=MeshComp->GetWorld()->GetSubsystem<UQingfuGameplayAudioSubsystem>())
        Audio->NotifyFootContact(Cast<ACharacter>(MeshComp->GetOwner()),FootBone,bRightFoot);
}

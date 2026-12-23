#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimNotifies/AnimNotify.h"
#include "QingfuGameplayFootNotify.generated.h"

UCLASS(meta=(DisplayName="Qingfu grounded foot contact"))
class RETURNTOQINGFUUE_API UQingfuGameplayFootNotify : public UAnimNotify
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Qingfu") FName FootBone=NAME_None;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Qingfu") bool bRightFoot=false;
    virtual void Notify(USkeletalMeshComponent* MeshComp,UAnimSequenceBase* Animation,const FAnimNotifyEventReference& EventReference) override;
};

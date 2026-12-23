#include "QingfuPhysicalUniform.h"
#include "QingfuStudentAnim.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimNodeBase.h"
#include "AnimationRuntime.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "InputCoreTypes.h"

namespace {
bool QFRemodeled(const UWorld* W){return W&&W->GetMapName().Contains(TEXT("CampusDesktop_Blender"))&&!W->GetMapName().EndsWith(TEXT("CampusDesktop_Blender"));}
template <typename T> T* QFAsset(const TCHAR* Name,bool R2=false) {
 const FString N(Name);return LoadObject<T>(nullptr,*FString::Printf(TEXT("/Game/Qingfu/Characters/%sPlayer/%s.%s"),R2?TEXT("R2/"):TEXT(""),*N,*N));
}
struct FQFAnimationProxy final:public FAnimInstanceProxy {
 using FAnimInstanceProxy::FAnimInstanceProxy;
 UAnimSequence *I=nullptr,*W=nullptr,*R=nullptr,*J=nullptr,*C=nullptr;
 float Speed=0.f,Crouch=0.f,Air=0.f,Phase=0.f,AirPosition=0.f,IdleTime=0.f;bool WasAir=false;
 virtual void PreUpdate(UAnimInstance* Instance,float Dt) override {
  FAnimInstanceProxy::PreUpdate(Instance,Dt);auto* Anim=Cast<UQingfuStudentAnim>(Instance);if(!Anim)return;
  I=Anim->Idle;W=Anim->Walk;R=Anim->Run;J=Anim->JumpClip;C=Anim->CrouchWalk;
  auto* Ch=Cast<ACharacter>(Anim->TryGetPawnOwner());
  if(!Ch)return;const auto* Move=Ch->GetCharacterMovement();const float V=Ch->GetVelocity().Size2D();
  Speed=FMath::FInterpTo(Speed,V,Dt,12.f);Crouch=FMath::FInterpTo(Crouch,Ch->bIsCrouched?1.f:0.f,Dt,12.f);
  const bool Falling=Move&&Move->IsFalling();
  Air=FMath::FInterpTo(Air,Falling?1.f:0.f,Dt,Falling?22.f:10.f);
  if(Falling&&!WasAir)AirPosition=0.f;
  if(Falling){const float VZ=Ch->GetVelocity().Z;
   // Use actual ballistic phase instead of looping the takeoff pose during long falls.
   float Target=VZ>0.f?FMath::GetMappedRangeValueClamped(FVector2D(600,0),FVector2D(.10,.49),VZ):FMath::GetMappedRangeValueClamped(FVector2D(0,-500),FVector2D(.49,.84),VZ);
   AirPosition=FMath::Max(AirPosition,Target);
  }else if(WasAir||Air>.01f){AirPosition=FMath::Min(1.f,AirPosition+Dt*2.1f);}
  WasAir=Falling;
  IdleTime+=Dt;
  // Shared normalized contact phase across gait changes. Travel speeds are actual native capsule cm/s.
  if(Speed>2.f){float period=FMath::Lerp(1.50f,2.10f,FMath::Clamp((Speed-140.f)/430.f,0.f,1.f));
   Phase=FMath::Frac(Phase+Dt*period*FMath::Clamp(Speed/FMath::Lerp(185.f,555.f,FMath::Clamp((Speed-130.f)/440.f,0.f,1.f)),.45f,1.48f));}
 }
 static void Sample(UAnimSequence* S,float Time,FPoseContext& O) {
  O.ResetToRefPose();if(!S)return;FAnimationPoseData P(O);
  S->GetAnimationPose(P,FAnimExtractContext(double(FMath::Clamp(Time,0.f,FMath::Max(0.f,S->GetPlayLength()-.00001f))),false));
 }
 static void Mix(FPoseContext& A,FPoseContext& B,float Alpha,FPoseContext& Out){
  FAnimationPoseData X(A),Y(B),Z(Out);FAnimationRuntime::BlendTwoPosesTogether(X,Y,1.f-FMath::Clamp(Alpha,0.f,1.f),Z);
 }
 virtual bool Evaluate(FPoseContext& O) override {
  if(!I||!W||!R||!J){O.ResetToRefPose();return true;}
  FPoseContext Id(O),WalkP(O),RunP(O),Loco(O),Ground(O),JumpP(O);
  Sample(I,FMath::Fmod(IdleTime,FMath::Max(I->GetPlayLength(),.01f)),Id);
  Sample(W,Phase*W->GetPlayLength(),WalkP);Sample(R,Phase*R->GetPlayLength(),RunP);
  Mix(WalkP,RunP,FMath::SmoothStep(230.f,500.f,Speed),Loco);
  Mix(Id,Loco,FMath::SmoothStep(3.f,85.f,Speed),Ground);
  FPoseContext Surface(O);if(C&&Crouch>.001f){FPoseContext Low(O);Sample(C,Phase*C->GetPlayLength(),Low);Mix(Ground,Low,Crouch,Surface);}else{Surface.Pose.CopyBonesFrom(Ground.Pose);Surface.Curve=Ground.Curve;Surface.CustomAttributes=Ground.CustomAttributes;}
  Sample(J,AirPosition*J->GetPlayLength(),JumpP);Mix(Surface,JumpP,Air,O);return true;
 }
};
}
void UQingfuStudentAnim::NativeInitializeAnimation(){ Super::NativeInitializeAnimation();const auto* MC=GetSkelMeshComponent();const bool R2=MC&&MC->GetSkeletalMeshAsset()&&MC->GetSkeletalMeshAsset()->GetPathName().Contains(TEXT("/Characters/R2/"));Idle=QFAsset<UAnimSequence>(TEXT("A_QF_Idle"),R2);Walk=QFAsset<UAnimSequence>(TEXT("A_QF_Walk"),R2);Run=QFAsset<UAnimSequence>(TEXT("A_QF_Run"),R2);JumpClip=QFAsset<UAnimSequence>(TEXT("A_QF_Jump"),R2);CrouchWalk=QFAsset<UAnimSequence>(TEXT("A_QF_CrouchWalk"),R2);}
FAnimInstanceProxy* UQingfuStudentAnim::CreateAnimInstanceProxy(){return new FQFAnimationProxy(this);}
void UQingfuStudentAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy){delete static_cast<FQFAnimationProxy*>(Proxy);}
void UQingfuAvatarSubsystem::Tick(float Dt){
 Super::Tick(Dt);UWorld* W=GetWorld();if(!W||!W->GetMapName().Contains(TEXT("CampusDesktop")))return;
 auto* PC=W->GetFirstPlayerController();ACharacter* P=PC?Cast<ACharacter>(PC->GetPawn()):nullptr;
 if(!P)return;
 if(QFRemodeled(W)&&!PC->IsMoveInputIgnored()){
  auto* Move=P->GetCharacterMovement();Move->GetNavAgentPropertiesRef().bCanCrouch=true;
  Move->SetCrouchedHalfHeight(62.f);Move->MaxWalkSpeedCrouched=145.f;
  const bool Low=PC->IsInputKeyDown(EKeys::C)||PC->IsInputKeyDown(EKeys::LeftControl)||PC->IsInputKeyDown(EKeys::Gamepad_RightThumbstick);
  const bool Fast=PC->IsInputKeyDown(EKeys::LeftShift)||PC->IsInputKeyDown(EKeys::RightShift)||PC->IsInputKeyDown(EKeys::Gamepad_LeftThumbstick);
  Move->MaxWalkSpeed=Fast?600.f:275.f;if(Low)P->Crouch();else P->UnCrouch();
 }
 if(P==Applied.Get())return;
 if((Retry-=Dt)>0.f)return;Retry=5.f;
 const bool R2=QFRemodeled(W);auto* Sk=QFAsset<USkeletalMesh>(TEXT("SK_QF_Player"),R2);if(!Sk)return;
 if(!QFAsset<UAnimSequence>(TEXT("A_QF_Idle"),R2)||!QFAsset<UAnimSequence>(TEXT("A_QF_Walk"),R2)||!QFAsset<UAnimSequence>(TEXT("A_QF_Run"),R2)||!QFAsset<UAnimSequence>(TEXT("A_QF_Jump"),R2))return;
 auto* Mesh=P->GetMesh();Mesh->SetSkeletalMeshAsset(Sk);QFApplyUniformFinish(Mesh,TEXT("Player"));Mesh->SetRelativeLocationAndRotation(FVector(0,0,-P->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()),FRotator::ZeroRotator);
 Mesh->SetRelativeScale3D(FVector::OneVector);Mesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
 Mesh->SetAnimInstanceClass(UQingfuStudentAnim::StaticClass());Applied=P;
 UE_LOG(LogTemp,Display,TEXT("QINGFU_ORIGINAL_STUDENT %s scale=%s"),*Sk->GetPathName(),*Mesh->GetRelativeScale3D().ToString());
}
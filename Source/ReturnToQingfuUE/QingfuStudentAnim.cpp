#include "QingfuStudentAnim.h"
#include "QingfuPhysicalUniform.h"
#include "QingfuGameplayAudioMath.h"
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
 UAnimSequence* Gesture=nullptr;
 UAnimSequence* PrevGesture=nullptr;
 float Speed=0.f,Crouch=0.f,Air=0.f,Phase=.25f,AirPosition=0.f,IdleTime=0.f;
 float FallSpeed=0.f,LandingAge=1.f,Impact=0.f,GestureTime=0.f,GestureWeight=0.f;
 float PrevGestureTime=0.f,GestureBlend=1.f;
 bool WasAir=false,HavePosition=false,LoopGesture=false,PrevLoopGesture=false;
 FVector LastFeet=FVector::ZeroVector,FloorNormal=FVector::UpVector;
 FVector PreviousVelocity=FVector::ZeroVector,Lean=FVector::ZeroVector;
 static float Response(float Dt,float Rate){return 1.f-FMath::Exp(-Dt*Rate);}
 virtual void PreUpdate(UAnimInstance* Instance,float Dt) override {
  FAnimInstanceProxy::PreUpdate(Instance,Dt);auto* Anim=Cast<UQingfuStudentAnim>(Instance);if(!Anim)return;
  I=Anim->Idle;W=Anim->Walk;R=Anim->Run;J=Anim->JumpClip;C=Anim->CrouchWalk;
  auto* Ch=Cast<ACharacter>(Anim->TryGetPawnOwner());
  if(!Ch||Dt<=0.f)return;
  const auto* Move=Ch->GetCharacterMovement();
  const bool Falling=Move&&Move->IsFalling(),Grounded=Move&&Move->IsMovingOnGround();
  const FVector Feet=Ch->GetActorLocation()-FVector(0,0,Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
  const FVector Delta=Feet-LastFeet;
  const bool Reset=!HavePosition||Dt>.2f||Delta.Size()>FMath::Max(100.f,Dt*2400.f);
  HavePosition=true;LastFeet=Feet;
  if(Reset){WasAir=false;Air=Speed=FallSpeed=0.f;LandingAge=1.f;Phase=.25f;FloorNormal=FVector::UpVector;Lean=FVector::ZeroVector;PreviousVelocity=Ch->GetVelocity();}
  const FVector N=Grounded&&Move->CurrentFloor.IsWalkableFloor()
   ?Ch->GetActorQuat().UnrotateVector(Move->CurrentFloor.HitResult.ImpactNormal):FVector::UpVector;
  FloorNormal=FMath::Lerp(FloorNormal,N,Response(Dt,17.f)).GetSafeNormal();
  const FVector Velocity=Ch->GetVelocity();
  const FVector Accel=Ch->GetActorQuat().UnrotateVector((Velocity-PreviousVelocity)/Dt);
  const FVector Tilt=Grounded&&!Reset?(Accel*.000049).GetClampedToMaxSize2D(.094):FVector::ZeroVector;
  Lean=FMath::Lerp(Lean,FVector(Tilt.X,Tilt.Y,0.),Response(Dt,10.f));
  PreviousVelocity=Velocity;
  // In-place clips. Capsule travel alone advances the cycle, never input, mesh bob or root motion.
  const float Distance=Grounded&&!Reset&&!WasAir&&Delta.Size2D()>.001
   ?float(FMath::Min(Delta.Size(),Delta.Size2D()*1.16)*.01):0.f;
  const float Mps=Distance/Dt;
  Anim->GroundSpeedMps=Mps;
  Speed=FMath::Lerp(Speed,Grounded?Mps*100.f:float(Ch->GetVelocity().Size2D()),Response(Dt,16.f));
  Crouch=FMath::Lerp(Crouch,Ch->bIsCrouched?1.f:0.f,Response(Dt,17.f));
  if(Mps>.08f&&Mps<14.f){
   const float Length=QingfuAudioMath::StepLengthM(Mps,Ch->bIsCrouched);
   const float Next=Phase+.5f*Distance/Length;
   if(FMath::FloorToInt(2.f*Next)!=FMath::FloorToInt(2.f*Phase)){
    Anim->bContactRight=(FMath::FloorToInt(2.f*Next)&1)!=0;
    ++Anim->ContactSerial;
   }
   Phase=FMath::Frac(Next);
  }
  if(Falling&&!WasAir){AirPosition=0.f;FallSpeed=0.f;LandingAge=1.f;}
  if(Falling){const float VZ=Ch->GetVelocity().Z;
   // Use actual ballistic phase instead of looping the takeoff pose during long falls.
   // PublishedMotionCapture has take-off at 4, apex at 13, last airborne key at 24 of 38.
   const float Ratio=FMath::Clamp(VZ/FMath::Max(Move->JumpZVelocity,1.f),-1.f,1.f);
   AirPosition=FMath::Max(AirPosition,(13.f-Ratio*(Ratio>0.f?9.f:11.f))/38.f);
   FallSpeed=FMath::Max(FallSpeed,-VZ);
   Air=FMath::Lerp(Air,1.f,Response(Dt,22.f));
  }else{
   if(WasAir&&Grounded){LandingAge=0.f;Impact=FMath::SmoothStep(95.f,550.f,FallSpeed);}
   LandingAge=FMath::Min(1.f,LandingAge+Dt);
   // Sink into the authored compression at frame 26 only after actual ground contact.
   const float TargetAirPos=FMath::Min(32.f,24.f+30.f*LandingAge)/38.f;
   AirPosition=AirPosition<(24.f/38.f)?FMath::Lerp(AirPosition,TargetAirPos,Response(Dt,28.f)):TargetAirPos;
   Air=FMath::Lerp(Air,0.f,Response(Dt,16.f));
   Air=FMath::Max(Air,Impact*(1.f-FMath::SmoothStep(.045f,.23f,LandingAge)));
  }
  WasAir=Falling;
  IdleTime+=Dt;
  if(Anim->GestureClip&&Gesture!=Anim->GestureClip.Get()){
   if(Gesture&&GestureWeight>.05f){
    PrevGesture=Gesture;PrevGestureTime=GestureTime;PrevLoopGesture=LoopGesture;GestureBlend=0.f;
   }else{
    PrevGesture=nullptr;GestureBlend=1.f;
   }
   Gesture=Anim->GestureClip;GestureTime=0.f;LoopGesture=Anim->bLoopGesture;
  }
  GestureWeight=FMath::Lerp(GestureWeight,Anim->GestureClip?1.f:0.f,Response(Dt,19.f));
  if(PrevGesture){
   PrevGestureTime+=Dt;
   if(PrevLoopGesture)PrevGestureTime=FMath::Fmod(PrevGestureTime,FMath::Max(.01f,PrevGesture->GetPlayLength()));
   GestureBlend=FMath::Lerp(GestureBlend,1.f,Response(Dt,14.f));
   if(GestureBlend>.995f){PrevGesture=nullptr;GestureBlend=1.f;}
  }
  if(Gesture){
   GestureTime+=Dt;
   if(LoopGesture)GestureTime=FMath::Fmod(GestureTime,FMath::Max(.01f,Gesture->GetPlayLength()));
   if(!Anim->GestureClip&&GestureWeight<.001f){Gesture=nullptr;PrevGesture=nullptr;GestureBlend=1.f;}
  }
 }
 static void Sample(UAnimSequence* S,float Time,FPoseContext& O) {
  O.ResetToRefPose();if(!S)return;FAnimationPoseData P(O);
  S->GetAnimationPose(P,FAnimExtractContext(double(FMath::Clamp(Time,0.f,FMath::Max(0.f,S->GetPlayLength()-.00001f))),false));
 }
 static void Mix(FPoseContext& A,FPoseContext& B,float Alpha,FPoseContext& Out){
  FAnimationPoseData X(A),Y(B),Z(Out);FAnimationRuntime::BlendTwoPosesTogether(X,Y,1.f-FMath::Clamp(Alpha,0.f,1.f),Z);
 }
 static FCompactPoseBoneIndex Bone(const FCompactPose& Pose,FName Name){
  const FBoneContainer& Bones=Pose.GetBoneContainer();
  return Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bones.GetPoseBoneIndexForBoneName(Name)));
 }
 static FTransform Component(const FCompactPose& Pose,FCompactPoseBoneIndex Index){
  FTransform Result=FTransform::Identity;
  while(Index.GetInt()!=INDEX_NONE){Result*=Pose[Index];Index=Pose.GetParentBoneIndex(Index);}
  return Result;
 }
 // Solve in component space. Keep segment lengths, authored knee pole and toe roll.
 static void PlaceAnkle(FCompactPose& Pose,FCompactPoseBoneIndex Foot,const FVector& Normal,double Drop){
  const auto Knee=Pose.GetParentBoneIndex(Foot);if(Knee.GetInt()==INDEX_NONE)return;
  const auto Thigh=Pose.GetParentBoneIndex(Knee);if(Thigh.GetInt()==INDEX_NONE)return;
  const FTransform Parent=Component(Pose,Pose.GetParentBoneIndex(Thigh));
  const FTransform Upper=Pose[Thigh]*Parent,Lower=Pose[Knee]*Upper,Shoe=Pose[Foot]*Lower;
  const FVector A=Upper.GetLocation(),B=Lower.GetLocation(),C0=Shoe.GetLocation();
  const double Height=FMath::Clamp(-(C0.X*Normal.X+C0.Y*Normal.Y)/Normal.Z,-10.,10.);
  const FVector Desired=C0+FVector(0.,0.,Height+Drop)-A;
  const double L1=(B-A).Size(),L2=(C0-B).Size();
  if(L1<1.||L2<1.||Desired.IsNearlyZero())return;
  const double Reach=FMath::Clamp(Desired.Size(),FMath::Abs(L1-L2)+.01,L1+L2-.01);
  const FVector Axis=Desired.GetSafeNormal();
  const double Along=(L1*L1-L2*L2+Reach*Reach)/(2.*Reach);
  FVector Pole=FVector::VectorPlaneProject(B-A,(C0-A).GetSafeNormal());
  if(Pole.SizeSquared()<.01)Pole=FVector::ForwardVector;
  Pole=FVector::VectorPlaneProject(Pole,Axis).GetSafeNormal();
  if(Pole.IsNearlyZero())return;
  const FVector Bend=Axis*Along+Pole*FMath::Sqrt(FMath::Max(0.,L1*L1-Along*Along));
  const FQuat U=FQuat::FindBetweenVectors(B-A,Bend)*Upper.GetRotation();
  const FQuat L=FQuat::FindBetweenVectors(C0-B,Axis*Reach-Bend)*Lower.GetRotation();
  // Attenuate slope sole alignment while the foot is lifted in swing phase.
  const double StanceAlpha=FMath::Clamp(1.-(C0.Z-11.)/10.,0.,1.);
  const FVector FootNormal=FMath::Lerp(FVector::UpVector,Normal,StanceAlpha).GetSafeNormal();
  const FQuat Sole=FQuat::FindBetweenNormals(FVector::UpVector,FootNormal)*Shoe.GetRotation();
  Pose[Thigh].SetRotation((Parent.GetRotation().Inverse()*U).GetNormalized());
  Pose[Knee].SetRotation((U.Inverse()*L).GetNormalized());
  Pose[Foot].SetRotation((L.Inverse()*Sole).GetNormalized());
 }
 void Posture(FCompactPose& Pose) const {
  const double Weight=(1.-Air)*(1.-GestureWeight);
  if(Weight<.001)return;
  if(Lean.SizeSquared()>1.e-6){
   static const FName ChestName(TEXT("Chest"));
   const auto Chest=Bone(Pose,ChestName);
   if(Chest.GetInt()!=INDEX_NONE){
    const FQuat Parent=Component(Pose,Pose.GetParentBoneIndex(Chest)).GetRotation();
    const FQuat Offset=FQuat::FindBetweenNormals(FVector::UpVector,(FVector::UpVector+Lean*Weight).GetSafeNormal());
    Pose[Chest].SetRotation((Parent.Inverse()*Offset*Parent*Pose[Chest].GetRotation()).GetNormalized());
   }
  }
  if(FloorNormal.SizeSquared2D()<.00001||FloorNormal.Z<.65)return;
  static const FName HipsName(TEXT("Hips")),LeftName(TEXT("FootL")),RightName(TEXT("FootR"));
  const auto Hips=Bone(Pose,HipsName),Left=Bone(Pose,LeftName),Right=Bone(Pose,RightName);
  if(Hips.GetInt()==INDEX_NONE||Left.GetInt()==INDEX_NONE||Right.GetInt()==INDEX_NONE)return;
  const FVector Normal=(FVector::UpVector+(FloorNormal-FVector::UpVector).GetClampedToMaxSize(.32)*Weight).GetSafeNormal();
  auto FootSlopeDrop=[&](FCompactPoseBoneIndex Foot){
   const FVector C0=Component(Pose,Foot).GetLocation();
   const double H=FMath::Clamp(-(C0.X*Normal.X+C0.Y*Normal.Y)/Normal.Z,-10.,10.);
   return FMath::Max(0.,-H);
  };
  const double Drop=FMath::Clamp(FMath::Max(Normal.Size2D()*12.,FMath::Max(FootSlopeDrop(Left),FootSlopeDrop(Right))),0.,9.5);
  Pose[Hips].AddToTranslation(Component(Pose,Pose.GetParentBoneIndex(Hips)).InverseTransformVector(FVector(0,0,-Drop)));
  PlaceAnkle(Pose,Left,Normal,Drop);PlaceAnkle(Pose,Right,Normal,Drop);
 }
 void SampleGround(FPoseContext& Ground){
  const float Moving=FMath::SmoothStep(4.f,138.f,Speed);
  if(Moving<.001f){Sample(I,FMath::Fmod(IdleTime,FMath::Max(.01f,I->GetPlayLength())),Ground);return;}
  // Normalize the three original left contacts from PeopleR2Source/Tools/PublishedMotionCapture.json.
  const float RunWeight=FMath::SmoothStep(275.f,550.f,Speed);
  const float WalkT=FMath::Frac(Phase+.3875f)*W->GetPlayLength();
  const float RunT=FMath::Frac(Phase+.125f)*R->GetPlayLength();
  FPoseContext Loco(Ground);
  if(RunWeight<.001f)Sample(W,WalkT,Loco);
  else if(RunWeight>.999f)Sample(R,RunT,Loco);
  else{
   FPoseContext WalkP(Ground),RunP(Ground);
   Sample(W,WalkT,WalkP);Sample(R,RunT,RunP);Mix(WalkP,RunP,RunWeight,Loco);
  }
  if(Moving<.999f){
   FPoseContext Id(Ground);Sample(I,FMath::Fmod(IdleTime,FMath::Max(.01f,I->GetPlayLength())),Id);Mix(Id,Loco,Moving,Ground);
  }else{
   Ground.Pose.CopyBonesFrom(Loco.Pose);Ground.Curve=Loco.Curve;Ground.CustomAttributes=Loco.CustomAttributes;
  }
 }
 virtual bool Evaluate(FPoseContext& O) override {
  if(!I||!W||!R||!J){O.ResetToRefPose();return true;}
  auto SampleGesture=[&](FPoseContext& Dest){
   if(PrevGesture&&GestureBlend<.999f){
    FPoseContext From(Dest),To(Dest);
    Sample(PrevGesture,PrevGestureTime,From);Sample(Gesture,GestureTime,To);
    Mix(From,To,GestureBlend,Dest);
   }else Sample(Gesture,GestureTime,Dest);
  };
  if(Gesture&&GestureWeight>.999f){SampleGesture(O);return true;}
  FPoseContext Ground(O),Surface(O),Airborne(O);
  FPoseContext* Current=&Ground;
  SampleGround(Ground);
  if(C&&Crouch>.001f){
   FPoseContext Low(O);
   const float T=FMath::Frac(Phase+.64583333f);
   Sample(C,T*C->GetPlayLength(),Low);
   const float Still=1.f-FMath::SmoothStep(4.f,120.f,Speed);
   if(Still>.001f){
    FPoseContext Opposite(O),Balanced(O);Sample(C,FMath::Frac(T+.5f)*C->GetPlayLength(),Opposite);
    Mix(Low,Opposite,.5f*Still,Balanced);Mix(Ground,Balanced,Crouch,Surface);
   }else Mix(Ground,Low,Crouch,Surface);
   Current=&Surface;
  }
  if(Air>.001f){
   FPoseContext JumpP(O);Sample(J,AirPosition*J->GetPlayLength(),JumpP);
   Mix(*Current,JumpP,Air,Airborne);Current=&Airborne;
  }
  Posture(Current->Pose);
  if(Gesture&&GestureWeight>.001f){FPoseContext Action(O);SampleGesture(Action);Mix(*Current,Action,GestureWeight,O);}
  else{O.Pose.CopyBonesFrom(Current->Pose);O.Curve=Current->Curve;O.CustomAttributes=Current->CustomAttributes;}
  return true;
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
 const bool R2=QFRemodeled(W);const bool Tailored=W->GetMapName().Contains(TEXT("CampusDesktop_Blender_PhysicalFinish"));
 auto* Sk=Tailored?QFAsset<USkeletalMesh>(TEXT("SK_Fold_Player"),true):nullptr;
 if(!Sk)Sk=QFAsset<USkeletalMesh>(TEXT("SK_QF_Player"),R2);
 if(!Sk)return;
 if(!QFAsset<UAnimSequence>(TEXT("A_QF_Idle"),R2)||!QFAsset<UAnimSequence>(TEXT("A_QF_Walk"),R2)||!QFAsset<UAnimSequence>(TEXT("A_QF_Run"),R2)||!QFAsset<UAnimSequence>(TEXT("A_QF_Jump"),R2))return;
 auto* Mesh=P->GetMesh();Mesh->SetSkeletalMeshAsset(Sk);QFApplyUniformFinish(Mesh,TEXT("Player"));Mesh->SetRelativeLocationAndRotation(FVector(0,0,-P->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()),FRotator::ZeroRotator);
 Mesh->SetRelativeScale3D(FVector::OneVector);Mesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
 Mesh->SetAnimInstanceClass(UQingfuStudentAnim::StaticClass());Applied=P;
 UE_LOG(LogTemp,Display,TEXT("QINGFU_ORIGINAL_STUDENT %s scale=%s"),*Sk->GetPathName(),*Mesh->GetRelativeScale3D().ToString());
}

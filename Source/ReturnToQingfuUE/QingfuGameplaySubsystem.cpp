#include "QingfuGameplaySubsystem.h"
#include "QingfuPhysicalUniform.h"
#include "QingfuStudentAnim.h"
#if __has_include("QingfuGameplayAudioSubsystem.h")
#include "QingfuGameplayAudioSubsystem.h"
#define QF_HAS_GAMEPLAY_AUDIO 1
#else
#define QF_HAS_GAMEPLAY_AUDIO 0
#endif
#include "Animation/AnimationAsset.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"
#include "Widgets/SCompoundWidget.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/Anchors.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SConstraintCanvas.h"
#include "Widgets/Text/STextBlock.h"

DEFINE_LOG_CATEGORY_STATIC(LogQingfuGameplay, Log, All);
namespace QFGameplay
{
enum class EPanel : uint8 { None,Map,Journal,Ni,Wang,Pair,Pause,ConfirmQuit };
enum class EBuddy : uint8 { Idle,Follow,Wait };
struct FPlace {FString Id,Name,Action,Line;FVector Feet=FVector::ZeroVector;float Yaw=0,Radius=0;};
struct FTrail {FVector P;bool Low=false,Hop=false;};
struct FChoice {FString Text,Code;};
struct FLine {FString Text;TArray<FChoice> Choices;};
using J= TSharedPtr<FJsonObject>;
using JV= TSharedPtr<FJsonValue>;
static J ReadObject(const TCHAR* File)
{
 FString S;const FString P=FPaths::ProjectContentDir()/TEXT("CampusData")/File;
 if(!FFileHelper::LoadFileToString(S,*P)){UE_LOG(LogQingfuGameplay,Error,TEXT("Missing CampusData/%s"),File);return nullptr;}
 J O;auto R=TJsonReaderFactory<>::Create(S);if(!FJsonSerializer::Deserialize(R,O)||!O.IsValid()){UE_LOG(LogQingfuGameplay,Error,TEXT("Invalid JSON %s"),File);return nullptr;}return O;
}
static bool ReadArray(const TCHAR* File,TArray<JV>& V)
{
 FString S;const FString P=FPaths::ProjectContentDir()/TEXT("CampusData")/File;if(!FFileHelper::LoadFileToString(S,*P))return false;
 auto R=TJsonReaderFactory<>::Create(S);return FJsonSerializer::Deserialize(R,V);
}
static TArray<JV> Field(const J& O,const TCHAR* Name){const TArray<JV>* A=nullptr;return O.IsValid()&&O->TryGetArrayField(Name,A)&&A?*A:TArray<JV>();}
static FString Str(const J& O,const TCHAR* F){FString V;if(O)O->TryGetStringField(F,V);return V;}
static double Num(const J& O,const TCHAR* F,double Def=0){double V=Def;if(O)O->TryGetNumberField(F,V);return V;}
static bool Bool(const J& O,const TCHAR* F){bool V=false;if(O)O->TryGetBoolField(F,V);return V;}
static FString Level(const UWorld* W){return W ? UGameplayStatics::GetCurrentLevelName(W,true):FString();}
static bool IsGameMap(const UWorld* W){const FString L=Level(W);return L.StartsWith(TEXT("CampusDesktop"))||L.StartsWith(TEXT("NorthPlaza"));}
static FVector Foot(AActor* A){if(!A)return FVector::ZeroVector;FVector P=A->GetActorLocation();if(auto* C=Cast<ACharacter>(A))P.Z-=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();return P;}
static bool OnGround(ACharacter* C){return C&&C->GetCharacterMovement()&&C->GetCharacterMovement()->IsMovingOnGround();}
static int32 Digit(FKey K){const FKey Keys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};for(int32 I=0;I<9;++I)if(K==Keys[I])return I;return INDEX_NONE;}
static FString WKey(const FString& Topic,bool Returning,bool Together){return Topic+TEXT("|")+(Returning?TEXT("1"):TEXT("0"))+(Together?TEXT("1"):TEXT("0"));}
static const TCHAR* QFJournalSlot(){return FParse::Param(FCommandLine::Get(),TEXT("QFCampusUXTest"))?TEXT("Qingfu_NativeUX_TestOnly"):TEXT("ReturnToQingfu_CompanionJournal_v1");}
class SPanelKeys : public SCompoundWidget
{
public:
 SLATE_BEGIN_ARGS(SPanelKeys){} SLATE_DEFAULT_SLOT(FArguments,Content) SLATE_END_ARGS()
 TFunction<bool(FKey)> KeyHandler;
 void Construct(const FArguments& A){ChildSlot[A._Content.Widget];}
 virtual bool SupportsKeyboardFocus() const override{return true;}
 virtual FReply OnPreviewKeyDown(const FGeometry& G,const FKeyEvent& E) override
 {if(KeyHandler&&!E.IsRepeat()&&KeyHandler(E.GetKey()))return FReply::Handled();return SCompoundWidget::OnPreviewKeyDown(G,E);}
};
}
using namespace QFGameplay;

struct FQingfuGameplayState
{
 UQingfuGameplaySubsystem* O=nullptr;UWorld* W() const{return O->GetWorld();}
 TWeakObjectPtr<APlayerController> PC;TWeakObjectPtr<ACharacter> Player,Ni,Wang;
 TWeakObjectPtr<ACameraActor> PhotoCamera;TWeakObjectPtr<AActor> OldView;
 TWeakObjectPtr<USpringArmComponent> Boom;
 TWeakObjectPtr<UCameraComponent> FollowCamera;
 FVector CameraOffset=FVector::ZeroVector,SeatFocus=FVector::ZeroVector;
 double SmoothedHeight=0.;float AddedFOV=0.f;
 bool bCameraReady=false;
 TWeakObjectPtr<UGameViewportClient> VP;TSharedPtr<SWidget> Overlay,PanelWidget;
 TArray<FPlace> Seats,Places,Stops;TMap<FString,FLine> Dialogue;TMap<FString,FString> NiLines;
 TArray<FChoice> Choices;FVector NiHome=FVector::ZeroVector,WangHome=FVector::ZeroVector,SeatReturn=FVector::ZeroVector,PreviousPlayerFoot=FVector::ZeroVector;
 float NiYaw=0,OffsetY=0,Age=0,NextHud=0,Gesture=0,Stuck=0;double Best=1.e15;
 TArray<FTrail> Trail;TOptional<FTrail> Takeoff;
 TSet<FString> Stamps;FString Goal,Topic,Text,Title,Prompt,Toast,LastClip,LastWClip;double ToastUntil=0;
 EPanel Panel=EPanel::None;EBuddy Buddy=EBuddy::Idle;
 bool bOwnPause=false,bPilot=false,bData=false,bStarted=false,bNPCs=false,bSeated=false,bMetNi=false,bMetWang=false,bWangReturning=false,bNiReturning=false,bInputHeld=false,bOldCursor=false,bPhotoHidden=false,bHavePrevious=false,bSavedSeatMesh=false;
 bool bTransientNi=false,bTransientWang=false;int32 ClosestSeat=INDEX_NONE;float SeatYaw=0,PhotoNiYaw=0,PhotoWangYaw=0;
 EAnimationMode::Type OldSeatMode=EAnimationMode::AnimationBlueprint;TWeakObjectPtr<UAnimationAsset> OldSeatSingle;bool bOldSeatLoop=false,bOldSeatPlaying=false;float OldSeatPos=0;
 FVector OldMeshTranslation=FVector::ZeroVector;FRotator OldMeshRotation=FRotator::ZeroRotator;
 TMap<FString,UAnimSequence*> Anim;TSet<FString> TriedAnim;
 UGameViewportClient* Viewport()const{return PC.IsValid()&&PC->GetLocalPlayer()?PC->GetLocalPlayer()->ViewportClient:nullptr;}
 FVector From(double X,double Y,double Z)const{return FVector(X*100.,Z*100.+OffsetY,Y*100.);}
 FPlace Place(const J& P)const{FPlace V;V.Id=Str(P,TEXT("id"));V.Name=Str(P,TEXT("name"));V.Action=Str(P,TEXT("action"));V.Line=Str(P,TEXT("line"));V.Feet=From(Num(P,TEXT("x")),Num(P,TEXT("y")),Num(P,TEXT("z")));V.Radius=Num(P,TEXT("radius"))*100.;V.Yaw=FMath::RadiansToDegrees(Num(P,TEXT("heading")))-90.;return V;}
 bool InMap(const FVector& P)const {const double X=P.X*.01,Z=(P.Y-OffsetY)*.01;return !bPilot||(X>=-30.&&X<=30.&&Z>=-92.&&Z<=-27.);}
 void Announce(const FString& S){Toast=S;ToastUntil=W()->GetTimeSeconds()+3.4;UE_LOG(LogQingfuGameplay,Display,TEXT("%s"),*S);}
 bool Load()
 {
  bPilot=Level(W()).StartsWith(TEXT("NorthPlaza"));OffsetY=bPilot?5950.f:0.f;
  J N=ReadObject(TEXT("npc.json")),Meta=ReadObject(TEXT("interaction-native.json"));TArray<JV> A;
  if(!N||!Meta||!ReadArray(TEXT("landmarks.json"),A))return false;
  for(const auto& V:A){auto Pl=Place(V->AsObject());if(InMap(Pl.Feet))Places.Add(Pl);}
  A.Reset();if(!ReadArray(TEXT("seats.json"),A))return false;
  const auto SeatY=Field(Meta,TEXT("seatY"));if(SeatY.Num()!=A.Num())return false;
  for(int32 I=0;I<A.Num();++I){auto Pl=Place(A[I]->AsObject());Pl.Feet.Z=SeatY[I]->AsNumber()*100.;if(InMap(Pl.Feet))Seats.Add(Pl);}
  const auto Ns=Field(N,TEXT("schoolmates"));if(Ns.Num()!=2)return false;NiHome=Place(Ns[0]->AsObject()).Feet;WangHome=Place(Ns[1]->AsObject()).Feet;
  const J* H=nullptr;if(N->TryGetObjectField(TEXT("companionHome"),H)&&H)NiYaw=Place(*H).Yaw;
  for(auto V:Field(N,TEXT("stops")))Stops.Add(Place(V->AsObject()));
  for(auto V:Field(N,TEXT("wangDialogueVariants"))){J R=V->AsObject();FLine L;L.Text=Str(R,TEXT("line"));for(auto C:Field(R,TEXT("options"))){J P=C->AsObject();L.Choices.Add({Str(P,TEXT("label")),TEXT("wang:")+Str(P,TEXT("to"))});}Dialogue.Add(WKey(Str(R,TEXT("topic")),Bool(R,TEXT("returning")),Bool(R,TEXT("together"))),L);}
  const J* Lines=nullptr;if(Meta->TryGetObjectField(TEXT("niLines"),Lines)&&Lines)for(auto& Pair:(*Lines)->Values)NiLines.Add(FString(Pair.Key.ToView()),Pair.Value->AsString());
  if(auto* Save=Cast<UQingfuGameplayProgress>(UGameplayStatics::LoadGameFromSlot(QFJournalSlot(),0)))for(auto& S:Save->Stamps)if(Stops.ContainsByPredicate([&](auto& Stop){return Stop.Id==S;}))Stamps.Add(S);
  return !Seats.IsEmpty()&&!Places.IsEmpty()&&Stops.Num()==5&&Dialogue.Num()==36&&NiLines.Num()==5;
 }
 UAnimSequence* Clip(const FString& Id)
 {
  if(auto* V=Anim.Find(Id))return *V;if(TriedAnim.Contains(Id))return nullptr;TriedAnim.Add(Id);FString N=TEXT("A_QF_")+Id;
  const bool R2=Level(W()).StartsWith(TEXT("CampusDesktop_Blender")) && Level(W())!=TEXT("CampusDesktop_Blender");
  for(auto Base:{R2?TEXT("/Game/Qingfu/Characters/R2/Player/"):TEXT("/Game/Qingfu/Characters/Player/"),TEXT("/Game/Qingfu/Characters/Animations/")}){auto* V=LoadObject<UAnimSequence>(nullptr,*(FString(Base)+N+TEXT(".")+N));if(V){Anim.Add(Id,V);O->ResidentAssets.Add(V);return V;}}return nullptr;
 }
 bool Play(ACharacter* C,const FString& Id,bool Loop=true)
 {
  if(!C||!C->GetMesh()||!C->GetMesh()->GetSkeletalMeshAsset())return false;auto* A=Clip(Id);if(!A||A->GetSkeleton()!=C->GetMesh()->GetSkeletalMeshAsset()->GetSkeleton())return false;
  C->GetMesh()->PlayAnimation(A,Loop);return true;
 }
 void CharacterPose(ACharacter* C,const FString& Id,FString& Previous)
 {
  if(!C||Id==Previous)return;
  USkeletalMeshComponent* MC=C->GetMesh();
  if(auto* Native=MC?Cast<UQingfuStudentAnim>(MC->GetAnimInstance()):nullptr){
   const bool Action=Id==TEXT("HighFive")||Id==TEXT("Talk")||Id==TEXT("Photo");
   auto* A=Action?Clip(Id):nullptr;
   USkeletalMesh* SkelMesh=MC->GetSkeletalMeshAsset();
   Native->GestureClip=A&&SkelMesh&&A->GetSkeleton()==SkelMesh->GetSkeleton()?A:nullptr;
   Native->bLoopGesture=Id==TEXT("Talk");
  }else if(!Play(C,Id,Id!=TEXT("HighFive")&&Id!=TEXT("Jump")))Play(C,TEXT("Idle"));
  Previous=Id;
 }
 ACharacter* FindOrSpawn(FName Tag,const TCHAR* Key,const FVector& F,float Yaw,bool& Owned)
 {
  for(TActorIterator<ACharacter> It(W());It;++It)if(It->ActorHasTag(Tag))return *It;
  FString Name=FString(TEXT("SK_QF_"))+Key;const bool R2=Level(W()).StartsWith(TEXT("CampusDesktop_Blender")) && Level(W())!=TEXT("CampusDesktop_Blender");FString Path=FString(R2?TEXT("/Game/Qingfu/Characters/R2/"):TEXT("/Game/Qingfu/Characters/"))+Key+TEXT("/")+Name+TEXT(".")+Name;
  USkeletalMesh* Mesh=nullptr;
  if(Level(W()).StartsWith(TEXT("CampusDesktop_Blender_PhysicalFinish"))){
   Mesh=LoadObject<USkeletalMesh>(nullptr,*Path.Replace(TEXT("SK_QF_"),TEXT("SK_Fold_")));
  }
  if(!Mesh)Mesh=LoadObject<USkeletalMesh>(nullptr,*Path);
  if(!Mesh){UE_LOG(LogQingfuGameplay,Warning,TEXT("Missing source character %s; interaction anchor remains available, not exhibiting a substitute face."),*Path);return nullptr;}
  FActorSpawnParameters P;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
  auto* A=W()->SpawnActor<AQingfuGameplayNPC>(F+FVector(0,0,89.5),FRotator(0,Yaw,0),P);
  if(!A)return nullptr;Owned=true;A->Tags.AddUnique(Tag);A->GetMesh()->SetSkeletalMesh(Mesh);QFApplyUniformFinish(A->GetMesh(),Key);A->GetMesh()->SetRelativeLocation(FVector(0,0,-89.5));A->GetMesh()->SetRelativeRotation(FRotator::ZeroRotator);
  if(Tag==FName(TEXT("QF.Wang"))){A->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);A->GetCharacterMovement()->DisableMovement();} // the static actor's AABB already exists in CampusData.
  auto* BaseClip=Clip(TEXT("Idle"));
  if(R2&&BaseClip&&BaseClip->GetSkeleton()==Mesh->GetSkeleton()&&Clip(TEXT("Walk"))&&Clip(TEXT("Run"))&&Clip(TEXT("Jump")))
   A->GetMesh()->SetAnimInstanceClass(UQingfuStudentAnim::StaticClass());
  else Play(A,TEXT("Idle"));
  return A;
 }
 void SyncAudio(){
#if QF_HAS_GAMEPLAY_AUDIO
  if(auto* Audio=W()->GetSubsystem<UQingfuGameplayAudioSubsystem>()){Audio->SetCompanionActor(Ni.Get());Audio->SetMenuDucked(Panel!=EPanel::None);Audio->SetListenerSeated(bSeated);}
#endif
 }
 void EnsureNPCs(){if(bNPCs)return;bNPCs=true;Ni=FindOrSpawn(TEXT("QF.Ni"),TEXT("Ni"),NiHome,NiYaw,bTransientNi);Wang=FindOrSpawn(TEXT("QF.Wang"),TEXT("Wang"),WangHome,90.f-FMath::RadiansToDegrees(.22f),bTransientWang);SyncAudio();}
 FVector NFeet()const{return Ni.IsValid()?Foot(Ni.Get()):NiHome;}
 FVector WFeet()const{return Wang.IsValid()?Foot(Wang.Get()):WangHome;}
 bool Clear(const FVector& A,const FVector& B)const{
  FCollisionQueryParams Q(SCENE_QUERY_STAT(QingfuTalkLine),false);Q.AddIgnoredActor(Player.Get());if(Ni.IsValid())Q.AddIgnoredActor(Ni.Get());if(Wang.IsValid())Q.AddIgnoredActor(Wang.Get());
  FVector D=(B-A).GetSafeNormal2D();const FVector Eye(0,0,104);
  // Trim the last 35 cm so Wang's authored static body does not obstruct his own interaction ray.
  const double Len=FVector::Dist2D(A,B);if(Len<72)return true;
  return !W()->LineTraceTestByChannel(A+Eye+D*32.,B+Eye-D*35.,ECC_Visibility,Q);
 }
 bool Near(const FVector& F,float Range)const{if(!Player.IsValid()||bSeated||!OnGround(Player.Get()))return false;auto P=Foot(Player.Get());return FVector::Dist2D(P,F)<=Range&&FMath::Abs(P.Z-F.Z)<85&&Clear(P,F);}
 bool NearNi(float R=335)const{return Near(NFeet(),R)&&(!Ni.IsValid()||OnGround(Ni.Get()));}
 bool Together()const{return Ni.IsValid()&&Wang.IsValid()&&FVector::Dist2D(NFeet(),NiHome)<12&&OnGround(Ni.Get())&&!Ni->bIsCrouched;}
 int32 NearSeat()const{if(!Player.IsValid()||!OnGround(Player.Get()))return INDEX_NONE;const auto P=Foot(Player.Get());return Seats.IndexOfByPredicate([&](auto& V){return FVector::Dist2D(V.Feet,P)<168&&FMath::Abs(V.Feet.Z-P.Z)<85;});}
 int32 StopIndex()const{if(Buddy!=EBuddy::Follow||!NearNi(440))return INDEX_NONE;const auto P=Foot(Player.Get());return Stops.IndexOfByPredicate([&](auto& S){return !Stamps.Contains(S.Id)&&FVector::Dist2D(P,S.Feet)<=S.Radius&&FVector::Dist2D(NFeet(),S.Feet)<=S.Radius+150;});}
 void ResetTrail(){Trail.Reset();Takeoff.Reset();Stuck=0;Best=1.e15;if(Ni.IsValid())Ni->GetCharacterMovement()->StopMovementImmediately();}
 void Wait(){if(Buddy!=EBuddy::Idle)Buddy=EBuddy::Wait;ResetTrail();}
 void End(){Buddy=EBuddy::Idle;Goal.Reset();ResetTrail();}
 void Home(){End();if(Ni.IsValid()){Ni->SetActorLocationAndRotation(NiHome+FVector(0,0,Ni->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+1),FRotator(0,NiYaw,0),false,nullptr,ETeleportType::TeleportPhysics);Ni->GetCharacterMovement()->SetMovementMode(MOVE_Walking);}}
 void Follow(float Dt);
 void UpdateCamera(float Dt);
 void RestoreCamera(){
  if(Boom.IsValid())Boom->TargetOffset-=CameraOffset;
  if(FollowCamera.IsValid())FollowCamera->SetFieldOfView(FollowCamera->FieldOfView-AddedFOV);
  CameraOffset=FVector::ZeroVector;AddedFOV=0.f;bCameraReady=false;
  Boom.Reset();FollowCamera.Reset();
 }
 void RefreshUI();void MakeMenu();void Show(EPanel P);void Close();void Execute(const FString& Cmd);
 void Hud();void Update(float Dt);void ClearView();void Photo();void Seat(int32 I);void Stand();void Teleport(int32 I);
 void Add(const FString& T,const FString& C){Choices.Add({T,C});}
 void Speak(EPanel Which,const FString& T){Topic=T;Show(Which);}
 void Quit(){RestoreCamera();if(bSeated)Stand();Close();if(auto* V=VP.Get()){if(Overlay)V->RemoveViewportWidgetContent(Overlay.ToSharedRef());}Overlay.Reset();VP.Reset();if(bTransientNi&&Ni.IsValid())Ni->Destroy();if(bTransientWang&&Wang.IsValid())Wang->Destroy();}
};

void FQingfuGameplayState::UpdateCamera(float Dt)
{
 auto* P=Player.Get();
 if(!P||!PC.IsValid()||PC->GetViewTarget()!=P||PhotoCamera.IsValid()||Dt<=0.f)return;
 if(!Boom.IsValid()||!FollowCamera.IsValid()){
  RestoreCamera();
  auto* Camera=P->FindComponentByClass<UCameraComponent>();
  auto* Arm=Camera?Cast<USpringArmComponent>(Camera->GetAttachParent()):nullptr;
  if(!Arm||!Camera->IsActive()||Arm->TargetArmLength<100.f)return;
  Boom=Arm;FollowCamera=Camera;
 }
 // Keep the existing camera, its controller rotation, arm length and collision probe.
 // Filter step height and crouch motion in world Z without lagging aim or horizontal travel.
 const FVector Center=P->GetActorLocation();
 const bool Cut=!bCameraReady||!bHavePrevious||Dt>.2f||FVector::DistSquared(Foot(P),PreviousPlayerFoot)>FMath::Square(300.);
 const bool InAir=P->GetCharacterMovement()->IsFalling();
 const float Response=1.f-FMath::Exp(-Dt*(InAir?26.f:14.f));
 SmoothedHeight=Cut?Center.Z:FMath::Lerp(SmoothedHeight,Center.Z,Response);
 const FVector Offset=FVector(0.,0.,FMath::Clamp(SmoothedHeight-Center.Z,-18.,18.));
 const FVector Desired=bSeated?SeatFocus:Offset;
 const FVector NewOffset=Cut?Desired:FMath::Lerp(CameraOffset,Desired,1.f-FMath::Exp(-Dt*(bSeated?9.f:22.f)));
 Boom->TargetOffset+=NewOffset-CameraOffset;
 CameraOffset=NewOffset;
 const float Fast=FMath::SmoothStep(310.f,600.f,float(P->GetVelocity().Size2D()));
 const float DesiredFOV=!bSeated&&Panel==EPanel::None&&!Boom->IsCollisionFixApplied()?3.f*Fast:0.f;
 const float NextFOV=Cut?0.f:FMath::Lerp(AddedFOV,DesiredFOV,1.f-FMath::Exp(-Dt*6.f));
 if(FMath::Abs(NextFOV-AddedFOV)>.0001f||Cut){
  FollowCamera->SetFieldOfView(FollowCamera->FieldOfView+(NextFOV-AddedFOV));AddedFOV=NextFOV;
 }
 bCameraReady=true;
}

void FQingfuGameplayState::Follow(float Dt)
{
 if(!Ni.IsValid()||!Player.IsValid())return;
 auto* N=Ni.Get();auto* P=Player.Get();auto* M=N->GetCharacterMovement();const FVector NF=NFeet(),PF=Foot(P);const double Away=FVector::Dist2D(NF,PF);
 Gesture=FMath::Max(0.f,Gesture-Dt);
 if(Buddy==EBuddy::Follow&&Panel==EPanel::None&&Gesture<=.28&&!bSeated){
  if(Away>2800||Trail.Num()>85){Wait();Announce(TEXT("倪文一留在原地等你，地图上的金点是他。"));}
  else{
   if(!OnGround(P)){if(!Takeoff.IsSet())Takeoff=Trail.Num()?Trail.Last():FTrail{PF,bool(P->bIsCrouched),false};}
   else if(Takeoff.IsSet()){const auto T=Takeoff.GetValue();if(FVector::Dist2D(T.P,PF)>105||PF.Z-T.P.Z>23){if(Trail.IsEmpty()||FVector::Dist2D(Trail.Last().P,T.P)>20)Trail.Add(T);Trail.Add({PF,bool(P->bIsCrouched),true});}else if(Trail.IsEmpty()||FVector::Dist2D(Trail.Last().P,PF)>35)Trail.Add({PF,bool(P->bIsCrouched),false});Takeoff.Reset();}
   else if(Trail.IsEmpty()||FVector::Dist2D(Trail.Last().P,PF)>58||Trail.Last().Low!=P->bIsCrouched)Trail.Add({PF,bool(P->bIsCrouched),false});
   while(Trail.Num()>1&&FVector::Dist2D(NF,Trail[0].P)<31&&FMath::Abs(NF.Z-Trail[0].P.Z)<60){Trail.RemoveAt(0);Stuck=0;Best=1.e15;}
   if(Trail.Num()&&Away>148){auto& T=Trail[0];const double D=FVector::Dist2D(T.P,NF);bool Run=Away>425||T.Hop;
    if(T.Low)N->Crouch();else N->UnCrouch();M->MaxWalkSpeed=Run?600.f:275.f;
    if(D>14){const FVector Dir=(T.P-NF).GetSafeNormal2D();N->AddMovementInput(Dir,FMath::Clamp(float(D/(Run?68.:42.)),.27f,1.f),true);if(T.Hop&&OnGround(N)&&D>100&&D<420&&N->GetVelocity().Size2D()>150&&!T.Low){N->Jump();T.Hop=false;}}
    if(D<Best-8.5){Best=D;Stuck=0;}else if(D>14)Stuck+=Dt;if(Stuck>2.7f){Wait();Announce(TEXT("前面走不通，倪文一在这里等你。"));}
   }}
 }
 const double Speed=N->GetVelocity().Size2D();FString ClipName=Gesture>.01?TEXT("HighFive"):Panel==EPanel::Pair?TEXT("Photo"):Panel==EPanel::Ni?TEXT("Talk"):!OnGround(N)?TEXT("Jump"):Speed>435?TEXT("Run"):Speed>9?(N->bIsCrouched?TEXT("CrouchWalk"):TEXT("Walk")):TEXT("Idle");
 CharacterPose(N,ClipName,LastClip);
 const FString WC=Panel==EPanel::Pair?TEXT("Photo"):Panel==EPanel::Wang?TEXT("Talk"):TEXT("Idle");CharacterPose(Wang.Get(),WC,LastWClip);
}

void FQingfuGameplayState::Seat(int32 I)
{
 if(!Seats.IsValidIndex(I)||!Player.IsValid()||!OnGround(Player.Get()))return;const auto S=Seats[I];auto* P=Player.Get();auto* Sk=P->GetMesh();
 if(!Sk)return;SeatReturn=P->GetActorLocation();SeatYaw=P->GetActorRotation().Yaw;OldMeshTranslation=Sk->GetRelativeLocation();OldMeshRotation=Sk->GetRelativeRotation();
 OldSeatMode=Sk->GetAnimationMode();bSavedSeatMesh=true;OldSeatSingle.Reset();
 if(OldSeatMode==EAnimationMode::AnimationSingleNode)if(auto* A=Sk->GetSingleNodeInstance()){OldSeatSingle=A->GetCurrentAsset();bOldSeatLoop=A->IsLooping();bOldSeatPlaying=A->IsPlaying();OldSeatPos=A->GetCurrentTime();}
 P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();bSeated=true;SyncAudio();
 // Exactly like Walker.interact(): keep the physics capsule in its safe approach position; move the renderable body onto the seat.
 const float Delta=S.Yaw-SeatYaw;const FVector DeltaWorld=S.Feet-Foot(P);Sk->SetWorldLocation(Sk->GetComponentLocation()+DeltaWorld);Sk->AddWorldRotation(FRotator(0,Delta,0));
 SeatFocus=DeltaWorld+FVector(0.,0.,-22.);
 const bool Posed=Play(P,TEXT("Sit"),false);
 if(Posed)if(auto* A=Sk->GetSingleNodeInstance()){A->SetPosition(A->GetLength(),false);A->SetPlaying(false);}
 Announce(Posed?TEXT("已坐下 · E 起身"):TEXT("已就座 · 当前角色未绑定坐姿，E 起身"));
}
void FQingfuGameplayState::Stand()
{
 if(!bSeated)return;bSeated=false;
 if(auto* P=Player.Get()){if(auto* Sk=P->GetMesh();Sk&&bSavedSeatMesh){Sk->SetRelativeLocationAndRotation(OldMeshTranslation,OldMeshRotation);
  Sk->SetAnimationMode(OldSeatMode);if(OldSeatMode==EAnimationMode::AnimationSingleNode&&OldSeatSingle.IsValid()){Sk->PlayAnimation(OldSeatSingle.Get(),bOldSeatLoop);if(auto* S=Sk->GetSingleNodeInstance()){S->SetPosition(OldSeatPos,false);S->SetPlaying(bOldSeatPlaying);}}}
 P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);}
 bSavedSeatMesh=false;SyncAudio();
}
void FQingfuGameplayState::Teleport(int32 I)
{
 if(!Places.IsValidIndex(I)||!Player.IsValid())return;const auto D=Places[I];auto* P=Player.Get();
 if(bSeated)Stand();FVector Target=D.Feet+FVector(0,0,P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2);FRotator R(0,D.Yaw,0);
 // Test normal pawn collision at the actual authored target; do not tunnel through a wall or use a fabricated destination.
 if(!P->TeleportTo(Target,R,false,false)){Announce(TEXT("目的地当前被阻挡，已保留原位置。"));return;}
 P->GetCharacterMovement()->StopMovementImmediately();PC->SetControlRotation(R);Home();bHavePrevious=false;Close();Announce(TEXT("已抵达 · ")+D.Name);
}
void FQingfuGameplayState::ClearView()
{
 if(PhotoCamera.IsValid()){if(Ni.IsValid())Ni->SetActorRotation(FRotator(0,PhotoNiYaw,0));if(Wang.IsValid())Wang->SetActorRotation(FRotator(0,PhotoWangYaw,0));if(PC.IsValid()&&PC->GetViewTarget()==PhotoCamera.Get())PC->SetViewTarget(OldView.IsValid()?OldView.Get():Player.Get());PhotoCamera->Destroy();}PhotoCamera.Reset();OldView.Reset();
 if(bPhotoHidden&&Player.IsValid())Player->SetActorHiddenInGame(false);bPhotoHidden=false;
}
void FQingfuGameplayState::Photo()
{
 if(!Together()||!PC.IsValid())return;
 const FVector A=NiHome,B=WangHome,Mid=(A+B)*.5;
 int32 X=1920,Y=1080;PC->GetViewportSize(X,Y);const double Aspect=Y>0?double(X)/Y:16./9.;
 // Original 37deg vertical pairing shot; Unreal CameraComponent FOV is horizontal.
 const double V=FMath::DegreesToRadians(37.),HalfSpan=FMath::Abs(A.X-B.X)*.5+28.;
 const double D=FMath::Max(256.,HalfSpan/(FMath::Tan(V*.5)*FMath::Max(.35,Aspect)*.78));
 const FVector Pos=Mid+FVector(0,D,153),Aim=Mid+FVector(0,0,118);
 FActorSpawnParameters SP;SP.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
 auto* Cam=W()->SpawnActor<ACameraActor>(Pos,(Aim-Pos).Rotation(),SP);if(!Cam)return;
 Cam->GetCameraComponent()->FieldOfView=FMath::RadiansToDegrees(2.*FMath::Atan(FMath::Tan(V*.5)*Aspect));
 PhotoNiYaw=Ni->GetActorRotation().Yaw;PhotoWangYaw=Wang->GetActorRotation().Yaw;Ni->SetActorRotation(FRotator(0,90.f+FMath::RadiansToDegrees(.12f),0));Wang->SetActorRotation(FRotator(0,90.f-FMath::RadiansToDegrees(.12f),0));OldView=PC->GetViewTarget();PhotoCamera=Cam;PC->SetViewTarget(Cam);
 if(Player.IsValid()&&!Player->IsHidden()){Player->SetActorHiddenInGame(true);bPhotoHidden=true;}
}
void FQingfuGameplayState::Show(EPanel P)
{
 if(!PC.IsValid()||!Viewport())return;
 if(Panel==EPanel::Pair&&P!=EPanel::Pair)ClearView();
 if(Panel==EPanel::None){bOldCursor=PC->bShowMouseCursor;PC->SetIgnoreMoveInput(true);PC->SetIgnoreLookInput(true);bInputHeld=true;if(Player.IsValid())Player->GetCharacterMovement()->StopMovementImmediately();}
 Panel=P;if((P==EPanel::Pause||P==EPanel::ConfirmQuit)&&!UGameplayStatics::IsGamePaused(W()))bOwnPause=PC->SetPause(true);SyncAudio();if(P==EPanel::Pair&&!PhotoCamera.IsValid())Photo();
 RefreshUI();
}
void FQingfuGameplayState::Close()
{
 if(bOwnPause&&PC.IsValid()){PC->SetPause(false);bOwnPause=false;}if(Panel==EPanel::Pair)ClearView();Panel=EPanel::None;if(bInputHeld)SyncAudio();Choices.Reset();
 if(PanelWidget&&VP.IsValid())VP->RemoveViewportWidgetContent(PanelWidget.ToSharedRef());PanelWidget.Reset();
 if(bInputHeld&&PC.IsValid()){
  PC->SetIgnoreMoveInput(false);PC->SetIgnoreLookInput(false);PC->bShowMouseCursor=bOldCursor;FInputModeGameOnly Mode;PC->SetInputMode(Mode);
  if(FSlateApplication::IsInitialized())FSlateApplication::Get().SetAllUserFocusToGameViewport(EFocusCause::SetDirectly);
 }bInputHeld=false;
}
void FQingfuGameplayState::Execute(const FString& Cmd)
{
 if(Cmd==TEXT("close")){Close();return;}
 if(Cmd==TEXT("pause")){Show(EPanel::Pause);return;} if(Cmd==TEXT("quitConfirm")){Show(EPanel::ConfirmQuit);return;} if(Cmd==TEXT("quitDesktop")&&Panel==EPanel::ConfirmQuit){Close();UKismetSystemLibrary::QuitGame(W(),PC.Get(),EQuitPreference::Quit,false);return;}
 if(Cmd==TEXT("journal")){Show(EPanel::Journal);return;}
 if(Cmd==TEXT("map")){Show(EPanel::Map);return;}
 if(Cmd.StartsWith(TEXT("go:"))){Teleport(FCString::Atoi(*Cmd.Mid(3)));return;}
 if(Cmd.StartsWith(TEXT("ni:"))){Speak(EPanel::Ni,Cmd.Mid(3));return;}
 if(Cmd.StartsWith(TEXT("wang:"))){FString T=Cmd.Mid(5);if(T==TEXT("pair")){if(Together())Show(EPanel::Pair);}else Speak(EPanel::Wang,T);return;}
 if(Cmd==TEXT("invite")){if(Ni.IsValid()&&NearNi()){ResetTrail();Buddy=EBuddy::Follow;Trail.Add({Foot(Player.Get()),bool(Player->bIsCrouched),false});Close();Announce(TEXT("倪文一：走吧，你带路！想分头逛就让我等你。"));}else Announce(TEXT("请在倪文一身边邀请；未载入角色时不会模拟跟随。"));return;}
 if(Cmd==TEXT("wait")){Wait();Close();Announce(TEXT("倪文一：我在这儿等你。"));return;}
 if(Cmd==TEXT("end")){End();Close();Announce(TEXT("倪文一：那就先逛到这儿，回头见！"));return;}
 if(Cmd==TEXT("cheer")){if(NearNi(260)&&Gesture<=.45){Gesture=1.35f;Close();Announce(TEXT("击掌！"));}return;}
 if(Cmd.StartsWith(TEXT("goal:"))){FString Id=Cmd.Mid(5);Goal=(Goal==Id)?FString():Id;Close();Announce(Goal.IsEmpty()?TEXT("已清除标记"):TEXT("已标记同行目的地。"));return;}
 if(Cmd==TEXT("stamp")){int32 I=StopIndex();if(I==INDEX_NONE)return;const auto D=Stops[I];Stamps.Add(D.Id);if(Goal==D.Id)Goal.Reset();Gesture=1.35f;
 auto* S=Cast<UQingfuGameplayProgress>(UGameplayStatics::CreateSaveGameObject(UQingfuGameplayProgress::StaticClass()));bool OK=false;
 if(S){S->Stamps=Stamps.Array();S->Stamps.Sort();OK=UGameplayStatics::SaveGameToSlot(S,QFJournalSlot(),0);}Close();Announce((OK?TEXT("足迹已保存 · "):TEXT("本次已打卡，未能写入存档 · "))+D.Name);return;}
 if(Cmd==TEXT("capture")&&Panel==EPanel::Pair&&PhotoCamera.IsValid()){FScreenshotRequest::RequestScreenshot(false);Announce(TEXT("已请求保存无界面合影至 Saved/Screenshots。"));return;}
}
void FQingfuGameplayState::MakeMenu()
{
 Choices.Reset();Text.Reset();Title.Reset();
 if(Panel==EPanel::Pause){Title=TEXT("游戏已暂停");Text=TEXT("重返庆附 · 按 Esc 或选择继续返回校园。");Add(TEXT("继续游戏"),TEXT("close"));Add(TEXT("退出游戏"),TEXT("quitConfirm"));return;}
 if(Panel==EPanel::ConfirmQuit){Title=TEXT("退出到桌面？");Text=TEXT("已记录的手帐印章会保留。");Add(TEXT("取消，返回暂停菜单"),TEXT("pause"));Add(TEXT("确定退出到桌面"),TEXT("quitDesktop"));return;}
 if(Panel==EPanel::Map){
  Title=TEXT("校园地图");Text=FString::Printf(TEXT("可到达 %d 个原版地标。选地图上的编号或下方地名传送。"),Places.Num());
  for(int32 I=0;I<Places.Num();++I){const FString Label=FString::Printf(TEXT("%d · %s"),I+1,*Places[I].Name);Add(Label,TEXT("go:")+FString::FromInt(I));}
 }else if(Panel==EPanel::Journal){
  Title=TEXT("同行手帐");const FString Status=Buddy==EBuddy::Follow?TEXT("同行中"):Buddy==EBuddy::Wait?TEXT("原地等候"):TEXT("独自活动");
  Text=FString::Printf(TEXT("倪文一：%s  ·  足迹 %d / %d"),*Status,Stamps.Num(),Stops.Num());
  if(!Ni.IsValid())Text+=TEXT("\n原版人物模型尚未载入；可在原址读对话，同行与合影暂不可用。");
  if(Buddy!=EBuddy::Follow&&Ni.IsValid()&&NearNi())Add(Buddy==EBuddy::Wait?TEXT("继续同行"):TEXT("邀请倪文一同行"),TEXT("invite"));
  if(Buddy==EBuddy::Follow){Add(TEXT("让他原地等我"),TEXT("wait"));auto I=StopIndex();if(I!=INDEX_NONE)Add(Stops[I].Action,TEXT("stamp"));}
  if(Buddy!=EBuddy::Idle)Add(TEXT("结束本次同行"),TEXT("end"));
  for(const auto& S:Stops){if(Stamps.Contains(S.Id))Text+=TEXT("\n✓ ")+S.Name+TEXT(" · ")+S.Line;
   else if(Buddy!=EBuddy::Idle&&InMap(S.Feet))Add((Goal==S.Id?TEXT("取消标记 · "):TEXT("标记 · "))+S.Name,TEXT("goal:")+S.Id);}
  Add(TEXT("打开校园地图"),TEXT("map"));
 }else if(Panel==EPanel::Wang||Panel==EPanel::Pair){
  Title=TEXT("王志楠 · 北区广场校训石");const FString T=Panel==EPanel::Pair?TEXT("pair"):Topic;
  if(const auto* L=Dialogue.Find(WKey(T,bWangReturning,Together()))){Text=L->Text;Choices=L->Choices;}
  if(Panel==EPanel::Pair){Add(TEXT("保存无界面合影"),TEXT("capture"));Add(TEXT("继续聊天"),TEXT("wang:wang"));}
 }else if(Panel==EPanel::Ni){Title=TEXT("倪文一 · 校园同行");FString Key=Topic;if(Key==TEXT("hello"))Key=bNiReturning?TEXT("helloReturning"):TEXT("helloFirst");Text=NiLines.FindRef(Key);
  if(Topic==TEXT("hello")){Add(TEXT("去篮球场？"),TEXT("ni:court"));Add(TEXT("聊聊校训石旁怎么拍照。"),TEXT("ni:photo"));
   if(Buddy!=EBuddy::Follow&&Ni.IsValid())Add(Buddy==EBuddy::Wait?TEXT("继续同行"):TEXT("邀请倪文一同行"),TEXT("invite"));
   else if(Buddy==EBuddy::Follow){auto I=StopIndex();if(I!=INDEX_NONE)Add(Stops[I].Action,TEXT("stamp"));Add(TEXT("击个掌！"),TEXT("cheer"));Add(TEXT("在这儿等我"),TEXT("wait"));}
   Add(TEXT("打开同行手帐"),TEXT("journal"));
  }else{if(Topic!=TEXT("memory"))Add(TEXT("你最怀念这里的什么？"),TEXT("ni:memory"));Add(TEXT("再聊点别的。"),TEXT("ni:hello"));}
 }
 Add(Panel==EPanel::Ni||Panel==EPanel::Wang||Panel==EPanel::Pair?TEXT("回头见！"):TEXT("返回探索"),TEXT("close"));
}

void FQingfuGameplayState::Hud()
{
 auto* V=Viewport();if(!V||Overlay)return;VP=V;TWeakObjectPtr<UQingfuGameplaySubsystem> Weak=O;
 auto Button=[Weak](const TCHAR* Label,int32 Kind)->TSharedRef<SWidget>{
  return SNew(SButton).IsFocusable(false).Text(FText::FromString(Label)).OnClicked_Lambda([Weak,Kind](){if(auto* S=Weak.Get()){if(Kind==0)S->Interact();else if(Kind==1)S->OpenCampusMap();else if(Kind==2) S->OpenJournal();else if(S->State)S->State->Show(EPanel::Pause);}return FReply::Handled();});
 };
 Overlay=SNew(SOverlay).Visibility_Lambda([Weak](){auto* S=Weak.Get();return S&&S->State&&!S->IsMenuOpen()?EVisibility::SelfHitTestInvisible:EVisibility::Collapsed;})
 +SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(18,0,0,25)
 [SNew(SBorder).BorderBackgroundColor(FLinearColor(.03f,.05f,.07f,.84f)).Padding(8)
 [SNew(SVerticalBox)+SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).AutoWrapText(true).WrapTextAt(580.f).Text_Lambda([Weak](){
  if(auto* S=Weak.Get())if(auto St=S->State){const auto* W=S->GetWorld();return FText::FromString(W&&St->ToastUntil>W->GetTimeSeconds()?St->Toast:St->Prompt);}return FText::GetEmpty();})]
 +SVerticalBox::Slot().AutoHeight().Padding(0,4,0,0)[SNew(SHorizontalBox)
 +SHorizontalBox::Slot().AutoWidth()[Button(TEXT("E 互动"),0)]
 +SHorizontalBox::Slot().AutoWidth().Padding(4,0)[Button(TEXT("M 地图"),1)]
 +SHorizontalBox::Slot().AutoWidth()[Button(TEXT("J 手帐"),2)]+SHorizontalBox::Slot().AutoWidth().Padding(4,0)[Button(TEXT("Esc 暂停"),3)]]]];
 V->AddViewportWidgetContent(Overlay.ToSharedRef(),20);
}
void FQingfuGameplayState::RefreshUI()
{
 auto* V=Viewport();if(!V||!PC.IsValid())return;VP=V;
 if(PanelWidget)V->RemoveViewportWidgetContent(PanelWidget.ToSharedRef());MakeMenu();
 TWeakObjectPtr<UQingfuGameplaySubsystem> Weak=O;
 TSharedRef<SVerticalBox> Body=SNew(SVerticalBox);TSharedRef<SScrollBox> Scroll=SNew(SScrollBox);
 Body->AddSlot().AutoHeight().Padding(6)[SNew(STextBlock).Text(FText::FromString(Title)).Font(FCoreStyle::GetDefaultFontStyle("Bold",20))];
 Body->AddSlot().AutoHeight().Padding(6)[SNew(STextBlock).Text(FText::FromString(Text)).AutoWrapText(true).WrapTextAt(600.f)];
 if(Panel==EPanel::Map){
  // North is at the top (-Three.z). Preserve spatial proportions; the plots share their bounds with game movement.
  const double L=bPilot?-30.:-279.,R=bPilot?30.:125.,N=bPilot?-92.:-251.6,S=bPilot?-27.:245.;
  const double Scale=FMath::Min(235./(R-L),233./(S-N)),Width=(R-L)*Scale+24.,Height=(S-N)*Scale+22.;
  TSharedRef<SConstraintCanvas> Plot=SNew(SConstraintCanvas);
  auto Loc=[&](const FVector& P,double SX,double SY){return FMargin(9+(P.X*.01-L)*Scale,8+((P.Y-OffsetY)*.01-N)*Scale,SX,SY);};
  auto Dot=[&](FVector P,const FString& G,FLinearColor Color){Plot->AddSlot().Anchors(FAnchors(0,0)).Alignment(FVector2D(.5,.5)).Offset(Loc(P,19,17))
    [SNew(STextBlock).Text(FText::FromString(G)).ColorAndOpacity(Color).Justification(ETextJustify::Center)];};
  for(int32 I=0;I<Places.Num();++I){
   const auto& P=Places[I];Plot->AddSlot().Anchors(FAnchors(0,0)).Alignment(FVector2D(.5,.5)).Offset(Loc(P.Feet,19,15))
   [SNew(SButton).ContentPadding(FMargin(0)).ToolTipText(FText::FromString(P.Name)).OnClicked_Lambda([Weak,I](){if(auto* S0=Weak.Get())if(S0->State&&S0->State->Panel==EPanel::Map)S0->State->Teleport(I);return FReply::Handled();})
   [SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular",8)).Text(FText::AsNumber(I+1)).Justification(ETextJustify::Center)]];
  }
  if(Ni.IsValid()&&InMap(NFeet()))Dot(NFeet(),TEXT("●"),FLinearColor(1,.67f,.11f));
  if(Player.IsValid())Dot(Foot(Player.Get()),TEXT("◆"),FLinearColor(.25f,1,.8f));
  if(!Goal.IsEmpty())for(auto& G:Stops)if(G.Id==Goal&&InMap(G.Feet))Dot(G.Feet,TEXT("★"),FLinearColor(1,.45f,.2f));
  Body->AddSlot().AutoHeight().HAlign(HAlign_Center)[SNew(SBox).WidthOverride(Width).HeightOverride(Height)[SNew(SBorder).Padding(0).BorderBackgroundColor(FLinearColor(.09f,.16f,.17f,1))[Plot]]];
  Body->AddSlot().AutoHeight().Padding(6,2)[SNew(STextBlock).Text(FText::FromString(TEXT("◆ 玩家   ● 同伴   ★ 手帐目标   数字：地标")))];
 }
 for(int32 I=0;I<Choices.Num();++I){
  const auto& C=Choices[I];FString L=Panel!=EPanel::Map&&I<9?FString::Printf(TEXT("%d   %s"),I+1,*C.Text):C.Text;
  Scroll->AddSlot().Padding(2)[SNew(SButton).HAlign(HAlign_Left).ContentPadding(FMargin(8,4)).Text(FText::FromString(L)).OnClicked_Lambda([Weak,I](){if(auto* S=Weak.Get())S->Choose(I);return FReply::Handled();})];
 }
 Body->AddSlot().FillHeight(1)[Scroll];Body->AddSlot().AutoHeight().Padding(6)[SNew(STextBlock).Text(FText::FromString(TEXT("数字 1–9 选择 · Esc / 手柄 B 返回")))];
 TSharedRef<SPanelKeys> Keys=SNew(SPanelKeys)[SNew(SBorder).Padding(12).BorderBackgroundColor(FLinearColor(.055f,.07f,.085f,.97f))[Body]];
 Keys->KeyHandler=[Weak](FKey K){auto* S=Weak.Get();if(!S||!S->State)return false;if(K==EKeys::Escape||K==EKeys::Gamepad_FaceButton_Right){if(S->State->Panel==EPanel::ConfirmQuit)S->State->Show(EPanel::Pause);else S->ClosePanel();return true;}if((S->State->Panel==EPanel::Pause||S->State->Panel==EPanel::ConfirmQuit)&&(K==EKeys::M||K==EKeys::J))return true;const int32 I=Digit(K);if(I!=INDEX_NONE){S->Choose(I);return true;}if(K==EKeys::M){if(S->State->Panel==EPanel::Map)S->ClosePanel();else S->OpenCampusMap();return true;}if(K==EKeys::J){if(S->State->Panel==EPanel::Journal)S->ClosePanel();else S->OpenJournal();return true;}return false;};
 PanelWidget=SNew(SOverlay)+SOverlay::Slot().HAlign(Panel==EPanel::Pair?HAlign_Right:HAlign_Center).VAlign(VAlign_Center)
 [SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)[SNew(SBox).WidthOverride(Panel==EPanel::Pair?330.f:610.f).HeightOverride(Panel==EPanel::Pair?255.f:650.f)[Keys]]];
 V->AddViewportWidgetContent(PanelWidget.ToSharedRef(),70);FInputModeGameAndUI Mode;Mode.SetWidgetToFocus(Keys);Mode.SetHideCursorDuringCapture(false);PC->SetInputMode(Mode);PC->bShowMouseCursor=true;
}
void FQingfuGameplayState::Update(float Dt)
{
 auto* C=W()->GetFirstPlayerController();if(!C||!C->IsLocalController())return;
 auto* P=Cast<ACharacter>(C->GetPawn());if(!P||!C->GetLocalPlayer()||!C->GetLocalPlayer()->ViewportClient)return;
 if(C!=PC.Get()||P!=Player.Get()){RestoreCamera();if(PC.IsValid()){if(bSeated)Stand();Close();if(Overlay&&VP.IsValid())VP->RemoveViewportWidgetContent(Overlay.ToSharedRef());Overlay.Reset();}PC=C;Player=P;bHavePrevious=false;}
 if(!bStarted){bStarted=true;bData=Load();if(!bData){UE_LOG(LogQingfuGameplay,Error,TEXT("Interaction data incomplete on %s; existing movement unchanged"),*Level(W()));return;}EnsureNPCs();UE_LOG(LogQingfuGameplay,Display,TEXT("Started %s: %d seats, %d landmarks, %d journal stops, NiAsset=%d WangAsset=%d"),*Level(W()),Seats.Num(),Places.Num(),Stops.Num(),Ni.IsValid(),Wang.IsValid());}
 if(!bData)return;Hud();const FVector F=Foot(P);UpdateCamera(Dt);
 if(bHavePrevious&&FVector::Dist(F,PreviousPlayerFoot)>3000){if(bSeated)Stand();Home();Close();}PreviousPlayerFoot=F;bHavePrevious=true;
 Follow(FMath::Min(.1f,Dt));
 if(Panel!=EPanel::None)return;
 if(C->WasInputKeyJustPressed(EKeys::Escape)||C->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right)){Show(EPanel::Pause);return;}
 if(C->WasInputKeyJustPressed(EKeys::E)||C->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left)){O->Interact();return;}
 if(C->WasInputKeyJustPressed(EKeys::M)||C->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Up)){O->OpenCampusMap();return;}
 if(C->WasInputKeyJustPressed(EKeys::J)||C->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left)){O->OpenJournal();return;}
 Age+=Dt;if(Age<NextHud)return;NextHud=Age+.2f;
 if(bSeated)Prompt=TEXT("E 起身");else if(NearNi()||Near(WFeet(),290))Prompt=TEXT("E 和附近的同学互动");else if(NearSeat()!=INDEX_NONE)Prompt=TEXT("E 坐下");else if(Buddy==EBuddy::Wait)Prompt=TEXT("倪文一在原地等你，可在地图上找金点。");else if(Buddy==EBuddy::Follow)Prompt=TEXT("倪文一与你同行。J 打开手帐。");else Prompt=TEXT("自由探索 · 到北区校训石旁认识两位同学");
 if(!Goal.IsEmpty()&&StopIndex()==INDEX_NONE)for(auto& S:Stops)if(S.Id==Goal){Prompt+=FString::Printf(TEXT("   ★ %s · %.0f m"),*S.Name,FVector::Dist2D(F,S.Feet)*.01);break;}
 if(int32 I=StopIndex();I!=INDEX_NONE)Prompt=TEXT("E 互动打卡 · ")+Stops[I].Name;
}

AQingfuGameplayNPC::AQingfuGameplayNPC()
{
 PrimaryActorTick.bCanEverTick=true;GetCapsuleComponent()->InitCapsuleSize(29.f,89.5f);GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 bUseControllerRotationYaw=false;auto* M=GetCharacterMovement();M->bRunPhysicsWithNoController=true;M->bOrientRotationToMovement=true;M->RotationRate=FRotator(0,630.f,0);
 M->MaxWalkSpeed=275;M->MaxWalkSpeedCrouched=145;M->MaxStepHeight=22.1f;M->JumpZVelocity=550;M->GravityScale=1600.f/980.f;M->GetNavAgentPropertiesRef().bCanCrouch=true;
}
bool UQingfuGameplaySubsystem::DoesSupportWorldType(EWorldType::Type T) const{return T==EWorldType::Game||T==EWorldType::PIE;}
bool UQingfuGameplaySubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
 const auto* W=Cast<UWorld>(Outer);return Super::ShouldCreateSubsystem(Outer)&&W&&DoesSupportWorldType(W->WorldType)&&W->GetNetMode()!=NM_DedicatedServer&&!FParse::Param(FCommandLine::Get(),TEXT("QingfuBench"))&&IsGameMap(W);
}
void UQingfuGameplaySubsystem::Initialize(FSubsystemCollectionBase& C){Super::Initialize(C);State=MakeShared<FQingfuGameplayState>();State->O=this;}
void UQingfuGameplaySubsystem::Deinitialize(){if(State)State->Quit();State.Reset();ResidentAssets.Reset();Super::Deinitialize();}
TStatId UQingfuGameplaySubsystem::GetStatId() const{RETURN_QUICK_DECLARE_CYCLE_STAT(UQingfuGameplaySubsystem,STATGROUP_Tickables);}
#if !UE_BUILD_SHIPPING
#include "QingfuNativeUXTest.inl"
#endif
void UQingfuGameplaySubsystem::Tick(float Dt){if(State&&GetWorld()->HasBegunPlay()){State->Update(Dt);
#if !UE_BUILD_SHIPPING
QFTestGameplay(this,*State);
#endif
}}
bool UQingfuGameplaySubsystem::IsMenuOpen() const{return State&&State->Panel!=EPanel::None;}
bool UQingfuGameplaySubsystem::IsSeated() const{return State&&State->bSeated;}
ACharacter* UQingfuGameplaySubsystem::GetCompanionActor() const{return State?State->Ni.Get():nullptr;}
void UQingfuGameplaySubsystem::OpenCampusMap(){if(State&&State->bData)State->Show(EPanel::Map);}
void UQingfuGameplaySubsystem::OpenJournal(){if(State&&State->bData)State->Show(EPanel::Journal);}
void UQingfuGameplaySubsystem::ClosePanel(){if(State)State->Close();}
void UQingfuGameplaySubsystem::Choose(int32 I){if(State&&State->Panel!=EPanel::None&&State->Choices.IsValidIndex(I)){const FString Cmd=State->Choices[I].Code;State->Execute(Cmd);}}
void UQingfuGameplaySubsystem::OnExternalTeleport(){if(State&&State->bData){if(State->bSeated)State->Stand();State->Home();State->Close();State->bHavePrevious=false;}}
void UQingfuGameplaySubsystem::Interact()
{
 if(!State||!State->bData||!State->Player.IsValid()||IsMenuOpen())return;
 auto& S=*State;if(S.bSeated){S.Stand();S.Announce(TEXT("已起身。"));return;}
 bool N=S.NearNi(),W=S.Near(S.WFeet(),290)&&Foot(S.Player.Get()).Z<40;const FVector P=Foot(S.Player.Get());
 if(W&&(!N||FVector::Dist2D(P,S.WFeet())<FVector::Dist2D(P,S.NFeet()))){S.bWangReturning=S.bMetWang;S.bMetWang=true;S.Speak(EPanel::Wang,TEXT("wang"));return;}
 if(N){S.bNiReturning=S.bMetNi;S.bMetNi=true;S.Speak(EPanel::Ni,TEXT("hello"));return;}
 int32 I=S.NearSeat();if(I!=INDEX_NONE)S.Seat(I);
}
FString UQingfuGameplaySubsystem::DescribeState() const
{
 if(!State)return TEXT("inactive");auto& S=*State;
 return FString::Printf(TEXT("loaded=%d level=%s seats=%d marks=%d stops=%d panel=%d choices=%d buddy=%d stamps=%d seated=%d ni=%d wang=%d goal=%s pos=%s niFeet=%s"),S.bData,*Level(GetWorld()),S.Seats.Num(),S.Places.Num(),S.Stops.Num(),int(S.Panel),S.Choices.Num(),int(S.Buddy),S.Stamps.Num(),S.bSeated,S.Ni.IsValid(),S.Wang.IsValid(),*S.Goal,*Foot(S.Player.Get()).ToString(),*S.NFeet().ToString());
}
#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorldAndArgs QFGameplayCommand(TEXT("qf.campus"),TEXT("status | e | map | journal | choose <1-based> | go <1-based landmark> | close"),FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A,UWorld* W){
 auto* S=W?W->GetSubsystem<UQingfuGameplaySubsystem>():nullptr;if(!S){UE_LOG(LogQingfuGameplay,Display,TEXT("inactive in this world"));return;}
 const FString Cmd=A.Num()?A[0].ToLower():TEXT("status");if(Cmd==TEXT("e"))S->Interact();else if(Cmd==TEXT("map"))S->OpenCampusMap();else if(Cmd==TEXT("journal"))S->OpenJournal();else if(Cmd==TEXT("close"))S->ClosePanel();else if(Cmd==TEXT("choose")&&A.Num()>1)S->Choose(FCString::Atoi(*A[1])-1);else if(Cmd==TEXT("go")&&A.Num()>1&&S->State&&S->State->bData)S->State->Teleport(FCString::Atoi(*A[1])-1);
 UE_LOG(LogQingfuGameplay,Display,TEXT("%s"),*S->DescribeState());
}));
#endif

#include "QingfuBenchmark.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "UnrealClient.h"
#include "RHI.h"
#include "RHIStats.h"
#include "RenderTimer.h"
#include "HAL/PlatformMemory.h"
#include "DynamicRHI.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/PlatformFileManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/FileManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonWriter.h"
#include "Serialization/JsonSerializer.h"

bool UQingfuBenchmark::ShouldCreateSubsystem(UObject* Outer) const {
 return Super::ShouldCreateSubsystem(Outer) && (FParse::Param(FCommandLine::Get(),TEXT("QingfuBench")) || FParse::Param(FCommandLine::Get(),TEXT("QFMaterialPhoto")));
}
void UQingfuBenchmark::Tick(float DeltaTime) {
 Super::Tick(DeltaTime); if(bClosed) return;
 UWorld* W=GetWorld(); auto* PC=W?W->GetFirstPlayerController():nullptr;
 ACharacter* P=PC?Cast<ACharacter>(PC->GetPawn()):nullptr;
 if(!P) return;
 const double Now=FPlatformTime::Seconds();
 if(FParse::Param(FCommandLine::Get(),TEXT("QFMaterialPhoto"))){
  struct FQFShot {FString Name;FVector Eye;FVector Aim;float FOV;};
  static const FQFShot Standard[]={
   {TEXT("01-bench-bin"),{1190,-4475,135},{1510,-4570,69},53},
   {TEXT("02-bin"),{1245,-4653,115},{1520,-4680,50},40},
   {TEXT("03-lamp"),{-1180,-4320,220},{-860,-4600,240},62},
   {TEXT("04-avenue"),{-420,-6100,185},{-700,-4370,140},62},
   {TEXT("05-facade"),{-9900,-5740,430},{-10400,-4050,580},62},
   {TEXT("06-rubber"),{-11040,-5520,295},{-11910,-5550,165},69},
   {TEXT("07-plaza"),{-530,-5100,220},{350,-5600,120},65},
   {TEXT("08-south"),{-11000,17600,280},{-13400,14600,150},65}};
  // Reuse the authored camera locations to inspect both campuses at the current daylight.
  static TArray<FQFShot> Survey;
  const bool Touring=FParse::Param(FCommandLine::Get(),TEXT("QFSurvey"));
  if(Touring && Survey.IsEmpty()){
   FString Raw;
   TArray<TSharedPtr<FJsonValue>> Items;
   if(FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("CampusData/shots.json")))
      && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw),Items)){
    for(auto& Item:Items){
     auto Obj=Item->AsObject();
     auto Point=[&](const TCHAR* Key){
      const auto& V=Obj->GetArrayField(Key);
      return FVector(V[0]->AsNumber(),V[2]->AsNumber(),V[1]->AsNumber())*100.;
     };
     const float Fov=FMath::RadiansToDegrees(2.f*FMath::Atan(16.f/9.f*FMath::Tan(FMath::DegreesToRadians(float(Obj->GetNumberField(TEXT("fov")))*.5f))));
     Survey.Add(FQFShot{FString::Printf(TEXT("Survey-%02d"),Survey.Num()+1),Point(TEXT("start")),Point(TEXT("target")),Fov});
    }
   }
  }
  const TArrayView<const FQFShot> H=Touring?TArrayView<const FQFShot>(Survey):TArrayView<const FQFShot>(Standard);
  static double begin=-1, switched=-1, quitAt=-1;static int index=-1;static TWeakObjectPtr<ACameraActor> eye;
  double now=FPlatformTime::Seconds();if(begin<0){begin=now;return;}if(now-begin<7)return;
  if(quitAt>=0){if(now>=quitAt){PC->ConsoleCommand(TEXT("quit"));bClosed=true;}return;}
  if(switched<0){++index;if(index>=H.Num()){quitAt=now+.45;return;}
   const auto& h=H[index];if(!eye.IsValid())eye=W->SpawnActor<ACameraActor>(); if(!eye.IsValid())return;eye->SetActorLocationAndRotation(h.Eye,(h.Aim-h.Eye).Rotation());eye->GetCameraComponent()->SetFieldOfView(h.FOV);PC->SetViewTarget(eye.Get());switched=now;return;}
  if(now-switched<(Touring?1.8:3.4))return;FString label;FParse::Value(FCommandLine::Get(),TEXT("QFPhotoSet="),label);if(label!=TEXT("Before")&&label!=TEXT("After")&&label!=TEXT("Proof"))label=TEXT("Proof");
  const FString dir=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("QFMaterialPhoto"),label);IFileManager::Get().MakeDirectory(*dir,true);FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(dir/(FString(H[index].Name)+TEXT(".png"))),false,false);
  UE_LOG(LogTemp,Display,TEXT("QF_MATERIAL_PHOTO %s %s"),*label,*H[index].Name);switched=-1;if(index+1>=H.Num())quitAt=now+.45; return;
 }
 FString Route; FParse::Value(FCommandLine::Get(),TEXT("QingfuRoute="),Route);
 const bool South=Route==TEXT("SouthTrack"),Court=Route==TEXT("NorthCourt"),Tunnel=Route==TEXT("WestPassage"),West=Route==TEXT("WestBuildings");
 if(First==0.) { First=Prev=Now;
  if(South||Court||Tunnel||West){FVector Spawn=South?FVector(-12600,18000,103):(Court?FVector(-16100,-5200,258):(Tunnel?FVector(-6162,0,-282):FVector(-20500,9600,248)));
   const bool OK=P->TeleportTo(Spawn,P->GetActorRotation(),false,false);
   UE_LOG(LogTemp,Display,TEXT("QF_ROUTE_START %s teleport %s at %s"),*Route,OK?TEXT("OK"):TEXT("FAILED"),*P->GetActorLocation().ToString());
  }PC->SetControlRotation(FRotator(-8,-90,0));return; }
 const double T=Now-First, Ms=(Now-Prev)*1000.; Prev=Now;
 const FString Dir=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("QingfuQA"),(South||Court||Tunnel||West)?Route:TEXT(""));
 auto Shot=[&](const TCHAR* N){IFileManager::Get().MakeDirectory(*Dir,true); FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::Combine(Dir,N)),false,false); };
 if(T<12.) return;
 if(Shots==0){ Start=P->GetActorLocation(); Shot(TEXT("01-spawn.png")); ++Shots; }
 if(T>=15. && T<32.) { Samples.Add(Ms);
  if(GGameThreadTime) GameMs.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));
  if(GRenderThreadTime) RenderMs.Add(FPlatformTime::ToMilliseconds(GRenderThreadTime));
  if(GNumDrawCallsRHI[0]>0) Draws.Add(GNumDrawCallsRHI[0]);
  if(Samples.Num()%60==1) ResidentMiB.Add(FPlatformMemory::GetStats().UsedPhysical/1048576.);
  const uint32 G=RHIGetGPUFrameCycles(0); if(G>0) GpuSamples.Add(FPlatformTime::ToMilliseconds(G)); }
 if(T>=16. && T<21.) P->AddMovementInput(FVector(0,-1,0),.68f,true);
 if(T>=21. && !bWalkMeasured){AfterWalk=P->GetActorLocation(); bWalkMeasured=true;}
 if(T>=21. && T<24.) P->AddMovementInput(FVector(1,0,0),.76f,true);
 if(T>=24. && !bJump){BeforeJump=P->GetActorLocation();P->Jump();bJump=true;}
 if(bJump && T<26.) Peak=FMath::Max(Peak,P->GetActorLocation().Z);
 if(T>=24.35 && !bReleased){P->StopJumping();bReleased=true;}
 if(T>=26. && T<30.) {PC->SetControlRotation(FRotator(-8,-90+18.*(T-26.),0));P->AddMovementInput(FVector(0,-1,0),.82f,true);}
 if(T>=33. && Shots==1){Shot(TEXT("02-route.png"));++Shots;}
 if(T<37. || Samples.IsEmpty()) return;
 bClosed=true; double Sum=0.; for(double M:Samples) Sum+=M;
 Samples.Sort(); const int32 N=Samples.Num();
 auto J=MakeShared<FJsonObject>(); J->SetStringField(TEXT("map"),W->GetMapName()); J->SetStringField(TEXT("gpu"),GRHIAdapterName);
 J->SetStringField(TEXT("pawn"),P->GetClass()->GetPathName()); J->SetStringField(TEXT("route"),Route.IsEmpty()?TEXT("NorthPlaza"):Route); J->SetStringField(TEXT("start_location_cm"),Start.ToString());
 J->SetNumberField(TEXT("viewport_width"),W->GetGameViewport()&&W->GetGameViewport()->Viewport?W->GetGameViewport()->Viewport->GetSizeXY().X:0);
 J->SetNumberField(TEXT("viewport_height"),W->GetGameViewport()&&W->GetGameViewport()->Viewport?W->GetGameViewport()->Viewport->GetSizeXY().Y:0);
 J->SetNumberField(TEXT("samples"),N); J->SetNumberField(TEXT("sample_seconds"),Sum/1000.); J->SetNumberField(TEXT("average_fps"),1000.*N/Sum);
 J->SetNumberField(TEXT("median_frame_ms"),Samples[N/2]);J->SetNumberField(TEXT("p95_frame_ms"),Samples[FMath::Clamp(int32(.95*N),0,N-1)]);J->SetNumberField(TEXT("p99_frame_ms"),Samples[FMath::Clamp(int32(.99*N),0,N-1)]);
 if(!GpuSamples.IsEmpty()){GpuSamples.Sort();const int32 Gn=GpuSamples.Num();J->SetNumberField(TEXT("gpu_samples"),Gn);J->SetNumberField(TEXT("median_gpu_ms"),GpuSamples[Gn/2]);J->SetNumberField(TEXT("p95_gpu_ms"),GpuSamples[FMath::Clamp(int32(.95*Gn),0,Gn-1)]);} if(auto* Sk=P->GetMesh()->GetSkeletalMeshAsset()){J->SetStringField(TEXT("visible_skeletal_mesh"),Sk->GetPathName());J->SetNumberField(TEXT("skeleton_bones"),P->GetMesh()->GetNumBones());} J->SetNumberField(TEXT("walking_horizontal_cm"),FVector::Dist2D(AfterWalk,Start));J->SetNumberField(TEXT("jump_rise_cm"),Peak-BeforeJump.Z);
 J->SetBoolField(TEXT("ended_on_walkable_ground"),P->GetCharacterMovement()->IsMovingOnGround());J->SetStringField(TEXT("end_location_cm"),P->GetActorLocation().ToString());
 auto RecordMedian=[&](const TCHAR* Label,TArray<double>& Data){
  if(!Data.IsEmpty()){Data.Sort(); J->SetNumberField(Label,Data[Data.Num()/2]);}
 };
 RecordMedian(TEXT("median_game_thread_ms"),GameMs);
 RecordMedian(TEXT("median_render_thread_ms"),RenderMs);
 RecordMedian(TEXT("median_rhi_draws"),Draws);
 if(!ResidentMiB.IsEmpty()){
  J->SetNumberField(TEXT("rss_start_mib"),ResidentMiB[0]);
  J->SetNumberField(TEXT("rss_end_mib"),ResidentMiB.Last());
 }
 int32 Slow=0;
 for(double Msamp:Samples) if(Msamp>1000./60.) ++Slow;
 J->SetNumberField(TEXT("frames_over_16_67_ms"),Slow);
 TArray<TSharedPtr<FJsonValue>> Values;for(double Msamp:Samples)Values.Add(MakeShared<FJsonValueNumber>(Msamp));J->SetArrayField(TEXT("sorted_frame_time_ms"),Values);
 FString Json;auto Writer=TJsonWriterFactory<>::Create(&Json); FJsonSerializer::Serialize(J,Writer);
 FFileHelper::SaveStringToFile(Json,*FPaths::Combine(Dir,TEXT("native-route.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
 UE_LOG(LogTemp,Display,TEXT("QINGFU_NATIVE_QA: %d frames; %.2f FPS; saved %s"),N,1000.*N/Sum,*Dir);
 PC->ConsoleCommand(TEXT("quit"));
}

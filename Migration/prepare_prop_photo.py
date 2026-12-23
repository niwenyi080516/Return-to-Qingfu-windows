from pathlib import Path
p=Path(__file__).resolve().parents[1];f=p/'Source/ReturnToQingfuUE/QingfuBenchmark.cpp';s=f.read_text(encoding='utf8')
if 'QFMaterialPhoto' not in s:
 s=s.replace('#include "QingfuBenchmark.h"','#include "QingfuBenchmark.h"\n#include "Camera/CameraActor.h"\n#include "Camera/CameraComponent.h"')
 line=next(l for l in s.splitlines() if 'return Super::ShouldCreateSubsystem' in l or ('return ' in l and 'QingfuBench' in l))
 s=s.replace(line,line.replace('FParse::Param(FCommandLine::Get(),TEXT("QingfuBench"))','(FParse::Param(FCommandLine::Get(),TEXT("QingfuBench")) || FParse::Param(FCommandLine::Get(),TEXT("QFMaterialPhoto")))'))
 a='FString Route;';assert a in s
 s=s.replace(a,'''if(FParse::Param(FCommandLine::Get(),TEXT("QFMaterialPhoto"))){
  struct FQFShot {const TCHAR* Name;FVector Eye;FVector Aim;float FOV;};
  static const FQFShot H[]={
   {TEXT("01-bench-bin"),{1190,-4475,135},{1510,-4570,69},53},
   {TEXT("02-bin"),{1245,-4653,115},{1520,-4680,50},40},
   {TEXT("03-lamp"),{-1180,-4320,220},{-860,-4600,240},62},
   {TEXT("04-avenue"),{-420,-6100,185},{-700,-4370,140},62},
   {TEXT("05-facade"),{-9900,-5740,430},{-10400,-4050,580},62},
   {TEXT("06-rubber"),{-11040,-5520,295},{-11910,-5550,165},69},
   {TEXT("07-plaza"),{-530,-5100,220},{350,-5600,120},65},
   {TEXT("08-south"),{-11000,17600,280},{-13400,14600,150},65}};
  static double begin=-1, switched=-1;static int index=-1;static TWeakObjectPtr<ACameraActor> eye;
  double now=FPlatformTime::Seconds();if(begin<0){begin=now;return;}if(now-begin<7)return;
  if(switched<0){++index;if(index>=UE_ARRAY_COUNT(H)){PC->ConsoleCommand(TEXT("quit"));bClosed=true;return;}
   const auto& h=H[index];if(!eye.IsValid())eye=W->SpawnActor<ACameraActor>(); if(!eye.IsValid())return;eye->SetActorLocationAndRotation(h.Eye,(h.Aim-h.Eye).Rotation());eye->GetCameraComponent()->SetFieldOfView(h.FOV);PC->SetViewTarget(eye.Get());switched=now;return;}
  if(now-switched<3.4)return;FString label;FParse::Value(FCommandLine::Get(),TEXT("QFPhotoSet="),label);if(label!=TEXT("Before")&&label!=TEXT("After")&&label!=TEXT("Proof"))label=TEXT("Proof");
  const FString dir=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("QFMaterialPhoto"),label);IFileManager::Get().MakeDirectory(*dir,true);FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(dir/(FString(H[index].Name)+TEXT(".png"))),false,false);
  UE_LOG(LogTemp,Display,TEXT("QF_MATERIAL_PHOTO %s %s"),*label,H[index].Name);switched=-1; return;
 }
 FString Route;''',1)
 assert 'QFMaterialPhoto' in s and '#include "Camera/CameraActor.h"' in s
 f.write_text(s,encoding='utf8')
print('developer-only fixed photo views registered, ordinary user play untouched')

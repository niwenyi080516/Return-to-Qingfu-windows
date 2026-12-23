// Opt-in, development-only test of real gameplay UI/actions and the game's own master-output mixer.
// Never grabs the desktop, sound from another app, or a microphone; ordinary play does not enter this path.
#include "AudioMixerBlueprintLibrary.h"
#include "Containers/Ticker.h"
#include "HAL/FileManager.h"
static void QFTestGameplay(UQingfuGameplaySubsystem* O,FQingfuGameplayState& S) {
 if(!FParse::Param(FCommandLine::Get(),TEXT("QFCampusUXTest"))||!S.PC.IsValid()||!S.Player.IsValid())return;
 static TWeakObjectPtr<UWorld> PreviousWorld;static double Begin=0,Next=0;static int32 Step=0,Failed=0;static TSharedPtr<FJsonObject> Out;static FVector FollowStart;
 UWorld* W=O->GetWorld();auto* P=S.Player.Get();const FString Dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("QingfuInteractionQA"));double Now=FPlatformTime::Seconds();
 if(PreviousWorld.Get()!=W){PreviousWorld=W;Begin=Now;Step=0;Next=3;Failed=0;Out=MakeShared<FJsonObject>();IFileManager::Get().MakeDirectory(*Dir,true);}
 const double T=Now-Begin;
 if(T<Next){if(Step==7)P->AddMovementInput(FVector(0,-1,0),.9,true);return;}
 const auto Check=[&](const FString& Id,bool OK){Out->SetBoolField(Id,OK);if(!OK)Failed++;UE_LOG(LogQingfuGameplay,Display,TEXT("QF_UX %s %s %s"),*Id,OK?TEXT("PASS"):TEXT("FAIL"),*O->DescribeState());};
 auto Shot=[&](const TCHAR* Name){FScreenshotRequest::RequestScreenshot(Dir/Name,true,false);};
 auto Choice=[&](const TCHAR* Code){int I=S.Choices.IndexOfByPredicate([&](const QFGameplay::FChoice& C){return C.Code==Code;});if(I!=INDEX_NONE){O->Choose(I);return true;}return false;};
 auto Approach=[&](FVector F,float Radius){const float H=P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(); for(FVector D:{FVector(1,0,0),FVector(0,1,0),FVector(-1,0,0),FVector(0,-1,0)}){if(P->TeleportTo(F+Radius*D+FVector(0,0,H+8),(-D).Rotation(),false,false)){S.bHavePrevious=false;S.PC->SetControlRotation(FRotator(-12,(-D).Rotation().Yaw,0));return true;}}return false;};
 Next=T+1.0;
 switch(Step++){
 case 0: {Check(TEXT("038_landmarks_169_seats_5_stops"),S.bData&&S.Seats.Num()==169&&S.Places.Num()==38&&S.Stops.Num()==5);Check(TEXT("optional_companion_starts_idle"),S.Buddy==QFGameplay::EBuddy::Idle);auto valid=[&](ACharacter* C){return C&&C->GetMesh()->GetSkeletalMeshAsset()&&C->GetMesh()->GetSkeletalMeshAsset()->GetPathName().Contains(TEXT("/Characters/R2/"))&&C->GetMesh()->GetNumBones()==38;};Check(TEXT("three_real_R2_38_bone_characters"),valid(P)&&valid(S.Ni.Get())&&valid(S.Wang.Get()));UAudioMixerBlueprintLibrary::StartRecordingOutput(W,30.f);O->OpenCampusMap();Check(TEXT("map_opens_with_choices"),S.Panel==QFGameplay::EPanel::Map&&S.Choices.Num()>=38);break;}
 case 1: Shot(TEXT("01-campus-map.png"));break;
 case 2: O->ClosePanel();O->OpenJournal();Check(TEXT("journal_open"),S.Panel==QFGameplay::EPanel::Journal);Shot(TEXT("02-journal.png"));break;
 case 3: O->ClosePanel();Check(TEXT("input_restored_after_menu"),!S.PC->IsMoveInputIgnored());Check(TEXT("reachable_Ni"),Approach(S.NFeet(),155));Next=T+1.8;break;
 case 4: O->Interact();Check(TEXT("E_near_Ni_opens_dialogue"),S.Panel==QFGameplay::EPanel::Ni);Shot(TEXT("03-ni-dialogue.png"));break;
 case 5: O->ClosePanel();O->OpenJournal();Check(TEXT("invite_via_journal"),Choice(TEXT("invite"))&&S.Buddy==QFGameplay::EBuddy::Follow);if(S.Ni.IsValid())FollowStart=S.Ni->GetActorLocation();break;
 case 6: Next=T+3.6;break;
 case 7: {const float D=S.Ni.IsValid()?FVector::Dist2D(S.Ni->GetActorLocation(),FollowStart):0;Out->SetNumberField(TEXT("companion_moved_cm"),D);Check(TEXT("companion_follows_in_actual_world"),D>40);O->OpenJournal();Check(TEXT("wait_via_journal"),Choice(TEXT("wait"))&&S.Buddy==QFGameplay::EBuddy::Wait);break;}
 case 8: O->OpenJournal();Check(TEXT("end_together_via_journal"),Choice(TEXT("end"))&&S.Buddy==QFGameplay::EBuddy::Idle);O->ClosePanel();Check(TEXT("reachable_Wang"),Approach(S.WFeet(),150));Next=T+1.8;break;
 case 9: O->Interact();Check(TEXT("E_near_Wang_opens_dialogue"),S.Panel==QFGameplay::EPanel::Wang&&S.Choices.Num()>0);Shot(TEXT("04-wang.png"));break;
 case 10:{O->ClosePanel();bool Ok=false;for(const auto& A:S.Seats){if(Approach(A.Feet,120)){Ok=true;break;}}Check(TEXT("reachable_seat"),Ok);Next=T+2.;break;}
 case 11: O->Interact();Check(TEXT("sit_via_interact"),O->IsSeated());Shot(TEXT("05-seat.png"));break;
 case 12: {if(O->IsSeated())O->Interact();Check(TEXT("stand_restores_locomotion"),!O->IsSeated()&&P->GetCharacterMovement()->MovementMode!=MOVE_None);O->OpenCampusMap();O->Choose(0);Check(TEXT("map_travel_closes_menu"),!O->IsMenuOpen());UAudioMixerBlueprintLibrary::StopRecordingOutputToAnyPath(W,EAudioRecordingExportType::WavFile,TEXT("native-game-master"),Dir);Next=T+3.;break;}
 case 13: {
   if(auto* CV=IConsoleManager::Get().FindConsoleVariable(TEXT("r.EyeAdaptation.CachedLightingPreExposure"))){Out->SetNumberField(TEXT("lighting_cache_ev"),CV->GetFloat());Check(TEXT("daylight_cache_range_covers_EV13_9"),FMath::IsNearlyEqual(CV->GetFloat(),8.f));}
   S.Show(QFGameplay::EPanel::Pause);Check(TEXT("pause_freezes_world"),UGameplayStatics::IsGamePaused(W)&&S.Panel==QFGameplay::EPanel::Pause);Shot(TEXT("06-pause.png"));
   // Core ticker still ticks when the world is paused; drive the published menu choices, not internal pause flags.
   TWeakObjectPtr<UQingfuGameplaySubsystem> Q=O;
   FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Q,Dir](float){if(auto* Sub=Q.Get()){auto& St=*Sub->State;Sub->Choose(1);
     const bool Confirmed=St.Panel==QFGameplay::EPanel::ConfirmQuit&&UGameplayStatics::IsGamePaused(St.W());Out->SetBoolField(TEXT("exit_requires_confirmation"),Confirmed);if(!Confirmed)Failed++;
     FScreenshotRequest::RequestScreenshot(Dir/TEXT("07-quit-confirm.png"),true,false);
     FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Q](float){if(auto* Sub2=Q.Get()){Sub2->Choose(0);auto& St2=*Sub2->State;
       bool Ok=St2.Panel==QFGameplay::EPanel::Pause;Sub2->Choose(0);Ok=Ok&&St2.Panel==QFGameplay::EPanel::None&&!UGameplayStatics::IsGamePaused(St2.W());Out->SetBoolField(TEXT("cancel_quit_and_resume"),Ok);if(!Ok)Failed++;
      }return false;}),1.f);
    }return false;}),1.f);Next=T+3.3;break;}
 case 14:{S.Show(QFGameplay::EPanel::Pause);O->Choose(1);const bool FinalConfirm=S.Panel==QFGameplay::EPanel::ConfirmQuit&&UGameplayStatics::IsGamePaused(W);if(!FinalConfirm)Failed++;Out->SetBoolField(TEXT("actual_menu_confirm_selected"),FinalConfirm);Out->SetNumberField(TEXT("failures"),Failed);Out->SetStringField(TEXT("map"),W->GetMapName());Out->SetStringField(TEXT("final_state"),O->DescribeState());FString Json;auto Writer=TJsonWriterFactory<>::Create(&Json);FJsonSerializer::Serialize(Out.ToSharedRef(),Writer);FFileHelper::SaveStringToFile(Json,*(Dir/TEXT("real-gameplay.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);if(FinalConfirm){UE_LOG(LogQingfuGameplay,Display,TEXT("QF_FINAL_UI_QUIT selecting confirm option through the actual game menu"));O->Choose(1);}else{S.PC->ConsoleCommand(TEXT("quit"));}break;}
 default:break;
 }
}

from pathlib import Path
p=Path(__file__).resolve().parents[1];f=p/'Source/ReturnToQingfuUE/QingfuNativeUXTest.inl';s=f.read_text(encoding='utf8').replace('#include "AudioMixerBlueprintLibrary.h"','#include "AudioMixerBlueprintLibrary.h"\n#include "Containers/Ticker.h"')
a='case 13:{Out->SetNumberField(TEXT("failures"),Failed);'
assert s.count(a)==1
s=s.replace(a,'''case 13: {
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
 case 14:{Out->SetNumberField(TEXT("failures"),Failed);''')
f.write_text(s,encoding='utf8');(p/'Migration/QingfuNativeUXTest.inl').write_text(s,encoding='utf8')

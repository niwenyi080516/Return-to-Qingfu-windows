from pathlib import Path
p=Path(__file__).resolve().parents[1];f=p/'Source/ReturnToQingfuUE/QingfuGameplaySubsystem.cpp';s=f.read_text(encoding='utf8')
def one(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
one('#include "Kismet/GameplayStatics.h"','#include "Kismet/GameplayStatics.h"\n#include "Kismet/KismetSystemLibrary.h"')
one('enum class EPanel : uint8 { None,Map,Journal,Ni,Wang,Pair };','enum class EPanel : uint8 { None,Map,Journal,Ni,Wang,Pair,Pause,ConfirmQuit };')
one('bool bPilot=false,bData=false','bool bOwnPause=false,bPilot=false,bData=false')
one('Panel=P;SyncAudio();','Panel=P;if((P==EPanel::Pause||P==EPanel::ConfirmQuit)&&!UGameplayStatics::IsGamePaused(W()))bOwnPause=PC->SetPause(true);SyncAudio();')
one('if(Panel==EPanel::Pair)ClearView();Panel=EPanel::None;', 'if(bOwnPause&&PC.IsValid()){PC->SetPause(false);bOwnPause=false;}if(Panel==EPanel::Pair)ClearView();Panel=EPanel::None;')
one('if(Cmd==TEXT("close")){Close();return;}','if(Cmd==TEXT("close")){Close();return;}\n if(Cmd==TEXT("pause")){Show(EPanel::Pause);return;} if(Cmd==TEXT("quitConfirm")){Show(EPanel::ConfirmQuit);return;} if(Cmd==TEXT("quitDesktop")&&Panel==EPanel::ConfirmQuit){Close();UKismetSystemLibrary::QuitGame(W(),PC.Get(),EQuitPreference::Quit,false);return;}')
one('Choices.Reset();Text.Reset();Title.Reset();','Choices.Reset();Text.Reset();Title.Reset();\n if(Panel==EPanel::Pause){Title=TEXT("游戏已暂停");Text=TEXT("重返庆附 · 按 Esc 或选择继续返回校园。");Add(TEXT("继续游戏"),TEXT("close"));Add(TEXT("退出游戏"),TEXT("quitConfirm"));return;}\n if(Panel==EPanel::ConfirmQuit){Title=TEXT("退出到桌面？");Text=TEXT("已记录的手帐印章会保留。");Add(TEXT("取消，返回暂停菜单"),TEXT("pause"));Add(TEXT("确定退出到桌面"),TEXT("quitDesktop"));return;}')
one('if(K==EKeys::Escape||K==EKeys::Gamepad_FaceButton_Right){S->ClosePanel();return true;}','if(K==EKeys::Escape||K==EKeys::Gamepad_FaceButton_Right){if(S->State->Panel==EPanel::ConfirmQuit)S->State->Show(EPanel::Pause);else S->ClosePanel();return true;}if((S->State->Panel==EPanel::Pause||S->State->Panel==EPanel::ConfirmQuit)&&(K==EKeys::M||K==EKeys::J))return true;')
one('if(C->WasInputKeyJustPressed(EKeys::E)||','if(C->WasInputKeyJustPressed(EKeys::Escape)||C->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right)){Show(EPanel::Pause);return;}\n if(C->WasInputKeyJustPressed(EKeys::E)||')
one('else S->OpenJournal();}return FReply::Handled();});','else if(Kind==2) S->OpenJournal();else if(S->State)S->State->Show(EPanel::Pause);}return FReply::Handled();});')
one('Button(TEXT("J 手帐"),2)]]]];','Button(TEXT("J 手帐"),2)]+SHorizontalBox::Slot().AutoWidth().Padding(4,0)[Button(TEXT("Esc 暂停"),3)]]]];')
f.write_text(s,encoding='utf8')
f=p/'Config/DefaultEngine.ini';t=f.read_text(encoding='utf-8-sig'); 
if 'r.EyeAdaptation.CachedLightingPreExposure=' not in t:
 if '[SystemSettings]' in t:t=t.replace('[SystemSettings]','[SystemSettings]\nr.EyeAdaptation.CachedLightingPreExposure=8.0')
 else:t+='\n[SystemSettings]\n; Physically lit daytime campus reaches EV 13.9: shift Lumen/sky radiance cache range to -4..16 EV.\nr.EyeAdaptation.CachedLightingPreExposure=8.0\n'
 f.write_text(t,encoding='utf8')

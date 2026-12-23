# -*- coding: utf-8 -*-
from pathlib import Path
import numpy as np
from PIL import Image
M=Path(__file__).resolve().parent;P=M.parent;mod=P/'Source/ReturnToQingfuUE'
def replace(file,a,b):
 s=file.read_text(encoding='utf-8-sig')
 if b in s:return
 assert a in s,(file,a);file.write_text(s.replace(a,b),encoding='utf8')
# Periodic yarn jacquard: shallow opposing over/under; preserve cloth albedo and insignia.
n=256;yy,xx=np.mgrid[:n,:n];x=xx/n*8;y=yy/n*8
wx=(1+np.cos(2*np.pi*x))/2;wy=(1+np.cos(2*np.pi*y))/2;over=.5+.5*np.cos(np.pi*x)*np.cos(np.pi*y)
height=.60*(wx*over+wy*(1-over))+.24*(wx+wy)
dx=(np.roll(height,-1,1)-np.roll(height,1,1))*1.12;dy=(np.roll(height,-1,0)-np.roll(height,1,0))*1.12
vec=np.stack([-dx,dy,np.ones_like(dx)],2);vec/=np.linalg.norm(vec,axis=2)[:,:,None]
Image.fromarray(np.round((vec*.5+.5)*255).astype('uint8')).save(M/'QF_Uniform_Weave_DX.png')
# Existing head/pigment, skeletal model, names and animation are not modified.
header=r'''#pragma once
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "Engine/World.h"
inline void QFApplyUniformFinish(USkeletalMeshComponent* Mesh, const TCHAR* CharacterKey)
{
 if(!Mesh || !Mesh->GetWorld() || !Mesh->GetWorld()->GetMapName().Contains(TEXT("CampusDesktop_Blender_PhysicalFinish"))) return;
 const FString Old=FString::Printf(TEXT("M_QF_%s_Uniform"),CharacterKey);
 const FString N=FString::Printf(TEXT("M_QF_Weave_%s"),CharacterKey);
 for(int32 Slot=0;Slot<Mesh->GetNumMaterials();++Slot){
  auto* Existing=Mesh->GetMaterial(Slot);if(!Existing || Existing->GetName()!=Old)continue;
  const FString Path=FString::Printf(TEXT("/Game/Qingfu/PhysicalFinishV2/Characters/%s.%s"),*N,*N);
  if(auto* Finish=LoadObject<UMaterialInterface>(nullptr,*Path)){
   Mesh->SetMaterial(Slot,Finish);UE_LOG(LogTemp,Display,TEXT("QF_PHYSICAL_UNIFORM %s slot=%d original=%s finish=%s"),CharacterKey,Slot,*Old,*N);
  }
 }
}
'''
(mod/'QingfuPhysicalUniform.h').write_text(header,encoding='utf8')
for f in ['QingfuStudentAnim.cpp','QingfuGameplaySubsystem.cpp']:
 s=mod/f;src=s.read_text(encoding='utf8')
 if '#include "QingfuPhysicalUniform.h"' not in src:s.write_text('#include "QingfuPhysicalUniform.h"\n'+src,encoding='utf8')
replace(mod/'QingfuStudentAnim.cpp','Mesh->SetSkeletalMeshAsset(Sk);Mesh->SetRelativeLocationAndRotation','Mesh->SetSkeletalMeshAsset(Sk);QFApplyUniformFinish(Mesh,TEXT("Player"));Mesh->SetRelativeLocationAndRotation')
replace(mod/'QingfuGameplaySubsystem.cpp','A->GetMesh()->SetSkeletalMesh(Mesh);A->GetMesh()->SetRelativeLocation','A->GetMesh()->SetSkeletalMesh(Mesh);QFApplyUniformFinish(A->GetMesh(),Key);A->GetMesh()->SetRelativeLocation')
replace(P/'Config/DefaultGame.ini','+DirectoriesToAlwaysCook=(Path="/Game/Qingfu/Characters")','+DirectoriesToAlwaysCook=(Path="/Game/Qingfu/Characters")\n+DirectoriesToAlwaysCook=(Path="/Game/Qingfu/PhysicalFinishV2/Characters")')
replace(M/'run_material_photo.py',"map='/Game/Qingfu/Maps/CampusDesktop_Blender_Final'","map='/Game/Qingfu/Maps/CampusDesktop_Blender_Final' if label=='Before' else '/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish'")
replace(M/'run_packaged_qa.py',"('Campus-FirstPlayable-Windows','Campus-Blender-Windows')","('Campus-FirstPlayable-Windows','Campus-Blender-Windows','Campus-Physical-Finish-Windows')")
replace(M/'assemble_final_proof.py',"'Campus-Blender-Windows-SurfaceFinal' if '--final' in sys.argv else","'Campus-Physical-Finish-Windows' if '--physical' in sys.argv else 'Campus-Blender-Windows-SurfaceFinal' if '--final' in sys.argv else")
replace(M/'run_native_ux_qa.py',"b=p/'Builds'/'Campus-Blender-Windows'/'Windows'","archive='Campus-Physical-Finish-Windows' if '--physical' in sys.argv else 'Campus-Blender-Windows';b=p/'Builds'/archive/'Windows'")
replace(M/'run_native_ux_qa.py',"proof=m/'Proof'/'Campus-Blender-Windows'/","proof=m/'Proof'/archive/")
print('Cloth authored, character-only binding prepared and QA adapted.')

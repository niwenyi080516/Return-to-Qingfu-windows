#include "QingfuGreenSubsystem.h"
#include "QingfuInstances.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "HAL/IConsoleManager.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#endif

namespace QingfuGreen
{
static TAutoConsoleVariable<int32> Detail(TEXT("qf.GreenDetail"), 1,
    TEXT("0 original, 1 close details at high/epic foliage quality, 2 force details."));

struct FPitch
{
    int32 X, Y, Width, Length;
    double Z;
};
// Content/CampusData/layout.json, web v1.22 pitchLevel(). X/Y in metres, Z in cm.
constexpr FPitch Fields[] = {{-155,-92,49,92,154.0}, {-140,150,65,106,2.9}};

static FIntPoint Tile(const FVector& Eye)
{
    return FIntPoint(FMath::RoundToInt(Eye.X*.01), FMath::FloorToInt(Eye.Y*.01));
}

static bool OnGrass(const FPitch& Field, int32 X, int32 Y)
{
    // Fully enclosed platform tiles are skipped. The vertex shader trims
    // intersecting tiles to the actual slab rather than leaving a bare strip.
    if (FMath::Abs(X-Field.X)*2+1 > Field.Width ||
        FMath::Abs((Y-Field.Y)*2+1)+1 > Field.Length) return false;
    return !(FMath::Abs(X+176)<=2.7 && FMath::Abs(Y+.5+92)<=5.1);
}

static const FPitch* FieldNear(const FVector& Eye)
{
    for (const FPitch& Field : Fields)
        if (FMath::Abs(Eye.X*.01-Field.X) < Field.Width*.5+6 &&
            FMath::Abs(Eye.Y*.01-Field.Y) < Field.Length*.5+6 &&
            Eye.Z >= Field.Z-25 && Eye.Z < Field.Z+800) return &Field;
    return nullptr;
}

static void MakePatch(const FPitch& Field, FIntPoint Cell, TArray<FTransform>& Out)
{
    // From one cell centre to the next every added/removed blade is already
    // below the pitch at 4.05 m. The tile's orientation depends on its site.
    Out.Reset(97);
    for (int32 I=-5; I<=5; ++I)
    for (int32 J=-5; J<=5; ++J)
    {
        if (I*I+J*J>30) continue;
        const int32 X=Cell.X+I, Y=Cell.Y+J;
        if (!OnGrass(Field,X,Y)) continue;
        const uint32 Spin=HashCombineFast(GetTypeHash(X),GetTypeHash(Y)) & 3;
        Out.Emplace(FRotator(0,90.*Spin,0),FVector(X*100.,Y*100.+50.,Field.Z));
    }
}

static UInstancedStaticMeshComponent* MakeBatch(AActor* Parent, const FString& Suffix,
                                                int32 Range, const TArray<FTransform>& Sites)
{
    const FString Name=TEXT("GD_")+Suffix;
    const FString Path=FString::Printf(TEXT("/Game/Qingfu/GreenDetail/Import/%s/StaticMeshes/%s.%s"),
                                        *Name,*Name,*Name);
    UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
    if (!Mesh) return nullptr;
    const bool bGrass=Suffix==TEXT("Turf");
    UInstancedStaticMeshComponent* Batch=bGrass ?
        NewObject<UInstancedStaticMeshComponent>(Parent, *Name, RF_Transient) :
        NewObject<UHierarchicalInstancedStaticMeshComponent>(Parent, *Name, RF_Transient);
    Parent->AddInstanceComponent(Batch);
    Batch->SetupAttachment(Parent->GetRootComponent());
    Batch->SetMobility(bGrass ? EComponentMobility::Movable : EComponentMobility::Static);
    Batch->SetStaticMesh(Mesh);
    Batch->SetCanEverAffectNavigation(false);
    Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Batch->SetGenerateOverlapEvents(false);
    Batch->SetCastShadow(!bGrass && Suffix.StartsWith(TEXT("Shrub")));
    Batch->SetAffectDistanceFieldLighting(false);
    Batch->SetAffectDynamicIndirectLighting(false);
    Batch->SetCullDistances(Range*3/4,Range);
    if (Sites.Num()) Batch->AddInstances(Sites,false,false,false);
    Batch->RegisterComponent();
    return Batch;
}
} // namespace QingfuGreen

bool UQingfuGreenSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
    const UWorld* W=Cast<UWorld>(Outer);
    return Super::ShouldCreateSubsystem(Outer) && W && W->IsGameWorld() &&
        W->GetNetMode()!=NM_DedicatedServer &&
        UGameplayStatics::GetCurrentLevelName(W,true).StartsWith(TEXT("CampusDesktop_Blender_PhysicalFinish"));
}

void UQingfuGreenSubsystem::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    FActorSpawnParameters Params;
    Params.ObjectFlags|=RF_Transient;
    Host=World.SpawnActor<AActor>(AActor::StaticClass(),FTransform::Identity,Params);
    if (!Host) return;
    USceneComponent* Root=NewObject<USceneComponent>(Host,TEXT("GreenRoot"));
    Root->SetMobility(EComponentMobility::Static);
    Host->SetRootComponent(Root);
    Root->RegisterComponent();
    Host->SetActorEnableCollision(false);
    Host->SetActorHiddenInGame(true);

    // Read live, visible native placements just once. One HISM for each
    // prototype. Never duplicate the former hidden planting layers.
    TMap<FString,TArray<FTransform>> Groups;
    int32 Count=0;
    for (TActorIterator<AActor> It(&World); It; ++It)
    {
        AActor* Actor=*It;
        if (Actor==Host || Actor->IsHidden()) continue;
        TInlineComponentArray<UStaticMeshComponent*> Comps(Actor);
        for (UStaticMeshComponent* C : Comps)
        {
            if (!C->GetStaticMesh() || !C->IsVisible() || C->bHiddenInGame) continue;
            FString Key=C->GetStaticMesh()->GetName();
            if (!Key.RemoveFromStart(TEXT("QF_"))) continue;
            if (Key.StartsWith(TEXT("Botany_Flower")) && Key.Len()==14) Key=TEXT("Bloom");
            else if (Key!=TEXT("Bole_Bark") && Key!=TEXT("Bole_Washed") &&
                     Key!=TEXT("Shrub_Clipped0") && Key!=TEXT("Shrub_Clipped1") &&
                     Key!=TEXT("Shrub_Loose0") && Key!=TEXT("Shrub_Loose1")) continue;
            TArray<FTransform>& Dest=Groups.FindOrAdd(Key);
            if (auto* ISM=Cast<UInstancedStaticMeshComponent>(C))
            {
                FTransform T;
                for (int32 K=0; K<ISM->GetInstanceCount(); ++K)
                    if (ISM->GetInstanceTransform(K,T,true)) Dest.Add(T);
            }
            else Dest.Add(C->GetComponentTransform());
        }
    }
    for (const auto& Pair : Groups)
    {
        const int32 Range=Pair.Key.StartsWith(TEXT("Bole")) ? 1300 : (Pair.Key==TEXT("Bloom") ? 750 : 950);
        if (QingfuGreen::MakeBatch(Host,Pair.Key,Range,Pair.Value)) Count+=Pair.Value.Num();
    }
    Grass=QingfuGreen::MakeBatch(Host,TEXT("Turf"),500,{});
    UE_LOG(LogTemp,Display,TEXT("QF GreenDetail: %d anchored details, %d families, grass=%d"),Count,Groups.Num(),Grass!=nullptr);
}

void UQingfuGreenSubsystem::Tick(float DeltaSeconds)
{
    if (!IsValid(Host)) return;
    const int32 Mode=QingfuGreen::Detail.GetValueOnGameThread();
    static const auto* Quality=IConsoleManager::Get().FindConsoleVariable(TEXT("sg.FoliageQuality"));
    const bool bShow=Mode>=2 || (Mode==1 && (!Quality || Quality->GetInt()>=2));
    if (bShow!=bEnabled)
    {
        bEnabled=bShow;
        Host->SetActorHiddenInGame(!bShow);
    }
    if (!bEnabled || !IsValid(Grass)) return;
    APlayerCameraManager* Camera=UGameplayStatics::GetPlayerCameraManager(this,0);
    if (!Camera) return;
    const FVector Eye=Camera->GetCameraLocation();
    const auto* Field=QingfuGreen::FieldNear(Eye);
    if (!Field)
    {
        if (bOnField) Grass->ClearInstances();
        bOnField=false;
        return;
    }
    const FIntPoint Cell=QingfuGreen::Tile(Eye);
    if (bOnField && LastTile==Cell) return;
    bOnField=true;
    LastTile=Cell;
    TArray<FTransform> Tiles;
    QingfuGreen::MakePatch(*Field,Cell,Tiles);
    Grass->ClearInstances();
    if (!Tiles.IsEmpty()) Grass->AddInstances(Tiles,false,false,false);
}

TStatId UQingfuGreenSubsystem::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UQingfuGreenSubsystem,STATGROUP_Tickables);
}
void UQingfuGreenSubsystem::Deinitialize()
{
    Grass=nullptr;
    if (IsValid(Host)) Host->Destroy();
    Host=nullptr;
    Super::Deinitialize();
}

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreenPlacementTest,"Qingfu.GreenDetail.BothPitches",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FGreenPlacementTest::RunTest(const FString&)
{
    using namespace QingfuGreen;
    for (const auto& F : Fields)
    {
        int32 Count=0;
        for (int32 X=F.X-45; X<=F.X+45; ++X)
        for (int32 Y=F.Y-65; Y<=F.Y+65; ++Y)
            Count+=OnGrass(F,X,Y)?1:0;
        TestEqual(TEXT("Playable 1m tiles after excluding flag apron"), Count,
            F.Y<0 ? 49*92-5*10 : 65*106);
        TestFalse(TEXT("no track tiles"),OnGrass(F,F.X+F.Width/2+1,F.Y));
        TestTrue(TEXT("last playable row"),OnGrass(F,F.X,F.Y+F.Length/2-1));
        TestFalse(TEXT("no goal apron tiles"),OnGrass(F,F.X,F.Y+F.Length/2));
        if (F.Y<0)
        {
            TestFalse(TEXT("podium interior skipped"),OnGrass(F,-176,-92));
            TestTrue(TEXT("trimmed edge retained"),OnGrass(F,-173,-92));
        }
        TArray<FTransform> Patch;
        MakePatch(F,FIntPoint(F.X,F.Y),Patch);
        TestEqual(TEXT("bounded centre patch"),Patch.Num(),97);
        TestNotNull(TEXT("in field"),FieldNear(FVector(F.X*100.,F.Y*100.,F.Z+170)));
        TestNull(TEXT("above field"),FieldNear(FVector(F.X*100.,F.Y*100.,F.Z+900)));
        TestNull(TEXT("underground"),FieldNear(FVector(F.X*100.,F.Y*100.,F.Z-300)));
        for (const FTransform& T : Patch)
            TestTrue(TEXT("elevation"),FMath::IsNearlyEqual(T.GetLocation().Z,F.Z));
    }
    TArray<FTransform> First,Second;
    MakePatch(Fields[0],FIntPoint(-155,-92),First);
    MakePatch(Fields[0],FIntPoint(-154,-92),Second);
    for (const FTransform& T : First)
    {
        if (FVector::Dist2D(T.GetLocation(),FVector(-15400,-9150,154))<400)
            TestTrue(TEXT("fixed blades on camera movement"),
                Second.ContainsByPredicate([&T](const FTransform& B){return T.Equals(B);}));
    }
    TestNull(TEXT("outside"),FieldNear(FVector::ZeroVector));
    return true;
}
#endif

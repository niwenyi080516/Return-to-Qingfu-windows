using UnrealBuildTool;
public class ReturnToQingfuUE : ModuleRules {
 public ReturnToQingfuUE(ReadOnlyTargetRules Target) : base(Target) { PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs; PublicDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","InputCore","AudioMixer","Json","RHI","RenderCore","Slate","SlateCore"}); }
}

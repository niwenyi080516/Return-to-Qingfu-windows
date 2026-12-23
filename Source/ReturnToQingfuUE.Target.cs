using UnrealBuildTool;
public class ReturnToQingfuUETarget : TargetRules {
 public ReturnToQingfuUETarget(TargetInfo Target) : base(Target) {
  Type=TargetType.Game; DefaultBuildSettings=BuildSettingsVersion.Latest; IncludeOrderVersion=EngineIncludeOrderVersion.Latest; ExtraModuleNames.Add("ReturnToQingfuUE");
 }
}
using UnrealBuildTool;
public class ReturnToQingfuUEEditorTarget : TargetRules {
 public ReturnToQingfuUEEditorTarget(TargetInfo Target) : base(Target) {
  Type=TargetType.Editor; DefaultBuildSettings=BuildSettingsVersion.Latest; IncludeOrderVersion=EngineIncludeOrderVersion.Latest; ExtraModuleNames.Add("ReturnToQingfuUE");
 }
}
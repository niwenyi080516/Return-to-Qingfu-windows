$ErrorActionPreference = "Stop"
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$gameRoot = (Resolve-Path -LiteralPath (Join-Path $project "Builds\Campus-Physical-Finish-Windows\Windows")).Path
$exe = (Resolve-Path -LiteralPath (Join-Path $gameRoot "ReturnToQingfuUE.exe")).Path
if (!(Test-Path -LiteralPath (Join-Path $gameRoot "ReturnToQingfuUE\Content\Paks") -PathType Container)) {throw "Game content not present"}
$ux = (Get-Content -LiteralPath (Join-Path $PSScriptRoot "Proof\Campus-Physical-Finish-Windows\Gameplay-SurfaceFinal\checked-gameplay-audio.json") -Raw -Encoding utf8 | ConvertFrom-Json)
$routes = (Get-Content -LiteralPath (Join-Path $PSScriptRoot "Proof\Campus-Physical-Finish-Windows\verified-routes.json") -Raw -Encoding utf8 | ConvertFrom-Json)
$coverage = (Get-Content -LiteralPath (Join-Path $PSScriptRoot "final_native_source_readback.json") -Raw -Encoding utf8 | ConvertFrom-Json)
if (!$ux.actual_menu_confirm_selected -or $ux.failures -ne 0 -or !$ux.pause_freezes_world -or !$ux.cancel_quit_and_resume -or !$ux.actual_game_master_audio.nonzero -or !$coverage.passed -or $coverage.source_types -ne 2240) {throw "Final gameplay/coverage proof has not passed"}
$sports_surface_visual_gate=Join-Path $PSScriptRoot "Proof\PhysicalFinish\visual-signoff.json"; if(!(Test-Path -LiteralPath $sports_surface_visual_gate)){throw "Sports court material needs visual signoff before delivery"}
$required=@("NorthPlaza","NorthCourt","WestBuildings","SouthTrack","WestPassage")
foreach($n in $required) {$r=$routes.$n; if (!$r -or !$r.valid_route_start -or !$r.ended_on_walkable_ground -or !$r.valid_final_rig -or $r.walking_horizontal_cm -lt 800 -or $r.jump_rise_cm -lt 50 -or $r.viewport_width -ne 1920 -or $r.viewport_height -ne 1080) {throw "Final packaged route not accepted: $n"}}
$ds=[Environment]::GetFolderPath([Environment+SpecialFolder]::DesktopDirectory)
if ([string]::IsNullOrWhiteSpace($ds) -or !(Test-Path -LiteralPath $ds -PathType Container)) {throw "Windows desktop unavailable"}
$d=(Resolve-Path -LiteralPath $ds).Path
$ws=New-Object -ComObject "WScript.Shell"
$allowed=@($exe,(Join-Path $project "Builds\Campus-Blender-Windows\Windows\ReturnToQingfuUE.exe"),(Join-Path $project "Builds\Campus-FirstPlayable-Windows\Windows\ReturnToQingfuUE.exe"),(Join-Path $project "Builds\NorthPlaza-Windows\Windows\ReturnToQingfuUE.exe"))
$out=$null
foreach($name in @("重返庆附.lnk","重返庆附（UE5桌面版）.lnk")){
  $candidate=Join-Path $d $name
  if (!(Test-Path -LiteralPath $candidate)) {$out=$candidate;break}
  $item=Get-Item -LiteralPath $candidate
  if($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)){continue}
  $existing=$ws.CreateShortcut($candidate).TargetPath
  if ($existing -and $allowed -contains $existing) {$out=$candidate;break}
}
if (!$out){throw "Both desktop names already occupied by unrelated items; no overwrite."}
$l=$ws.CreateShortcut($out); $l.TargetPath=$exe; $l.WorkingDirectory=$gameRoot; $l.Arguments=""; $l.IconLocation="$exe,0"; $l.Description="重返庆附 | UE5 校园桌面版"; $l.WindowStyle=1; $l.Save()
if (!(Test-Path -LiteralPath $out -PathType Leaf)) {throw "Shortcut not created"}
$read=$ws.CreateShortcut($out)
if($read.TargetPath -ne $exe -or $read.WorkingDirectory -ne $gameRoot -or $read.Arguments -or !(Test-Path -LiteralPath $read.TargetPath -PathType Leaf)) {throw "Shortcut readback failed"}
$proof=[ordered]@{shortcut=$out;target=$read.TargetPath;working_directory=$read.WorkingDirectory;actual_windows_desktop=$d;target_exists=$true;content_present=$true;reopened_and_verified=$true;user_documents_moved=$false}
$proof|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $PSScriptRoot "physical-desktop-shortcut-proof.json") -Encoding UTF8
$proof|ConvertTo-Json

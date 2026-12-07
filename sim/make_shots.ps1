# Regenerates ModelSim screenshots: .\make_shots.ps1 [-Jobs "tag=doFile", ...]
# Default: all Part A / B / C waveforms and transcripts.
# Screenshots go to ..\screenshots\PartA_PE, PartB_SystolicArray or PartC_CNN
# depending on the first letter of the tag.
param([string[]]$Jobs = @("A_pe=wave_pe.do", "B1_systolic_4x4=wave_sys4.do", "B2_systolic_4x8=wave_sys8.do",
                          "C2_cnn_tiles=wave_cnn_tile.do", "C2_cnn_100images=wave_cnn_full.do"))
Set-Location $PSScriptRoot
$partDir = @{ "A" = "PartA_PE"; "B" = "PartB_SystolicArray"; "C" = "PartC_CNN" }
foreach ($j in $Jobs) {
    $tag, $do = $j.Split("=")
    $dir = Join-Path (Resolve-Path "..\screenshots").Path $partDir[$tag.Substring(0, 1)]
    New-Item -ItemType Directory -Force $dir | Out-Null
    $env:SHOTDIR = $dir -replace '\\', '/'
    $env:SHOTTAG = $tag
    Write-Output "capturing $tag ($do)"
    $p = Start-Process vsim -ArgumentList '-gui', '-do', $do -PassThru -WindowStyle Minimized
    if (-not $p.WaitForExit(120000)) { $p.Kill(); Write-Output "  timeout" }
    Get-Content shot_transcript.log, shot_wave.log -ErrorAction SilentlyContinue
    Remove-Item shot_transcript.log, shot_wave.log -ErrorAction SilentlyContinue
}
Remove-Item env:SHOTDIR, env:SHOTTAG

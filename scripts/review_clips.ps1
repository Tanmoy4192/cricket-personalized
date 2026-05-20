# Interactive clip review - one shot class at a time.
#
# For each .mp4 in the source folder, opens it in your default video player
# and asks: Keep, Delete, Skip, Replay, Open-folder, Quit.
#
# Usage:
#   .\scripts\review_clips.ps1 -Class drive
#       Reviews clips in data\incoming\drive\ - Keep moves to data\clips\drive\.
#
#   .\scripts\review_clips.ps1 -Class cut -Source data\clips
#       Reviews clips ALREADY in data\clips\cut\ to weed out old bad ones.
#       Keep does nothing (file stays); Delete removes it.
#
#   .\scripts\review_clips.ps1 -Class drive -DryRun
#       Show what would happen but don't touch files.
#
# Keys during review:
#   K   keep the clip                    (move to data\clips\<class>\ )
#   D   delete the clip                  (sent to Recycle Bin, not nuked)
#   S   skip / next                      (leave it where it is)
#   R   replay (open the video again)
#   O   open the source folder in Explorer
#   Q   quit the review

param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("drive", "cut", "pull_hook", "sweep", "defensive", "innovative", "glance")]
    [string]$Class,

    [string]$Source = "data\incoming",   # where the clips currently are
    [string]$Dest   = "data\clips",      # where keepers go
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$repo = "F:\cricket-shot-analysis"
Set-Location $repo

$srcDir  = Join-Path $repo (Join-Path $Source $Class)
$destDir = Join-Path $repo (Join-Path $Dest $Class)

# Resolve "review-in-place" mode: when source == destination, Keep is a no-op.
$inPlace = (Resolve-Path $Source -ErrorAction SilentlyContinue).Path -eq
           (Resolve-Path $Dest   -ErrorAction SilentlyContinue).Path

if (-not (Test-Path $srcDir)) {
    Write-Host "No folder at $srcDir - nothing to review." -ForegroundColor Yellow
    exit 0
}

# Need Microsoft.VisualBasic for "send to Recycle Bin" (safer than rm).
Add-Type -AssemblyName Microsoft.VisualBasic

$clips = Get-ChildItem $srcDir -Filter *.mp4 -File | Sort-Object Name
if (-not $clips) {
    Write-Host "No .mp4 files in $srcDir." -ForegroundColor Yellow
    exit 0
}

if (-not (Test-Path $destDir) -and -not $inPlace -and -not $DryRun) {
    New-Item -ItemType Directory -Path $destDir | Out-Null
}

Write-Host ""
Write-Host "Cricket Shot - clip review" -ForegroundColor Cyan
Write-Host ("-" * 60)
Write-Host "Class:    $Class"
Write-Host "Source:   $srcDir   ($($clips.Count) clips)"
if ($inPlace) {
    Write-Host "Mode:     review-in-place (Keep = no-op, Delete = remove)" -ForegroundColor Yellow
} else {
    Write-Host "Keep ->   $destDir"
}
if ($DryRun) { Write-Host "DRY-RUN:  no files will be moved or deleted" -ForegroundColor Yellow }
Write-Host ""
Write-Host "Keys:  [K]eep  [D]elete  [S]kip  [R]eplay  [O]pen folder  [Q]uit" -ForegroundColor Green
Write-Host ""

$kept = $deleted = $skipped = 0
$lastProc = $null

function Open-Clip($path) {
    # Start the default video player. Returns the Process so we can close it later.
    try {
        return Start-Process -FilePath $path -PassThru -ErrorAction Stop
    } catch {
        Write-Host "  (could not launch player: $($_.Exception.Message))" -ForegroundColor Red
        return $null
    }
}
function Close-Clip($proc) {
    if ($null -ne $proc -and -not $proc.HasExited) {
        try { $proc.CloseMainWindow() | Out-Null; Start-Sleep -Milliseconds 200 } catch {}
        try { if (-not $proc.HasExited) { $proc | Stop-Process -Force } } catch {}
    }
}

for ($i = 0; $i -lt $clips.Count; $i++) {
    $clip = $clips[$i]
    $sizeKB = [math]::Round($clip.Length / 1KB, 1)
    Write-Host ("[{0,3}/{1,3}] {2}   ({3} KB)" -f ($i + 1), $clips.Count, $clip.Name, $sizeKB) -ForegroundColor White

    Close-Clip $lastProc
    $lastProc = Open-Clip $clip.FullName

    $decided = $false
    while (-not $decided) {
        $key = [Console]::ReadKey($true).Key
        switch ($key) {
            'K' {
                if ($inPlace) {
                    Write-Host "  kept (already in $destDir)" -ForegroundColor Green
                } elseif ($DryRun) {
                    Write-Host "  [dry-run] would move -> $destDir\$($clip.Name)" -ForegroundColor Green
                } else {
                    $target = Join-Path $destDir $clip.Name
                    if (Test-Path $target) {
                        Write-Host "  duplicate already in dest - leaving source, NOT moving" -ForegroundColor Yellow
                    } else {
                        Move-Item $clip.FullName -Destination $target -Force
                        Write-Host "  kept -> $target" -ForegroundColor Green
                    }
                }
                $kept++
                $decided = $true
            }
            'D' {
                if ($DryRun) {
                    Write-Host "  [dry-run] would delete $($clip.FullName)" -ForegroundColor Red
                } else {
                    Close-Clip $lastProc; $lastProc = $null
                    [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile(
                        $clip.FullName,
                        [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
                        [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin
                    )
                    Write-Host "  deleted (Recycle Bin)" -ForegroundColor Red
                }
                $deleted++
                $decided = $true
            }
            'S' {
                Write-Host "  skipped" -ForegroundColor DarkGray
                $skipped++
                $decided = $true
            }
            'R' {
                Close-Clip $lastProc
                $lastProc = Open-Clip $clip.FullName
                Write-Host "  replaying..." -ForegroundColor DarkGray
            }
            'O' {
                Start-Process explorer.exe $srcDir
                Write-Host "  opened folder - back to clip..." -ForegroundColor DarkGray
            }
            'Q' {
                Write-Host ""
                Write-Host "  Quitting review." -ForegroundColor Yellow
                Close-Clip $lastProc
                Write-Host ""
                Write-Host ("Summary:  kept {0}   deleted {1}   skipped {2}" -f $kept, $deleted, $skipped) -ForegroundColor Cyan
                exit 0
            }
            default {
                Write-Host "  Use K / D / S / R / O / Q" -ForegroundColor DarkGray
            }
        }
    }
}

Close-Clip $lastProc

Write-Host ""
Write-Host "Done with class '$Class'." -ForegroundColor Cyan
Write-Host ("Summary:  kept {0}   deleted {1}   skipped {2}" -f $kept, $deleted, $skipped)
if (-not $inPlace -and -not $DryRun -and $kept -gt 0) {
    Write-Host ""
    Write-Host "Next:" -ForegroundColor Yellow
    Write-Host "  Repeat for the next class:   .\scripts\review_clips.ps1 -Class cut"
    Write-Host "  Or retrain + redeploy now:   .\redeploy.ps1"
}

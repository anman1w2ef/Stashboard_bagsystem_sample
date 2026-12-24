# Makes the Thunderstore zip of the bag mod from package\ and the MeatKit build, and puts it in the work folder.
#
# The zip keeps the two parts apart (the user, 2026-12-11):
#   Items\  the item models: the MeatKit build's DLL and asset bundles (the DLL loads the bundles from its own folder)
#   Bags\   the bag system: package\Bags\*.stashbag.json (StashBoard reads them from any folder under BepInEx\plugins)
#   and at the top: manifest.json, icon.png, README.md, CHANGELOG.md, MAKING_BAGS.md, StashBagEditor.html (package\)
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\pack.ps1 -Label 0.1.0-a1 [-Work <dir>] [-Force]
#
# The bag items (models) come from the MeatKit build: in Unity, StashBoard > Make and build bags
# (unity\Assets\StashBags\Editor\StashBagBuilder.cs). Its output, unity\AssetBundles\<name>\<version>\, must exist;
# the zip takes its DLL and asset bundles (MeatKit's own manifest, icon and readme are not used).
#
# Label 0.1.0-a1  test build: manifest version "0.1.0-a1", description "TEST 0.1.0-a1 - ...";
#                 zip Stashboard_bagsystem_sample-0.1.0-a1-test.zip
#       0.1.0     release: package\manifest.json must already say 0.1.0; zip Stashboard_bagsystem_sample-0.1.0.zip
# -TestCubes      the test cubes instead (test_cubes\package\, tools\make_test_cubes.py; built with StashBoard > Test cubes):
#                 zip Stashboard_bag_test_cubes-<Label>-test.zip, into <Work>\bag_test_cubes_work\<Label>\; test labels only
# Out: <Work>\bagsystem_sample_work\<Label>\ (default Work: G:\倉庫\H3VR_mod\Stashboard)
# Checks: every *.stashbag.json and the manifest are valid JSON, the description is at most 250 characters.
param(
  [Parameter(Mandatory = $true)][string]$Label,
  [string]$Work = "G:\倉庫\H3VR_mod\Stashboard",
  [switch]$Force,
  [switch]$TestCubes
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$pkg = Join-Path $root "package"
$name = "Stashboard_bagsystem_sample"
$bundle = "stashboard_bags"
$workDir = "bagsystem_sample_work"
if ($TestCubes) {
  $pkg = Join-Path $root "test_cubes\package"
  $name = "Stashboard_bag_test_cubes"
  $bundle = "stashboard_test_cubes"
  $workDir = "bag_test_cubes_work"
}

if ($Label -notmatch '^(\d+\.\d+\.\d+)(-[ab]\d+)?$') { throw "label must look like 0.1.0 or 0.1.0-a1" }
$version = $Matches[1]
$test = $Label -ne $version
if ($TestCubes -and -not $test) { throw "the test cubes are never released: use a label like 1.0.0-a1" }

$manifest = Get-Content (Join-Path $pkg "manifest.json") -Raw -Encoding UTF8 | ConvertFrom-Json
if ($manifest.version_number -ne $version) { throw "package\manifest.json says $($manifest.version_number), the label says $version" }
$bags = Join-Path $pkg "Bags"
if (@(Get-ChildItem $pkg -Filter "*.stashbag.json").Count -gt 0) { throw "put the definitions in package\Bags\, not package\" }
foreach ($f in Get-ChildItem $bags -Filter "*.stashbag.json") {
  try { $null = Get-Content $f.FullName -Raw -Encoding UTF8 | ConvertFrom-Json } catch { throw "$($f.Name) is not valid JSON: $($_.Exception.Message)" }
}
if ($test) {
  $manifest.version_number = $Label
  $manifest.description = "TEST $Label - " + $manifest.description
  # not in a test build: it is tried with a test build of StashBoard, before that version is on Thunderstore
  $manifest.dependencies = @($manifest.dependencies | Where-Object { $_ -notlike "AnNmann_1w2ef-StashBoard-*" })
}
if ($manifest.description.Length -gt 250) { throw "description is $($manifest.description.Length) characters (Thunderstore: 250 at most)" }

# The MeatKit build: the plugin that hands the bundles to OtherLoader, and the bundles.
$built = Join-Path $root ("unity\AssetBundles\$name\$version")
foreach ($need in @("$name.dll", $bundle, "late_$bundle")) {
  if (-not (Test-Path (Join-Path $built $need))) { throw "$built\$need is missing: build the bags in Unity first (StashBoard > Make and build bags)" }
}
$skip = @("manifest.json", "icon.png", "README.md", "CHANGELOG.md")
$items = @(Get-ChildItem $built -File | Where-Object { $skip -notcontains $_.Name -and $_.Extension -ne ".zip" })

$out = Join-Path $Work ($workDir + "\" + $Label)
if ((Test-Path $out) -and -not $Force) { throw "$out exists (use -Force)" }
New-Item -ItemType Directory -Force $out | Out-Null
$zipName = if ($test) { "$name-$Label-test.zip" } else { "$name-$Label.zip" }
$zipPath = Join-Path $out $zipName
if (Test-Path $zipPath) { Remove-Item $zipPath }

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$utf8 = New-Object System.Text.UTF8Encoding($false) # no BOM: Thunderstore rejects a manifest with one
$fs = [System.IO.File]::Open($zipPath, [System.IO.FileMode]::CreateNew)
$zip = New-Object System.IO.Compression.ZipArchive($fs, [System.IO.Compression.ZipArchiveMode]::Create)
try {
  $json = ($manifest | ConvertTo-Json -Depth 5)
  $e = $zip.CreateEntry("manifest.json")
  $w = New-Object System.IO.StreamWriter($e.Open(), $utf8)
  $w.Write($json); $w.Close()
  foreach ($f in Get-ChildItem $pkg -File) {
    if ($f.Name -eq "manifest.json") { continue }
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $f.FullName, $f.Name) | Out-Null
  }
  foreach ($f in Get-ChildItem $bags -File) {
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $f.FullName, "Bags/" + $f.Name) | Out-Null
  }
  foreach ($f in $items) {
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $f.FullName, "Items/" + $f.Name) | Out-Null
  }
}
finally { $zip.Dispose(); $fs.Dispose() }

$sha = (Get-FileHash $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
$lines = @("$name $Label", "zip: $zipName", "sha256: $sha", ("made: " + (Get-Date -Format "yyyy-MM-dd HH:mm")), "files:")
foreach ($f in Get-ChildItem $pkg -File) { $lines += "  " + $f.Name }
foreach ($f in Get-ChildItem $bags -File) { $lines += "  Bags/" + $f.Name }
foreach ($f in $items) { $lines += "  Items/" + $f.Name + "  (MeatKit build " + $f.LastWriteTime.ToString("yyyy-MM-dd HH:mm") + ", " + $f.Length + " bytes)" }
[System.IO.File]::WriteAllLines((Join-Path $out "BUILD-$Label.txt"), $lines, $utf8)
Write-Output "Made $zipPath"

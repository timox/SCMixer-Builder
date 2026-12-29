# Build and exercise the real installer on a fresh Windows x64 Actions runner.
param([Parameter(Mandatory)][string]$Artifact, [Parameter(Mandatory)][string]$Plugin)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$Artifact = (Resolve-Path $Artifact).Path
$version = $env:RELEASE_VERSION
if ($Plugin -cnotmatch '^[A-Za-z0-9][A-Za-z0-9 _-]{0,59}$' -or
    $version -cnotmatch '^(0|[1-9][0-9]{0,5})(\.(0|[1-9][0-9]{0,5})){2}$') {
    throw 'Invalid installer identity'
}

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Redist.14.Latest -property installationPath
if (!$vs) { throw 'MSVC redistributable missing' }
$runtime = Get-ChildItem "$vs\VC\Redist\MSVC\*\vc_redist.x64.exe" |
    Sort-Object { $_.VersionInfo.FileVersionRaw } -Descending | Select-Object -First 1
if (!$runtime) { throw 'vc_redist.x64.exe missing' }
$signature = Get-AuthenticodeSignature $runtime.FullName
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation,') {
    throw 'Untrusted Visual C++ redistributable'
}
$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
& $iscc /Qp "/DPlugin=$Plugin" "/DReleaseVersion=$version" "/DArtifact=$Artifact" `
    "/DRuntime=$($runtime.FullName)" "/DRuntimeVersion=$($runtime.VersionInfo.FileVersionRaw)" "$PSScriptRoot\vst_setup.iss"

function Invoke-Setup([string]$File) {
    $result = Start-Process $File -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -Wait -PassThru
    if ($result.ExitCode -ne 0) { throw "$File failed ($($result.ExitCode))" }
}
$setup = "$Artifact\Setup-VST3.exe"
$source = "$Artifact\$Plugin.vst3"
$dest = "$env:CommonProgramFiles\VST3\$Plugin.vst3"
$uninstall = "$env:ProgramFiles\SCMixer\VST3\$Plugin\unins000.exe"
if ((Test-Path $dest) -or (Test-Path $uninstall)) { throw 'Expected a clean runner' }

Invoke-Setup $setup
$binary = "$dest\Contents\x86_64-win\$Plugin.vst3"
Remove-Item -LiteralPath $binary
Invoke-Setup $setup
foreach ($file in Get-ChildItem $source -Recurse -File) {
    $installed = Join-Path $dest ([IO.Path]::GetRelativePath($source, $file.FullName))
    if ((Get-FileHash $file.FullName).Hash -ne (Get-FileHash $installed).Hash) {
        throw "Installed file mismatch: $installed"
    }
}
Invoke-Setup $uninstall
if (Test-Path $dest) { throw "Uninstall left files under $dest" }
@{
    plugin = $Plugin
    version = $version
    sha256 = (Get-FileHash $setup).Hash
    runtime = $runtime.VersionInfo.FileVersionRaw.ToString()
} | ConvertTo-Json | Set-Content "$Artifact\setup.json"
Write-Host "Installation, repair and removal OK: $Plugin $version"

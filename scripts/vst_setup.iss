; The release version changes on upgrades, the identity and bundle path do not.
[Setup]
AppId=SCMixer.VST3.{#Plugin}
AppName={#Plugin} VST3
AppVersion={#ReleaseVersion}
AppPublisher=SCMixer
DefaultDirName={autopf}\SCMixer\VST3\{#Plugin}
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Artifact}
OutputBaseFilename=Setup-VST3
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Files]
Source: "{#Runtime}"; Flags: dontcopy
Source: "{#Artifact}\{#Plugin}.vst3\*"; DestDir: "{commoncf64}\VST3\{#Plugin}.vst3"; Flags: ignoreversion recursesubdirs createallsubdirs

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Current, Required: Int64;
  Code: Integer;
begin
  Result := '';
  if not StrToVersion('{#RuntimeVersion}', Required) then
    RaiseException('Invalid runtime version');
  if GetPackedVersion(ExpandConstant('{sys}\vcruntime140.dll'), Current) and
     (ComparePackedVersion(Current, Required) >= 0) then
    exit;
  ExtractTemporaryFile('vc_redist.x64.exe');
  if not Exec(ExpandConstant('{tmp}\vc_redist.x64.exe'),
              '/install /quiet /norestart', '', SW_HIDE, ewWaitUntilTerminated, Code) then
    Result := SysErrorMessage(Code)
  else if Code = 3010 then
    NeedsRestart := True
  else if Code <> 0 then
    Result := Format('Microsoft Visual C++ x64 (%d)', [Code]);
end;

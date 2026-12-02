; Script oficial Inno Setup 6 do MediaForge (Windows 10/11 x64)
; Instalacao por usuario sem exigir privilegios administrativos e preservacao de configuracoes.

#ifndef AppVersion
  #define AppVersion "1.0.0-rc.1"
#endif

#define AppName "MediaForge"
#define AppPublisher "MediaForge Contributors"
#define AppURL "https://github.com/filipedepaulasilva/MediaForge"
#define AppExeName "MediaForge.exe"

[Setup]
AppId={{8E9B7D1A-4C6F-4A2B-9E3A-7F12D5C8A901}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
AllowNoIcons=yes
LicenseFile=..\LICENSE
OutputDir=..\dist\release
OutputBaseFilename=MediaForge-v{#AppVersion}-windows-x64-setup
SetupIconFile=..\assets\mediaforge.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes
DisableProgramGroupPage=auto

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Empacotamento --onedir completo (mantem DLLs Qt/PySide6 LGPLv3 soltas e substituiveis)
Source: "..\dist\MediaForge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon
Name: "{autoprograms}\Desinstalar {#AppName}"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Remove apenas caches temporarios na pasta de instalacao; preserva configuracoes do usuario em %LOCALAPPDATA%\MediaForge
Type: filesandordirs; Name: "{app}\__pycache__"

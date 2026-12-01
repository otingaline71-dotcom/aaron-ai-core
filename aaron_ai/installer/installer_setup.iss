; ============================================================================
; Inno Setup Script (installer_setup.iss) — Aaron AI Core v6.1
; Собирает полноценный инсталлятор Aaron_AI_Setup.exe с выбором папки установки
; (Program Files / LocalAppData), созданием ярлыков на Рабочем столе, в меню Пуск,
; регистрацией AppUserModelID для иконки на Панели задач Windows и ассоциациями.
; ============================================================================

#define MyAppName "Aaron AI Core"
#define MyAppVersion "6.1.0"
#define MyAppPublisher "Aaron AI Suite"
#define MyAppURL "https://github.com/otingaline71-dotcom/vortex-code"
#define MyAppExeName "AaronAICore.exe"
#define MyAppUserModelID "AaronAI.Core.DesktopSuite.v6"

[Setup]
AppId={{8F9E4A21-6C5B-4E19-9B12-7D3A90C4E601}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
; Позволяет пользователю выбрать Program Files или LocalAppData без обязательных прав администратора
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist_installer
OutputBaseFilename=Aaron_AI_Setup
SetupIconFile=..\..\logo.ico
UninstallDisplayIcon={app}\logo.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesAssociations=yes

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce
Name: "quicklaunchicon"; Description: "Закрепить ярлык для Панели задач Windows"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
Source: "..\..\dist\AaronAICore.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\aaron_ai_core.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\logo.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\guide_mascot.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\aaron_ai\*"; DestDir: "{app}\aaron_ai"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; 1. Ярлык в меню «Пуск» (с привязкой AppUserModelID и собственной иконкой .ico)
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\logo.ico"; AppUserModelID: "{#MyAppUserModelID}"; Comment: "Aaron AI Core v6.1 — Multimodal AI Suite"
Name: "{group}\Удалить {#MyAppName}"; Filename: "{uninstallexe}"

; 2. Ярлык на Рабочем столе (Desktop Shortcut)
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\logo.ico"; AppUserModelID: "{#MyAppUserModelID}"; Tasks: desktopicon; Comment: "Aaron AI Core v6.1 — Multimodal AI Suite"

; 3. Ярлык для быстрого запуска / Панели задач
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\logo.ico"; AppUserModelID: "{#MyAppUserModelID}"; Tasks: quicklaunchicon

[Registry]
; Регистрация AppUserModelID для корректной иконки на нижней Панели задач Windows
Root: HKA; Subkey: "Software\Classes\AppUserModelId\{#MyAppUserModelID}"; ValueType: string; ValueName: "DisplayName"; ValueData: "{#MyAppName}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\AppUserModelId\{#MyAppUserModelID}"; ValueType: string; ValueName: "IconUri"; ValueData: "{app}\logo.ico"

; Ассоциация архивов бэкапов .aaronpkg с Aaron AI Core
Root: HKA; Subkey: "Software\Classes\.aaronpkg"; ValueType: string; ValueName: ""; ValueData: "AaronAIBackupPackage"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\AaronAIBackupPackage"; ValueType: string; ValueName: ""; ValueData: "Aaron AI Core Backup Bundle"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\AaronAIBackupPackage\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\logo.ico,0"
Root: HKA; Subkey: "Software\Classes\AaronAIBackupPackage\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

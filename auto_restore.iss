[Setup]
AppId={{1862BD5B-9419-4B67-866B-A93469EC7826}
AppName=Positioner Auto Restore
AppVersion=0.8.7a1+auto1
AppPublisher=Positioner local build
DefaultDirName={localappdata}\Programs\Positioner Auto Restore
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
SetupIconFile=src\positioner_ui\assets\favicon_positioner.ico
UninstallDisplayIcon={app}\Positioner.exe
Compression=lzma2/fast
SolidCompression=yes
OutputDir=build\installer
OutputBaseFilename=Positioner-Auto-Restore-Setup
WizardStyle=modern
RestartApplications=no

[Tasks]
Name: "startup"; Description: "Start minimized when I sign in"

[Dirs]
Name: "{app}\configs"
Name: "{app}\logs"

[Files]
Source: "build\auto\Positioner.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\auto\python*.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\auto\version.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\auto\lib\*"; DestDir: "{app}\lib"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "build\auto\src\movement_transitions\*.py"; DestDir: "{app}\src\movement_transitions"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"
Source: "AUTO_RESTORE.md"; DestDir: "{app}"
; Existing snapshots are copied locally, never embedded in the installer.
Source: "{commonpf32}\Positioner\configs\app_config.json"; DestDir: "{app}\configs"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall
Source: "{commonpf32}\Positioner\configs\snapshots_data.json"; DestDir: "{app}\configs"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{userprograms}\Positioner Auto Restore"; Filename: "{app}\Positioner.exe"; WorkingDir: "{app}"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "PositionerAutoRestore"; ValueData: """{app}\Positioner.exe"" --min"; Tasks: startup; Flags: uninsdeletevalue createvalueifdoesntexist

[Run]
Filename: "{app}\Positioner.exe"; Description: "Launch Positioner Auto Restore"; Flags: nowait postinstall skipifsilent

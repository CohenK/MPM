; Inno Setup script for MPM. Open this in Inno Setup Compiler and press Compile (Ctrl+F9).
; Run it from the MPM project folder, after "pyinstaller MPM.spec" has made dist\MPM.exe.

[Setup]
AppId={{231AEB7F-BBC2-4C31-A18E-8C2EDF19A195}
AppName=MPM
AppVersion=2.0
AppPublisher=CohenK
; installs for the current user only, so the app can create and write its profiles folder without admin rights
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\MPM
DisableProgramGroupPage=yes
OutputDir=installer
OutputBaseFilename=MPM_WINDOWS_2.0_setup
SetupIconFile=lock_and_key.ico
UninstallDisplayIcon={app}\MPM.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\MPM.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "src\assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\MPM"; Filename: "{app}\MPM.exe"
Name: "{autodesktop}\MPM"; Filename: "{app}\MPM.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MPM.exe"; Description: "Launch MPM"; Flags: nowait postinstall skipifsilent

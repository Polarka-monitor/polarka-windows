; Inno Setup script: installs the PyInstaller folder for the current user, no administrator needed.
#define AppVersion GetEnv("POLARKA_VERSION")

[Setup]
AppId={{6E7C2B4D-3F0A-4C7E-9B1D-5A2F8C0D4E71}
AppName=Polarka
AppVersion={#AppVersion}
AppPublisher=Polarka (polarka.org)
AppPublisherURL=https://polarka.org
DefaultDirName={localappdata}\Programs\Polarka
DefaultGroupName=Polarka
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Polarka-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
UninstallDisplayName=Polarka
; the program holds this mutex while it runs (app.py MUTEX_NAME): setup and uninstall wait for it to close
AppMutex=PolarkaWindows,Global\PolarkaWindows
CloseApplications=yes

[Languages]
Name: "cs"; MessagesFile: "compiler:Languages\Czech.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Polarka\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Polarka"; Filename: "{app}\Polarka.exe"
Name: "{autodesktop}\Polarka"; Filename: "{app}\Polarka.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Polarka.exe"; Description: "{cm:LaunchProgram,Polarka}"; Flags: nowait postinstall skipifsilent

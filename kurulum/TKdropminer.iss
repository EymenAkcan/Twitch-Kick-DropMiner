; TKdropminer Windows kurulumu (Inno Setup 6)
; Derleme: ISCC.exe kurulum\TKdropminer.iss
; Çıktı:   TKdropminer_Kurulum.exe (depo kökü)

#define UygulamaAdi "TKdropminer"
#define UygulamaSurum "1.0.9"

[Setup]
AppId={{A7C31F8E-5B2D-4E6A-9C1F-3D8B7A2E5F40}
AppName={#UygulamaAdi}
AppVersion={#UygulamaSurum}
AppVerName={#UygulamaAdi} v{#UygulamaSurum}
AppPublisher={#UygulamaAdi}
DefaultDirName={localappdata}\Programs\{#UygulamaAdi}
DisableProgramGroupPage=yes
DefaultGroupName={#UygulamaAdi}
PrivilegesRequired=lowest
OutputDir=..
OutputBaseFilename=TKdropminer_Kurulum
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\veri\tkdropminer.ico
UninstallDisplayIcon={app}\TKdropminer.exe
CloseApplications=force
RestartApplications=no
ShowLanguageDialog=auto

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
turkish.BaslangictaCalistir=Windows açılırken TKdropminer'i başlat
english.BaslangictaCalistir=Start TKdropminer with Windows

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "{cm:BaslangictaCalistir}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\TKdropminer.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#UygulamaAdi}"; Filename: "{app}\TKdropminer.exe"
Name: "{autodesktop}\{#UygulamaAdi}"; Filename: "{app}\TKdropminer.exe"; Tasks: desktopicon
Name: "{userstartup}\{#UygulamaAdi}"; Filename: "{app}\TKdropminer.exe"; Tasks: autostart

[Run]
Filename: "{app}\TKdropminer.exe"; Description: "{cm:LaunchProgram,{#UygulamaAdi}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\settings.json"
Type: files; Name: "{app}\auth.json"
Type: files; Name: "{app}\kampanya_cache.json"

[Code]
// Kurulum exe'sinin yanında taşınabilir sürümün verileri varsa (token, ayarlar,
// önbellek) yeni kurulum klasörüne kopyala: kullanıcı yeniden giriş yapmasın.
procedure VerileriTasima();
var
  Kaynak: String;
  Dosyalar: array[0..2] of String;
  i: Integer;
begin
  Kaynak := ExpandConstant('{src}');
  Dosyalar[0] := 'auth.json';
  Dosyalar[1] := 'settings.json';
  Dosyalar[2] := 'kampanya_cache.json';
  for i := 0 to 2 do
  begin
    if FileExists(Kaynak + '\' + Dosyalar[i]) and
       not FileExists(ExpandConstant('{app}\') + Dosyalar[i]) then
    begin
      CopyFile(Kaynak + '\' + Dosyalar[i],
               ExpandConstant('{app}\') + Dosyalar[i], False);
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    VerileriTasima();
end;

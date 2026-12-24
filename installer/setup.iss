[Setup]
AppName=QL Diem Sinh Vien
AppVersion=1.0
DefaultDirName={autopf}\QLDiemSV
DefaultGroupName=QLDiemSV
OutputBaseFilename=Setup_QLDiemSV
OutputDir=.
Compression=lzma
SolidCompression=yes

[Files]
Source: "..\dist\QLDiemSV\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "config.ini"; DestDir: "{app}"; Flags: onlyifdoesntexist

[Icons]
Name: "{group}\QL Diem Sinh Vien"; Filename: "{app}\QLDiemSV.exe"
Name: "{commondesktop}\QL Diem Sinh Vien"; Filename: "{app}\QLDiemSV.exe"

[Run]
Filename: "{app}\QLDiemSV.exe"; Description: "Chạy ứng dụng QL Điểm Sinh Viên"; Flags: nowait postinstall skipifsilent

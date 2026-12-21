// Stage 7.3: writes the compiled schematic (parts with unique id paths, and pins) for make_import.py.
// Body for run_altium_script.
var
    W : IWorkspace;
    P : IProject;
    F : IDocument;
    C : IComponent;
    L, LP : TStringList;
    i, j : Integer;
W := GetWorkspace;
P := nil;
for i := 0 to W.DM_ProjectCount - 1 do
    if UpperCase(W.DM_Projects(i).DM_ProjectFullPath) = 'C:\USERS\PUBLIC\DOCUMENTS\ALTIUM\ARTIX7_DAQ\ARTIX7_DAQ.PRJPCB' then P := W.DM_Projects(i);
if P = nil then
begin
    ResultText := 'project not open';
    Exit;
end;
P.DM_Compile;
F := P.DM_DocumentFlattened;
L := TStringList.Create;
LP := TStringList.Create;
for i := 0 to F.DM_ComponentCount - 1 do
begin
    C := F.DM_Components(i);
    L.Add(C.DM_PhysicalDesignator + '|' + C.DM_UniqueId + '|' + C.DM_Footprint + '|' + C.DM_Comment + '|' + C.DM_LibraryReference + '|' + ExtractFileName(C.DM_OwnerDocumentFullPath) + '|' + C.DM_Description);
    for j := 0 to C.DM_PinCount - 1 do
        LP.Add(C.DM_PhysicalDesignator + '|' + C.DM_Pins(j).DM_PinNumber + '|' + C.DM_Pins(j).DM_FlattenedNetName);
end;
L.SaveToFile('C:\Users\Public\altium_mcp\artix7\eco\src_comps.txt');
LP.SaveToFile('C:\Users\Public\altium_mcp\artix7\eco\src_pins.txt');
ResultText := IntToStr(L.Count) + ' components, ' + IntToStr(LP.Count) + ' pins';
L.Free;
LP.Free;

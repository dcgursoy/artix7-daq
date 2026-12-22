// Writes the data of every part from the compiled schematics to parts.psv, one row per part, for make_bom.py.
var
    Prj, Doc, Cmp, Prm : IDispatch;
    S, V, Mf, Mpn, Lc, Va, Ds : String;
    i, j : Integer;

Prj := GetWorkspace.DM_FocusedProject;
if Prj.DM_ProjectFileName <> 'Artix7_DAQ.PrjPcb' then
begin
    ResultText := 'focus Artix7_DAQ.PrjPcb first';
    Exit;
end;
Doc := Prj.DM_DocumentFlattened;
List1.Clear;
List1.Add('designator|value|footprint|manufacturer|mpn|lcsc|description');
for i := 0 to Doc.DM_ComponentCount - 1 do
begin
    Cmp := Doc.DM_Components(i);
    Mf := '';
    Mpn := '';
    Lc := '';
    Va := '';
    Ds := '';
    for j := 0 to Cmp.DM_ParameterCount - 1 do
    begin
        Prm := Cmp.DM_Parameters(j);
        S := Prm.DM_Name;
        V := Prm.DM_Value;
        if S = 'Manufacturer' then Mf := V;
        if S = 'Manufacturer Part Number' then Mpn := V;
        if S = 'LCSC' then Lc := V;
        if S = 'Value' then Va := V;
        if S = 'Description' then Ds := V;
    end;
    List1.Add(Cmp.DM_PhysicalDesignator + '|' + Va + '|' + Cmp.DM_Footprint + '|' + Mf + '|' + Mpn + '|' + Lc + '|' + Ds);
end;
List1.SaveToFile('C:\Users\Public\altium_mcp\artix7\parts.psv');
ResultText := IntToStr(List1.Count - 1) + ' parts';

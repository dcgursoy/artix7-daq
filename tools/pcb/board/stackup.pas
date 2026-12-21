// Stage 7.1: JLC06161H-3313F layer stack on the new Artix7_DAQ.PcbDoc (docs/layout_plan.md section 2).
// Body for run_altium_script. Runs once, it stops when the board already has more than two layers.
var
    Board, LS, L, D : IDispatch;
    S, Path : String;
    i : Integer;
Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
LS := Board.LayerStack_V7;
if LS.LayersInStackCount <> 2 then
begin
    ResultText := 'stack already has ' + IntToStr(LS.LayersInStackCount) + ' layers';
    Exit;
end;
PCBServer.PreProcess;
LS.InsertLayer(eMidLayer1);
LS.InsertLayer(eMidLayer2);
LS.InsertLayer(eMidLayer3);
LS.InsertLayer(eMidLayer4);
SandboxLog('inserted');
List1.Clear;
List1.Add('L1_TOP|0.035|0.0994|4.1|P|3313 RC57% x1');
List1.Add('L2_GND|0.0152|0.150|4.36|C|FR-4 core 0.15 mm H/H oz');
List1.Add('L3_SIG|0.0152|0.9208|4.44|P|7628 + 0.5 mm core + 7628');
List1.Add('L4_PWR|0.0152|0.150|4.36|C|FR-4 core 0.15 mm H/H oz');
List1.Add('L5_GND|0.0152|0.0994|4.1|P|3313 RC57% x1');
List1.Add('L6_BOT|0.035|0|0|-|');
L := LS.FirstLayer;
i := 0;
S := '';
while SandboxTick(20) and (L <> nil) and (i < List1.Count) do
begin
    S1 := List1[i];
    List2.Clear;
    List2.Delimiter := '|';
    List2.StrictDelimiter := True;
    List2.DelimitedText := S1;
    SandboxLog('layer ' + IntToStr(i) + ' ' + L.Name);
    L.Name := List2[0];
    L.CopperThickness := MM(ParseNum(List2[1]));
    if List2[4] <> '-' then
    begin
        D := L.Dielectric;
        if List2[4] = 'C' then D.DielectricType := eCore else D.DielectricType := ePrePreg;
        D.DielectricHeight := MM(ParseNum(List2[2]));
        D.DielectricConstant := ParseNum(List2[3]);
        D.DielectricMaterial := List2[5];
    end;
    S := S + L.Name + ' ';
    L := LS.NextLayer(L);
    i := i + 1;
end;
SandboxLog('masks');
LS.DielectricTop.DielectricHeight := MM(0.0254);
LS.DielectricTop.DielectricConstant := 3.8;
LS.DielectricTop.DielectricMaterial := 'LPI solder mask';
LS.DielectricBottom.DielectricHeight := MM(0.0254);
LS.DielectricBottom.DielectricConstant := 3.8;
LS.DielectricBottom.DielectricMaterial := 'LPI solder mask';
PCBServer.PostProcess;
SandboxLog('save');
SaveDoc(Path);
if FileExists(Path) then S := S + ' on disk' else S := S + ' NOT on disk';
ResultText := S;

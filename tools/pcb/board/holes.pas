// Stage 7.1: four M3 holes, 3.2 mm non plated, with 7.4 mm keep outs. Removes what an earlier run made.
// Body for run_altium_script.
var
    Board, C, It, O : IDispatch;
    Rg : IPCB_Region;
    P : IPCB_Pad;
    Victims : TInterfaceList;
    Path : String;
    i, k, OX, OY, HX, HY : Integer;
    A, Rk : Double;
Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
OX := Board.XOrigin;
OY := Board.YOrigin;
Victims := TInterfaceList.Create;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(ePadObject, eRegionObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while SandboxTick(20) and (O <> nil) do
begin
    if (O.ObjectId = ePadObject) and (O.Component = nil) and (Copy(O.Name, 1, 2) = 'MH') then Victims.Add(O);
    if (O.ObjectId = eRegionObject) and (O.Layer = eKeepOutLayer) then Victims.Add(O);
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
PCBServer.PreProcess;
for i := 0 to Victims.Count - 1 do Board.RemovePCBObject(Victims.Items[i]);
Victims.Free;
for i := 0 to 3 do
begin
    if (i = 0) or (i = 2) then HX := OX + MM(4) else HX := OX + MM(96);
    if i < 2 then HY := OY + MM(4) else HY := OY + MM(96);
    P := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
    P.X := HX;
    P.Y := HY;
    P.Layer := eMultiLayer;
    P.Plated := False;
    P.HoleSize := MM(3.2);
    P.TopXSize := MM(3.2);
    P.TopYSize := MM(3.2);
    P.MidXSize := MM(3.2);
    P.MidYSize := MM(3.2);
    P.BotXSize := MM(3.2);
    P.BotYSize := MM(3.2);
    P.TopShape := eRounded;
    P.Name := 'MH' + IntToStr(i + 1);
    Board.AddPCBObject(P);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, P.I_ObjectAddress);
    C := PCBServer.PCBContourFactory;
    Rk := 3.7 / Cos(Pi / 32);
    for k := 0 to 31 do
    begin
        A := 2 * Pi * k / 32;
        C.AddPoint(HX + MM(Rk * Cos(A)), HY + MM(Rk * Sin(A)));
    end;
    Rg := PCBServer.PCBObjectFactory(eRegionObject, eNoDimension, eCreate_Default);
    Rg.Layer := eKeepOutLayer;
    Rg.SetOutlineContour(C);
    Board.AddPCBObject(Rg);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Rg.I_ObjectAddress);
end;
PCBServer.PostProcess;
SaveDoc(Path);
ResultText := '4 holes with 7.4 mm keep outs';

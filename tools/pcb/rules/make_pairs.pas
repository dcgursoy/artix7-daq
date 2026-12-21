// Stage 7.3: the differential pair objects, once the netlist is on the board.
// Body for run_altium_script. Reads rules\pairs.txt from tools\pcb\rules.py. Safe to run again, it replaces every pair
// object. The classes of pairs already exist and find the pairs by name.
var
    Board, It, O, Pr : IDispatch;
    Rows, Fld, NetNames : TStringList;
    Victims, NetObjs : TInterfaceList;
    Path, Dir, Missing : String;
    i, a, b, nP : Integer;
Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Dir := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\tools\pcb\rules\';
Board := PCBServer.GetPCBBoardByPath(Path);
if (Board = nil) or (not FileExists(Dir + 'pairs.txt')) then
begin
    ResultText := 'open the board and run rules.py first';
    Exit;
end;
Rows := TStringList.Create;
Fld := TStringList.Create;
Fld.Delimiter := '|';
Fld.StrictDelimiter := True;
NetNames := TStringList.Create;
Rows.LoadFromFile(Dir + 'pairs.txt');
Missing := '';
nP := 0;
Victims := TInterfaceList.Create;
NetObjs := TInterfaceList.Create;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eDifferentialPairObject, eNetObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if O.ObjectId = eDifferentialPairObject then Victims.Add(O);
    if O.ObjectId = eNetObject then
    begin
        NetNames.Add(O.Name);
        NetObjs.Add(O);
    end;
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
if NetNames.Count = 0 then
begin
    ResultText := 'no nets on the board yet, import the netlist first';
    Exit;
end;

PCBServer.PreProcess;
for i := 0 to Victims.Count - 1 do Board.RemovePCBObject(Victims.Items[i]);
for i := 0 to Rows.Count - 1 do
begin
    Fld.Clear;
    Fld.DelimitedText := Rows[i];
    a := NetNames.IndexOf(Fld[1]);
    b := NetNames.IndexOf(Fld[2]);
    if (a < 0) or (b < 0) then Missing := Missing + ' ' + Fld[0]
    else
    begin
        SandboxLog('pair ' + Fld[0]);
        Pr := PCBServer.PCBObjectFactory(eDifferentialPairObject, eNoDimension, eCreate_Default);
        Pr.Name := Fld[0];
        Pr.PositiveNet := NetObjs.Items[a];
        Pr.NegativeNet := NetObjs.Items[b];
        Board.AddPCBObject(Pr);
        PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Pr.I_ObjectAddress);
        nP := nP + 1;
    end;
end;
PCBServer.PostProcess;
SaveDoc(Path);
ResultText := IntToStr(nP) + ' pairs of ' + IntToStr(Rows.Count);
if Missing <> '' then ResultText := ResultText + ', no net for' + Missing;
Victims.Free;
NetObjs.Free;
NetNames.Free;
Rows.Free;
Fld.Free;

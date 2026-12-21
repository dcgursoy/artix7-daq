// Stage 7.2: the breakout rooms round U301, U401 and U501, and the small one round Y601.
// Body for run_altium_script. Reads rules\rooms.txt from tools\pcb\rules.py. Safe to run again, it replaces the ADQ_RM_
// rooms. Run it again after U301, U401, U501 or Y601 moved (rules.py first). A room is a rule of its own kind, so it
// does not disturb the priorities of the other rules. Its scope is its part, so the DRC reports a room left behind.
// The values are read back into the result, because no earlier project made a room by script.
var
    Board, It, O : IDispatch;
    Rm : IPCB_ConfinementConstraint;
    Rows, Fld : TStringList;
    Victims : TInterfaceList;
    BR : TCoordRect;
    Path, Dir, Bad : String;
    i, OX, OY, nR : Integer;

function Num(Idx : Integer) : Integer;
begin
    Result := MM(ParseNum(Fld[Idx]));
end;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Dir := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\tools\pcb\rules\';
Board := PCBServer.GetPCBBoardByPath(Path);
if (Board = nil) or (not FileExists(Dir + 'rooms.txt')) then
begin
    ResultText := 'open the board and run rules.py first';
    Exit;
end;
OX := Board.XOrigin;
OY := Board.YOrigin;
Rows := TStringList.Create;
Fld := TStringList.Create;
Fld.Delimiter := '|';
Fld.StrictDelimiter := True;
Rows.LoadFromFile(Dir + 'rooms.txt');
Bad := '';
nR := 0;
Victims := TInterfaceList.Create;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eRuleObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if Copy(O.Name, 1, 7) = 'ADQ_RM_' then Victims.Add(O);
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);

PCBServer.PreProcess;
for i := 0 to Victims.Count - 1 do
begin
    O := Victims.Items[i];
    Board.RemovePCBObject(O);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
end;
ResultText := '';
for i := 0 to Rows.Count - 1 do
begin
    Fld.Clear;
    Fld.DelimitedText := Rows[i];
    SandboxLog('room ' + Fld[0]);
    try
        Rm := PCBServer.PCBRuleFactory(eRule_ConfinementConstraint);
        Rm.Name := Fld[0];
        Rm.Scope1Expression := 'InComponent(''' + Fld[1] + ''')';
        Rm.Comment := 'Breakout room of ' + Fld[1];
        Rm.Kind := eConfineIn;
        SandboxLog('layer');
        Rm.ConstraintLayer := eTopLayer;
        SandboxLog('rectangle');
        BR := RectToCoordRect(Rect(OX + Num(2), OY + Num(5), OX + Num(4), OY + Num(3)));
        BR.Left := OX + Num(2);
        BR.Bottom := OY + Num(3);
        BR.Right := OX + Num(4);
        BR.Top := OY + Num(5);
        Rm.BoundingRect := BR;
        SandboxLog('add');
        Board.AddPCBObject(Rm);
        PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Rm.I_ObjectAddress);
        BR := Rm.BoundingRect;
        ResultText := ResultText + Rm.Name + ' x ' + FmtMM(BR.Left - OX, 3) + ' to ' + FmtMM(BR.Right - OX, 3) + ', y ' + FmtMM(BR.Bottom - OY, 3) + ' to ' + FmtMM(BR.Top - OY, 3) + #13#10;
        nR := nR + 1;
    except
        Bad := Bad + Fld[0] + ' ' + ExceptionMessage + #13#10;
    end;
end;
PCBServer.PostProcess;
if Bad = '' then SaveDoc(Path);
ResultText := IntToStr(nR) + ' rooms' + #13#10 + ResultText;
if Bad <> '' then ResultText := ResultText + 'PROBLEMS, not saved' + #13#10 + Bad;
Victims.Free;
Rows.Free;
Fld.Free;

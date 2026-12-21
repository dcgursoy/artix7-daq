// Proof of the rules: places the throwaway copper of rules\coupon.txt. The cases and what must happen stand in that file.
// Body for run_altium_script. Run it before parts are placed, after apply_rooms.pas and apply_rules.pas. Then
//   1. note the run id of the snapshot
//   2. reload the board, scripted copper is judged on old data before that
//   3. run the batch DRC and compare it with the cases
//   4. roll the board back, the coupon must never stay on it
// A net or pair the board does not have yet is made for the test and goes away with the rollback.
var
    Board, It, O, T : IDispatch;
    Rows, Fld, NetNames, PairNames : TStringList;
    NetObjs : TInterfaceList;
    Path, Dir : String;
    i, n, OX, OY : Integer;

function Num(Idx : Integer) : Integer;
begin
    Result := MM(ParseNum(Fld[Idx]));
end;

procedure Reg(Q : IDispatch);
begin
    Board.AddPCBObject(Q);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Q.I_ObjectAddress);
end;

function NetOf(Nm : String) : IDispatch;
var
    k : Integer;
begin
    k := NetNames.IndexOf(Nm);
    if k < 0 then
    begin
        Result := PCBServer.PCBObjectFactory(eNetObject, eNoDimension, eCreate_Default);
        Result.Name := Nm;
        Board.AddPCBObject(Result);
        NetNames.Add(Nm);
        NetObjs.Add(Result);
    end
    else Result := NetObjs.Items[k];
end;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Dir := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\tools\pcb\rules\';
Board := PCBServer.GetPCBBoardByPath(Path);
if (Board = nil) or (not FileExists(Dir + 'coupon.txt')) then
begin
    ResultText := 'open the board first';
    Exit;
end;
OX := Board.XOrigin;
OY := Board.YOrigin;
Rows := TStringList.Create;
Fld := TStringList.Create;
Fld.Delimiter := '|';
Fld.StrictDelimiter := True;
NetNames := TStringList.Create;
PairNames := TStringList.Create;
NetObjs := TInterfaceList.Create;
Rows.LoadFromFile(Dir + 'coupon.txt');
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eNetObject, eDifferentialPairObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if O.ObjectId = eNetObject then
    begin
        NetNames.Add(O.Name);
        NetObjs.Add(O);
    end;
    if O.ObjectId = eDifferentialPairObject then PairNames.Add(O.Name);
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
n := 0;
PCBServer.PreProcess;
for i := 0 to Rows.Count - 1 do
begin
    Fld.Clear;
    Fld.DelimitedText := Rows[i];
    if Fld[0] = 'T' then
    begin
        T := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
        T.X1 := OX + Num(3);
        T.Y1 := OY + Num(4);
        T.X2 := OX + Num(5);
        T.Y2 := OY + Num(6);
        T.Width := Num(7);
        T.Layer := eTopLayer;
        if Fld[2] = 'L3' then T.Layer := eMidLayer2;
        if Fld[2] = 'L6' then T.Layer := eBottomLayer;
        T.Net := NetOf(Fld[1]);
        Reg(T);
        n := n + 1;
    end;
    if Fld[0] = 'V' then
    begin
        T := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);
        T.X := OX + Num(2);
        T.Y := OY + Num(3);
        T.Size := Num(4);
        T.HoleSize := Num(5);
        T.LowLayer := eTopLayer;
        T.HighLayer := eBottomLayer;
        T.Net := NetOf(Fld[1]);
        Reg(T);
        n := n + 1;
    end;
    if Fld[0] = 'D' then
        if PairNames.IndexOf(Fld[1]) < 0 then
        begin
            T := PCBServer.PCBObjectFactory(eDifferentialPairObject, eNoDimension, eCreate_Default);
            T.Name := Fld[1];
            T.PositiveNet := NetOf(Fld[2]);
            T.NegativeNet := NetOf(Fld[3]);
            Reg(T);
        end;
end;
PCBServer.PostProcess;
SaveDoc(Path);
ResultText := IntToStr(n) + ' coupon objects placed. Reload, run the DRC, compare with coupon.txt, roll back';
Rows.Free;
Fld.Free;
NetNames.Free;
PairNames.Free;
NetObjs.Free;

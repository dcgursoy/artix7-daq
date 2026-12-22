// Puts the texts of silk.psv (place.py) on the board and saves it. Body for run_altium_script, timeout 300.
// Free texts on the two overlays all come from here, so they are taken away first and the script can run again.
var
    Board, It, O, C : IDispatch;
    Tx : IPCB_Text;
    R : TCoordRect;
    Rows, Fld, Names : TStringList;
    Comps, Old : TInterfaceList;
    Path, Bad : String;
    X0, Y0, i, k, nShow, nHide, nFree : Integer;

procedure Style(T : IDispatch);
begin
    T.UseTTFonts := False;
    T.FontID := 2;
    T.Size := MM(ParseNum(Fld[7]));
    T.Width := MM(ParseNum(Fld[8]));
    T.Rotation := ParseNum(Fld[6]);
end;

procedure Centre(T : IDispatch);
begin
    T.SetState_XSizeYSize;
    Tx := T;
    R := Tx.BoundingRectangle;
    T.MoveByXY(X0 + MM(ParseNum(Fld[4])) - (R.left + R.right) div 2, Y0 + MM(ParseNum(Fld[5])) - (R.bottom + R.top) div 2);
end;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
if Board = nil then
begin
    ResultText := 'open the board first';
    Exit;
end;
X0 := Board.XOrigin;
Y0 := Board.YOrigin;
Bad := '';
nShow := 0;
nHide := 0;
nFree := 0;
Rows := TStringList.Create;
Fld := TStringList.Create;
Names := TStringList.Create;
Comps := TInterfaceList.Create;
Old := TInterfaceList.Create;
Rows.LoadFromFile('C:\Users\Public\Documents\Altium\Artix7_DAQ\tools\pcb\silk\silk.psv');
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eComponentObject, eTextObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if O.ObjectId = eComponentObject then
    begin
        Names.Add(O.Name.Text);
        Comps.Add(O);
    end
    else if O.Component = nil then
        if (O.Layer = eTopOverlay) or (O.Layer = eBottomOverlay) then Old.Add(O);
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
SandboxLog('parts ' + IntToStr(Comps.Count) + ', old free texts ' + IntToStr(Old.Count));
PCBServer.PreProcess;
for i := 0 to Old.Count - 1 do
begin
    O := Old.Items[i];
    Board.RemovePCBObject(O);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
end;
for i := 1 to Rows.Count - 1 do
begin
    Fld.Clear;
    Fld.Delimiter := '|';
    Fld.StrictDelimiter := True;
    Fld.DelimitedText := Rows[i];
    if Fld.Count = 10 then
    begin
        if Fld[0] = 'des' then
        begin
            k := Names.IndexOf(Fld[1]);
            if k < 0 then Bad := Bad + ' ' + Fld[1]
            else
            begin
                C := Comps.Items[k];
                PCBServer.SendMessageToRobots(C.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
                C.NameOn := (Fld[9] = '1');
                C.CommentOn := False;
                PCBServer.SendMessageToRobots(C.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
                if Fld[9] = '1' then
                begin
                    C.NameAutoPosition := eAutoPos_Manual;
                    O := C.Name;
                    PCBServer.SendMessageToRobots(O.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
                    Style(O);
                    Centre(O);
                    PCBServer.SendMessageToRobots(O.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
                    nShow := nShow + 1;
                end
                else nHide := nHide + 1;
            end;
        end
        else
        begin
            O := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
            if Fld[3] = 'L1' then O.Layer := eTopOverlay
            else
            begin
                O.Layer := eBottomOverlay;
                O.MirrorFlag := True;
            end;
            O.XLocation := X0 + MM(ParseNum(Fld[4]));
            O.YLocation := Y0 + MM(ParseNum(Fld[5]));
            O.Text := Fld[1];
            Style(O);
            Board.AddPCBObject(O);
            PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
            PCBServer.SendMessageToRobots(O.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
            Centre(O);
            PCBServer.SendMessageToRobots(O.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
            nFree := nFree + 1;
        end;
    end;
end;
PCBServer.PostProcess;
SandboxLog('save');
SaveDoc(Path);
ResultText := 'shown ' + IntToStr(nShow) + ', hidden ' + IntToStr(nHide) + ', free texts ' + IntToStr(nFree);
if Bad <> '' then ResultText := ResultText + ' NOT FOUND' + Bad;
Rows.Free;
Fld.Free;
Names.Free;
Comps.Free;
Old.Free;

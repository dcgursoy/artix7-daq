// Adds parts and nets that the schematic got after the import, and gives pads their new nets. import_netlist.pas runs only on an empty board.
// Body for run_altium_script. Reads add_comps.txt, add_nets.txt and add_pins.txt from make_add.py. Top side only.
// How a part is made is explained in import_netlist.pas. Afterwards run the tables of rules (apply_rules.pas), reload the board and preview_eco.
var
    Board : IPCB_Board;
    Lib : IPCB_Library;
    LC, Comp, Pr, Cp, N, It, Cls : IDispatch;
    Comps, Pins, Keys, Vals, NetNames, Row, Miss, Refs, Names : TStringList;
    NetObjs, K : TInterfaceList;
    Path, LibPath, E, Sh : String;
    i, m, OX, OY, nC, nP, nM, nBad, q : Integer;
Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
LibPath := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbLib';
E := 'C:\Users\Public\altium_mcp\artix7\eco\';
Client.OpenDocument('PCBLIB', LibPath);
Lib := PCBServer.GetPCBLibraryByPath(LibPath);
Client.OpenDocument('PCB', Path);
Board := PCBServer.GetPCBBoardByPath(Path);
if (Board = nil) or (Lib = nil) then
begin
    ResultText := 'board or library not open';
    Exit;
end;
OX := Board.XOrigin;
OY := Board.YOrigin;
Comps := TStringList.Create;
Pins := TStringList.Create;
NetNames := TStringList.Create;
Keys := TStringList.Create;
Vals := TStringList.Create;
Miss := TStringList.Create;
Refs := TStringList.Create;
Names := TStringList.Create;
Row := TStringList.Create;
Row.Delimiter := '|';
Row.StrictDelimiter := True;
NetObjs := TInterfaceList.Create;
K := TInterfaceList.Create;
Comps.LoadFromFile(E + 'add_comps.txt');
Pins.LoadFromFile(E + 'add_pins.txt');
NetNames.LoadFromFile(E + 'add_nets.txt');
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eComponentObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
Pr := It.FirstPCBObject;
while SandboxTick(20) and (Pr <> nil) do
begin
    Refs.Add(Pr.Name.Text);
    Pr := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
for i := 0 to Comps.Count - 1 do
begin
    Row.DelimitedText := Comps[i];
    if Refs.IndexOf(Row[0]) >= 0 then
    begin
        ResultText := Row[0] + ' is on the board already, nothing done';
        Exit;
    end;
end;
SandboxLog('nets');
PCBServer.PreProcess;
for i := 0 to NetNames.Count - 1 do
begin
    N := PCBServer.PCBObjectFactory(eNetObject, eNoDimension, eCreate_Default);
    N.Name := NetNames[i];
    Board.AddPCBObject(N);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, N.I_ObjectAddress);
end;
for i := 0 to Pins.Count - 1 do
begin
    Row.DelimitedText := Pins[i];
    Keys.Add(Row[0] + '|' + Row[1]);
    Vals.Add(Row[2]);
end;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eNetObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
N := It.FirstPCBObject;
while SandboxTick(20) and (N <> nil) do
begin
    if Vals.IndexOf(N.Name) >= 0 then
    begin
        Names.Add(N.Name);
        NetObjs.Add(N);
    end;
    N := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
nBad := 0;
for i := 0 to Vals.Count - 1 do
    if Names.IndexOf(Vals[i]) < 0 then nBad := nBad + 1;
if nBad > 0 then
begin
    Keys.Clear;
    Comps.Clear;
end;
SandboxLog('pads of parts on the board');
K.Clear;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(ePadObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
Pr := It.FirstPCBObject;
while SandboxTick(20) and (Pr <> nil) do
begin
    if Pr.InComponent then
        if Keys.IndexOf(Pr.Component.Name.Text + '|' + Pr.Name) >= 0 then K.Add(Pr);
    Pr := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
nM := K.Count;
for m := 0 to K.Count - 1 do
begin
    Pr := K.Items[m];
    q := Keys.IndexOf(Pr.Component.Name.Text + '|' + Pr.Name);
    PCBServer.SendMessageToRobots(Pr.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
    N := NetObjs.Items[Names.IndexOf(Vals[q])];
    Pr.Net := N;
    PCBServer.SendMessageToRobots(Pr.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
end;
nC := 0;
nP := 0;
for i := 0 to Comps.Count - 1 do
begin
    Row.DelimitedText := Comps[i];
    SandboxLog('part ' + Row[0]);
    LC := Lib.GetComponentByName(Row[2]);
    if LC = nil then
    begin
        Miss.Add(Row[0] + ' ' + Row[2]);
    end
    else
    begin
        Comp := PCBServer.PCBObjectFactory(eComponentObject, eNoDimension, eCreate_Default);
        Comp.Pattern := Row[2];
        Comp.x := LC.x;
        Comp.y := LC.y;
        K.Clear;
        It := LC.GroupIterator_Create;
        Pr := It.FirstPCBObject;
        while SandboxTick(20) and (Pr <> nil) do
        begin
            K.Add(Pr);
            Pr := It.NextPCBObject;
        end;
        LC.GroupIterator_Destroy(It);
        for m := 0 to K.Count - 1 do
        begin
            Pr := K.Items[m];
            Cp := Pr.Replicate;
            Cp.UniqueId := GetWorkspace.DM_GenerateUniqueID;
            Board.AddPCBObject(Cp);
            Comp.AddPCBObject(Cp);
            if Cp.ObjectId = ePadObject then
            begin
                q := Keys.IndexOf(Row[0] + '|' + Cp.Name);
                if q >= 0 then
                begin
                    N := NetObjs.Items[Names.IndexOf(Vals[q])];
                    Cp.Net := N;
                    N.AddPCBObject(Cp);
                    nP := nP + 1;
                end;
            end;
        end;
        Comp.x := OX + MM(ParseNum(Row[4]));
        Comp.y := OY + MM(ParseNum(Row[5]));
        Comp.Height := LC.Height;
        Board.AddPCBObject(Comp);
        Comp.Name.Text := Row[0];
        Comp.Comment.Text := Row[3];
        Comp.SourceDesignator := Row[0];
        Comp.SourceUniqueId := Row[1];
        Comp.SourceHierarchicalPath := Row[8];
        Comp.SourceFootprintLibrary := 'Artix7_DAQ.PcbLib';
        Comp.SourceComponentLibrary := 'Artix7_DAQ.SchLib';
        Comp.SourceLibReference := Row[9];
        Comp.SourceDescription := Row[10];
        Comp.FootprintDescription := LC.Description;
        Comp.Rotation := ParseNum(Row[6]);
        Comp.CommentOn := False;
        PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Comp.I_ObjectAddress);
        nC := nC + 1;
    end;
end;
SandboxLog('sheet classes');
K.Clear;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eClassObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
Cls := It.FirstPCBObject;
while SandboxTick(20) and (Cls <> nil) do
begin
    if Cls.MemberKind = eClassMemberKind_Component then K.Add(Cls);
    Cls := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
q := 0;
for i := 0 to Comps.Count - 1 do
begin
    Row.DelimitedText := Comps[i];
    Sh := Copy(Row[8], Pos('\', Row[8]) + 1, 100);
    for m := 0 to K.Count - 1 do
    begin
        Cls := K.Items[m];
        if (Cls.Name = Sh) and (not Cls.SuperClass) then
        begin
            Cls.AddMemberByName(Row[0]);
            q := q + 1;
        end;
    end;
end;
PCBServer.PostProcess;
SandboxLog('save');
if nBad = 0 then SaveDoc(Path);
ResultText := IntToStr(nBad) + ' pads without their net (then nothing is saved), ' + IntToStr(NetNames.Count) + ' nets, ' + IntToStr(nM) + ' pads moved to another net, ' + IntToStr(nC) + ' parts with ' + IntToStr(nP) + ' pads, ' + IntToStr(q) + ' class entries, missing ' + IntToStr(Miss.Count) + ' ' + Miss.CommaText;

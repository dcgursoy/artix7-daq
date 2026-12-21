// Stage 7.3 by script: parts and nets of the schematic onto the board, in place of Design > Import Changes.
// Body for run_altium_script. Reads imp_comps.txt, imp_nets.txt and imp_pins.txt from make_import.py.
// LoadCompFromLibrary returns an unusable object in this Altium version, so each footprint is copied primitive by
// primitive from the open PcbLib. The source fields are the ones Altium's own import writes, so preview_eco and
// Import Changes see the parts as linked. The footprint shown in the library editor is held at the library origin and
// the others at 0, so the new part first takes the library part's own position. Every primitive gets its own unique ID.
// Bottom parts are placed on top and flipped afterwards with the place_components tool.
// Runs only on a board without parts. Afterwards reload the board, run dump_pads.pas and check_import.py, and preview_eco.
var
    Board : IPCB_Board;
    Lib : IPCB_Library;
    LC, Comp, Pr, Cp, N, It, Cls : IDispatch;
    Comps, Pins, Keys, Vals, NetNames, Row, Miss, Sheets : TStringList;
    NetObjs, K : TInterfaceList;
    D : IServerDocument;
    Path, LibPath, E, Sh : String;
    i, m, OX, OY, nC, nP, nNo, q : Integer;
Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
LibPath := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbLib';
E := 'C:\Users\Public\altium_mcp\artix7\eco\';
D := Client.GetDocumentByPath(E + 'pilot3.PcbDoc');
if D <> nil then
begin
    D.SetModified(False);
    Client.CloseDocument(D);
end;
Client.OpenDocument('PCBLIB', LibPath);
Lib := PCBServer.GetPCBLibraryByPath(LibPath);
D := Client.OpenDocument('PCB', Path);
Board := PCBServer.GetPCBBoardByPath(Path);
if (Board = nil) or (Lib = nil) then
begin
    ResultText := 'board or library not open';
    Exit;
end;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eComponentObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
Pr := It.FirstPCBObject;
Board.BoardIterator_Destroy(It);
if Pr <> nil then
begin
    ResultText := 'the board already has parts, nothing done';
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
Sheets := TStringList.Create;
Row := TStringList.Create;
Row.Delimiter := '|';
Row.StrictDelimiter := True;
NetObjs := TInterfaceList.Create;
K := TInterfaceList.Create;
Comps.LoadFromFile(E + 'imp_comps.txt');
Pins.LoadFromFile(E + 'imp_pins.txt');
NetNames.LoadFromFile(E + 'imp_nets.txt');
SandboxLog('nets');
PCBServer.PreProcess;
for i := 0 to NetNames.Count - 1 do
begin
    N := PCBServer.PCBObjectFactory(eNetObject, eNoDimension, eCreate_Default);
    N.Name := NetNames[i];
    Board.AddPCBObject(N);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, N.I_ObjectAddress);
    NetObjs.Add(N);
end;
for i := 0 to Pins.Count - 1 do
begin
    Row.DelimitedText := Pins[i];
    Keys.Add(Row[0] + '|' + Row[1]);
    Vals.Add(Row[2]);
end;
nC := 0;
nP := 0;
nNo := 0;
for i := 0 to Comps.Count - 1 do
begin
    Row.DelimitedText := Comps[i];
    if i mod 50 = 0 then SandboxLog('part ' + IntToStr(i) + ' ' + Row[0]);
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
                    N := NetObjs.Items[NetNames.IndexOf(Vals[q])];
                    Cp.Net := N;
                    N.AddPCBObject(Cp);
                    nP := nP + 1;
                end
                else nNo := nNo + 1;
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
for i := 0 to Comps.Count - 1 do
begin
    Row.DelimitedText := Comps[i];
    Sh := Copy(Row[8], Pos('\', Row[8]) + 1, 100);
    q := Sheets.IndexOf(Sh);
    if q < 0 then Sheets.Add(Sh);
end;
for m := 0 to Sheets.Count - 1 do
begin
    Cls := PCBServer.PCBClassFactoryByClassMember(eClassMemberKind_Component);
    Cls.SuperClass := False;
    Cls.Name := Sheets[m];
    for i := 0 to Comps.Count - 1 do
    begin
        Row.DelimitedText := Comps[i];
        if Copy(Row[8], Pos('\', Row[8]) + 1, 100) = Sheets[m] then Cls.AddMemberByName(Row[0]);
    end;
    Board.AddPCBObject(Cls);
end;
PCBServer.PostProcess;
SandboxLog('save');
SaveDoc(Path);
ResultText := IntToStr(NetObjs.Count) + ' nets, ' + IntToStr(nC) + ' parts, ' + IntToStr(nP) + ' pads on a net, ' + IntToStr(nNo) + ' pads without, ' + IntToStr(Sheets.Count) + ' sheet classes, missing ' + IntToStr(Miss.Count) + ' ' + Miss.CommaText;

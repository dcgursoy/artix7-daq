// Draws all copper of the board from the copper files. Body for run_altium_script, timeout_seconds 600.
// Run combine.py first, it checks the files and writes copper_all.txt, sorted as moves, tracks, arcs, vias, cutouts, pours.
// Removes every loose track, arc, via, polygon and pour cutout on the copper layers, then draws the files. Parts, pads,
// keep outs, rules, silkscreen and the board shape stay. Pours are poured last, in the order of their priority.
// Afterwards reload the board, run dump_board.pas and combine.py --check.
var
    Board, It, O, T, Cmp : IDispatch;
    Seg : TPolySegment;
    Pol : IPCB_Polygon;
    Rgn : IPCB_Region;
    Rows, Fld, Pts, XY, NetNames, PartNames : TStringList;
    NetObjs, PartObjs, Victims, Pours : TInterfaceList;
    Path, Bad : String;
    i, j, k, OX, OY, nGone, nMove, nT, nA, nV, nC, nP : Integer;

function Num(Idx : Integer) : Integer;
begin
    Result := MM(ParseNum(Fld[Idx]));
end;

function LayerNo(S : String) : Integer;
begin
    Result := eTopLayer;
    if S = 'L2' then Result := eMidLayer1;
    if S = 'L3' then Result := eMidLayer2;
    if S = 'L4' then Result := eMidLayer3;
    if S = 'L5' then Result := eMidLayer4;
    if S = 'L6' then Result := eBottomLayer;
end;

function OnCopper(Q : IDispatch) : Boolean;
begin
    Result := (Q.Layer = eTopLayer) or (Q.Layer = eMidLayer1) or (Q.Layer = eMidLayer2) or (Q.Layer = eMidLayer3) or (Q.Layer = eMidLayer4) or (Q.Layer = eBottomLayer);
end;

procedure Reg(Q : IDispatch);
begin
    Board.AddPCBObject(Q);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Q.I_ObjectAddress);
end;

function NetOf(Nm : String) : IDispatch;
var
    a : Integer;
begin
    Result := nil;
    a := NetNames.IndexOf(Nm);
    if a >= 0 then Result := NetObjs.Items[a]
    else Bad := Bad + 'net ' + Nm + #13#10;
end;

// corners of field 14 into Pts
procedure Corners(S : String);
begin
    Pts.Clear;
    Pts.Delimiter := ';';
    Pts.StrictDelimiter := True;
    Pts.DelimitedText := S;
    while (Pts.Count > 0) and (Pts[Pts.Count - 1] = '') do Pts.Delete(Pts.Count - 1);
end;

procedure SplitXY(S : String);
begin
    XY.Clear;
    XY.Delimiter := ',';
    XY.StrictDelimiter := True;
    XY.DelimitedText := S;
end;

procedure AddTrack(Q : Integer);
begin
    T := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    T.X1 := OX + Num(5);
    T.Y1 := OY + Num(6);
    T.X2 := OX + Num(7);
    T.Y2 := OY + Num(8);
    T.Width := Num(9);
    T.Layer := LayerNo(Fld[1]);
    T.Net := NetOf(Fld[2]);
    Reg(T);
    nT := nT + 1;
end;

procedure AddArc(Q : Integer);
begin
    T := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    T.XCenter := OX + Num(5);
    T.YCenter := OY + Num(6);
    T.Radius := Num(10);
    T.StartAngle := ParseNum(Fld[7]);
    T.EndAngle := ParseNum(Fld[8]);
    T.LineWidth := Num(9);
    T.Layer := LayerNo(Fld[1]);
    T.Net := NetOf(Fld[2]);
    Reg(T);
    nA := nA + 1;
end;

procedure AddVia(Q : Integer);
begin
    T := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);
    T.X := OX + Num(5);
    T.Y := OY + Num(6);
    T.Size := Num(9);
    T.HoleSize := Num(12);
    T.LowLayer := eTopLayer;
    T.HighLayer := eBottomLayer;
    T.Net := NetOf(Fld[2]);
    Reg(T);
    nV := nV + 1;
end;

procedure AddCutout(Q : Integer);
var
    Ct : IDispatch;
begin
    Corners(Fld[14]);
    Ct := PCBServer.PCBContourFactory;
    for j := 0 to Pts.Count - 1 do
    begin
        SplitXY(Pts[j]);
        Ct.AddPoint(OX + MM(ParseNum(XY[0])), OY + MM(ParseNum(XY[1])));
    end;
    Rgn := PCBServer.PCBObjectFactory(eRegionObject, eNoDimension, eCreate_Default);
    Rgn.SetOutlineContour(Ct);
    Rgn.Layer := LayerNo(Fld[1]);
    Rgn.Kind := eRegionKind_Cutout;
    Reg(Rgn);
    nC := nC + 1;
end;

procedure AddPour(Q : Integer);
begin
    Corners(Fld[14]);
    Pol := PCBServer.PCBObjectFactory(ePolyObject, eNoDimension, eCreate_Default);
    Pol.Layer := LayerNo(Fld[1]);
    Pol.PolyHatchStyle := ePolySolid;
    Pol.PointCount := Pts.Count;
    Seg := TPolySegment;
    Seg.Kind := ePolySegmentLine;
    for j := 0 to Pts.Count - 1 do
    begin
        SplitXY(Pts[j]);
        Seg.vx := OX + MM(ParseNum(XY[0]));
        Seg.vy := OY + MM(ParseNum(XY[1]));
        Pol.Segments[j] := Seg;
    end;
    Pol.Net := NetOf(Fld[2]);
    Pol.PourOver := ePolygonPourOver_SameNet;
    Pol.RemoveDead := True;
    Pol.RemoveIslandsByArea := True;
    Pol.IslandAreaThreshold := 1.0 * MM(1) * MM(0.5);
    Pol.RemoveNarrowNecks := True;
    Pol.NeckWidthThreshold := MM(0.15);
    Pol.ArcApproximation := MM(0.01);
    Pol.Name := Fld[4];
    Reg(Pol);
    Pours.Add(Pol);
    nP := nP + 1;
end;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
if (Board = nil) or (not FileExists('C:\Users\Public\altium_mcp\artix7\copper_all.txt')) then
begin
    ResultText := 'open the board and run combine.py first';
    Exit;
end;
OX := Board.XOrigin;
OY := Board.YOrigin;
Bad := '';
nMove := 0;
nT := 0;
nA := 0;
nV := 0;
nC := 0;
nP := 0;
Rows := TStringList.Create;
Fld := TStringList.Create;
Fld.Delimiter := '|';
Fld.StrictDelimiter := True;
Pts := TStringList.Create;
XY := TStringList.Create;
NetNames := TStringList.Create;
PartNames := TStringList.Create;
NetObjs := TInterfaceList.Create;
PartObjs := TInterfaceList.Create;
Victims := TInterfaceList.Create;
Pours := TInterfaceList.Create;
Rows.LoadFromFile('C:\Users\Public\altium_mcp\artix7\copper_all.txt');

It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eNetObject, eComponentObject, eTrackObject, eArcObject, eViaObject, ePolyObject, eRegionObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if O.ObjectId = eNetObject then
    begin
        NetNames.Add(O.Name);
        NetObjs.Add(O);
    end
    else if O.ObjectId = eComponentObject then
    begin
        PartNames.Add(O.Name.Text);
        PartObjs.Add(O);
    end
    else if O.ObjectId = ePolyObject then Victims.Add(O)
    else if O.Component = nil then
    begin
        if O.ObjectId = eViaObject then Victims.Add(O)
        else if (O.ObjectId = eRegionObject) and OnCopper(O) then
        begin
            if (not O.InPolygon) and (not O.IsKeepout) then Victims.Add(O);
        end
        else if OnCopper(O) then
            if (not O.InPolygon) and (not O.IsKeepout) then Victims.Add(O);
    end;
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
nGone := Victims.Count;
SandboxLog('remove ' + IntToStr(nGone));

PCBServer.PreProcess;
for i := 0 to nGone - 1 do
begin
    O := Victims.Items[i];
    Board.RemovePCBObject(O);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
end;
SandboxLog('draw ' + IntToStr(Rows.Count));
for i := 0 to Rows.Count - 1 do
begin
    if Rows[i] <> '' then
    begin
        Fld.Clear;
        Fld.DelimitedText := Rows[i];
        if Fld[0] = 'move' then
        begin
            k := PartNames.IndexOf(Fld[3]);
            if k >= 0 then
            begin
                Cmp := PartObjs.Items[k];
                PCBServer.SendMessageToRobots(Cmp.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
                Cmp.Rotation := ParseNum(Fld[11]);
                Cmp.X := OX + Num(5);
                Cmp.Y := OY + Num(6);
                PCBServer.SendMessageToRobots(Cmp.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
                nMove := nMove + 1;
            end
            else Bad := Bad + 'part ' + Fld[3] + #13#10;
        end;
        if Fld[0] = 'track' then AddTrack(0);
        if Fld[0] = 'arc' then AddArc(0);
        if Fld[0] = 'via' then AddVia(0);
        if Fld[0] = 'cutout' then AddCutout(0);
        if Fld[0] = 'poly' then AddPour(0);
    end;
end;
for i := 0 to Pours.Count - 1 do
begin
    Pol := Pours.Items[i];
    SandboxLog('pour ' + Pol.Name);
    Pol.PourIndex := i + 1;
    Pol.Rebuild;
end;
PCBServer.PostProcess;
SandboxLog('save');
if Bad = '' then SaveDoc(Path);
ResultText := 'removed ' + IntToStr(nGone) + ', parts moved ' + IntToStr(nMove) + ', tracks ' + IntToStr(nT) + ', arcs ' + IntToStr(nA) + ', vias ' + IntToStr(nV) + ', cutouts ' + IntToStr(nC) + ', pours ' + IntToStr(nP);
if Bad <> '' then ResultText := ResultText + #13#10 + 'PROBLEMS, not saved' + #13#10 + Bad;
Rows.Free;
Fld.Free;
Pts.Free;
XY.Free;
NetNames.Free;
PartNames.Free;
NetObjs.Free;
PartObjs.Free;
Victims.Free;
Pours.Free;

// Whole board dump for the tools in this folder. Body for run_altium_script. It reads Artix7_DAQ.PcbDoc and changes nothing.
// Taken from the GaN project's m7_route/dump_board.pas, with the poured copper, the nets and the stack added.
// Repour the polygons before the dump, because the planes tool measures the copper that was really poured.
//
// FORMAT, format 2. Text, one object per line, 15 fields split by '|'. Lengths in mm from the board origin, angles in degrees.
//   kind|layer|net|owner|name|x1|y1|x2|y2|w|h|rot|hole|shape|extra
// Copper layers are L1 to L6, a through hole pad has ALL, every other layer keeps Altium's name.
//   info     name = format or board, extra = value
//   stack    layer, name = its name, w = copper, h = dielectric below it, extra = dielectric constant
//   outline  extra = outline, see below
//   net      net
//   comp     layer = side, owner = designator, name = footprint, x1 y1 = origin, rot
//   pad      layer, net, owner = designator, name = pad, x1 y1, w h = size, rot, hole, shape = Altium's TShape (1 round, 2 rectangle,
//            3 octagon, 9 rounded rectangle), extra = bottom w;bottom h;middle w;middle h;plated (1 or 0);hole type;slot length;slot angle
//   via      layer = first-last, net, x1 y1, w = pad, hole
//   track    layer, net, owner, x1 y1 x2 y2, w.  name = pour when a hatched polygon made it
//   arc      layer, net, owner, x1 y1 = centre, x2 = start angle, y2 = end angle, w = width, h = radius.  name as for track
//   fill     layer, net, owner, x1 y1 x2 y2, rot
//   region   layer, net, owner, name = id, shape = Altium's region kind (0 copper, 1 polygon cutout, 3 board), hole = 1 for a keep out
//   poly     layer, net, name = polygon name, shape = 1 when it is poured, extra = outline as drawn
//   pour     one poured piece of the polygon above it.  layer, net, owner = polygon name, name = id
//   contour  layer, net, name = id of its region or pour, shape = s (copper) or h (hole), extra = x,y;x,y;...
//   end      name = number of rows before it.  A dump without this row is not complete, and the tools refuse it
// An outline is a list of vx,vy,kind,cx,cy,radius,angle1,angle2; where kind 1 is an arc to the next point.
var
    Board : IPCB_Board;
    It : IPCB_BoardIterator;
    GI : IPCB_GroupIterator;
    Obj, LS, LO : IDispatch;
    Prim : IPCB_Primitive;
    Rgn : IPCB_Region;
    Pol : IPCB_Polygon;
    Seg : TPolySegment;
    Polys : TInterfaceList;
    X0, Y0, i, k, RegId, NPour : Integer;
    NetS, Own, Pts, Flag, BoardPath, DumpPath : String;

function PM(V : Integer) : String;
begin
    Result := FmtMM(V, 5);
end;

function LayName(L : Integer) : String;
begin
    if L = eTopLayer then Result := 'L1'
    else if L = eMidLayer1 then Result := 'L2'
    else if L = eMidLayer2 then Result := 'L3'
    else if L = eMidLayer3 then Result := 'L4'
    else if L = eMidLayer4 then Result := 'L5'
    else if L = eBottomLayer then Result := 'L6'
    else if L = eMultiLayer then Result := 'ALL'
    else Result := Layer2String(L);
end;

function SegText(Sg : TPolySegment) : String;
begin
    if Sg.Kind = ePolySegmentArc then
        Result := PM(Sg.vx - X0) + ',' + PM(Sg.vy - Y0) + ',1,' + PM(Sg.cx - X0) + ',' + PM(Sg.cy - Y0) + ',' + PM(Sg.Radius) + ',' + FmtNum(Sg.Angle1, 3) + ',' + FmtNum(Sg.Angle2, 3) + ';'
    else
        Result := PM(Sg.vx - X0) + ',' + PM(Sg.vy - Y0) + ',0,0,0,0,0,0;';
end;

procedure AddContours(Rg : IPCB_Region; LayS : String; NetN : String; IdS : String);
var
    GP, Ct : IDispatch;
    a, b : Integer;
    HS, Txt : String;
begin
    GP := Rg.GeometricPolygon;
    for a := 0 to GP.Count - 1 do
    begin
        if GP.IsHole(a) then HS := 'h' else HS := 's';
        Ct := GP.Contour(a);
        Txt := '';
        for b := 0 to Ct.Count - 1 do
            Txt := Txt + PM(Ct.x(b) - X0) + ',' + PM(Ct.y(b) - Y0) + ';';
        List1.Add('contour|' + LayS + '|' + NetN + '||' + IdS + '|||||||||' + HS + '|' + Txt);
    end;
end;

BoardPath := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
DumpPath := 'C:\Users\Public\altium_mcp\artix7\board.psv';
Board := PCBServer.GetPCBBoardByPath(BoardPath);
if Board = nil then
begin
    ResultText := 'the board is not open in Altium';
    Exit;
end;
X0 := Board.XOrigin;
Y0 := Board.YOrigin;
RegId := 0;
NPour := 0;
List1.Clear;
List1.Add('kind|layer|net|owner|name|x1|y1|x2|y2|w|h|rot|hole|shape|extra');
List1.Add('info||||format||||||||||2');
List1.Add('info||||board||||||||||' + BoardPath);
SandboxLog('stack');
LS := Board.LayerStack_V7;
LO := LS.FirstLayer;
i := 1;
while (LO <> nil) and (i < 40) do
begin
    List1.Add('stack|L' + IntToStr(i) + '|||' + LO.Name + '|||||' + PM(LO.CopperThickness) + '|' + PM(LO.Dielectric.DielectricHeight) + '||||' + FmtNum(LO.Dielectric.DielectricConstant, 3));
    LO := LS.NextLayer(LO);
    i := i + 1;
end;
Pts := '';
for i := 0 to Board.BoardOutline.PointCount - 1 do
begin
    Seg := Board.BoardOutline.Segments[i];
    Pts := Pts + SegText(Seg);
end;
List1.Add('outline||||||||||||||' + Pts);
SandboxLog('nets');
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eNetObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
Obj := It.FirstPCBObject;
while Obj <> nil do
begin
    List1.Add('net||' + Obj.Name + '||||||||||||');
    Obj := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
SandboxLog('objects');
Polys := TInterfaceList.Create;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eTrackObject, eArcObject, eViaObject, ePadObject, eComponentObject, eRegionObject, ePolyObject, eFillObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
Obj := It.FirstPCBObject;
while Obj <> nil do
begin
    NetS := '';
    Own := '';
    if Obj.ObjectId <> eComponentObject then
    begin
        if Obj.Net <> nil then NetS := Obj.Net.Name;
        if Obj.ObjectId <> ePolyObject then
            if Obj.Component <> nil then Own := Obj.Component.Name.Text;
    end;
    if Obj.ObjectId = eTrackObject then
    begin
        if not Obj.InPolygon then
            List1.Add('track|' + LayName(Obj.Layer) + '|' + NetS + '|' + Own + '||' + PM(Obj.X1 - X0) + '|' + PM(Obj.Y1 - Y0) + '|' + PM(Obj.X2 - X0) + '|' + PM(Obj.Y2 - Y0) + '|' + PM(Obj.Width) + '|||||');
    end
    else if Obj.ObjectId = eArcObject then
    begin
        if not Obj.InPolygon then
            List1.Add('arc|' + LayName(Obj.Layer) + '|' + NetS + '|' + Own + '||' + PM(Obj.XCenter - X0) + '|' + PM(Obj.YCenter - Y0) + '|' + FmtNum(Obj.StartAngle, 4) + '|' + FmtNum(Obj.EndAngle, 4) + '|' + PM(Obj.LineWidth) + '|' + PM(Obj.Radius) + '||||');
    end
    else if Obj.ObjectId = eViaObject then
        List1.Add('via|' + LayName(Obj.LowLayer) + '-' + LayName(Obj.HighLayer) + '|' + NetS + '|||' + PM(Obj.X - X0) + '|' + PM(Obj.Y - Y0) + '|||' + PM(Obj.Size) + '|||' + PM(Obj.HoleSize) + '||')
    else if Obj.ObjectId = ePadObject then
    begin
        Pts := PM(Obj.BotXSize) + ';' + PM(Obj.BotYSize) + ';' + PM(Obj.MidXSize) + ';' + PM(Obj.MidYSize) + ';';
        if Obj.HoleSize > 0 then
        begin
            if Obj.Plated then Pts := Pts + '1;' else Pts := Pts + '0;';
            Pts := Pts + IntToStr(Obj.HoleType) + ';' + PM(Obj.HoleWidth) + ';' + FmtNum(Obj.HoleRotation, 3);
        end;
        List1.Add('pad|' + LayName(Obj.Layer) + '|' + NetS + '|' + Own + '|' + Obj.Name + '|' + PM(Obj.X - X0) + '|' + PM(Obj.Y - Y0) + '|||' + PM(Obj.TopXSize) + '|' + PM(Obj.TopYSize) + '|' + FmtNum(Obj.Rotation, 3) + '|' + PM(Obj.HoleSize) + '|' + IntToStr(Obj.TopShape) + '|' + Pts);
    end
    else if Obj.ObjectId = eComponentObject then
        List1.Add('comp|' + LayName(Obj.Layer) + '||' + Obj.Name.Text + '|' + Obj.Pattern + '|' + PM(Obj.X - X0) + '|' + PM(Obj.Y - Y0) + '|||||' + FmtNum(Obj.Rotation, 3) + '|||')
    else if Obj.ObjectId = eFillObject then
        List1.Add('fill|' + LayName(Obj.Layer) + '|' + NetS + '|' + Own + '||' + PM(Obj.X1Location - X0) + '|' + PM(Obj.Y1Location - Y0) + '|' + PM(Obj.X2Location - X0) + '|' + PM(Obj.Y2Location - Y0) + '|||' + FmtNum(Obj.Rotation, 3) + '|||')
    else if Obj.ObjectId = eRegionObject then
    begin
        if not Obj.InPolygon then
        begin
            RegId := RegId + 1;
            Rgn := Obj;
            if Rgn.IsKeepout then Flag := '1' else Flag := '0';
            List1.Add('region|' + LayName(Rgn.Layer) + '|' + NetS + '|' + Own + '|' + IntToStr(RegId) + '||||||||' + Flag + '|' + IntToStr(Rgn.Kind) + '|');
            AddContours(Rgn, LayName(Rgn.Layer), NetS, IntToStr(RegId));
        end;
    end
    else if Obj.ObjectId = ePolyObject then
        Polys.Add(Obj);
    Obj := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
// The copper of a pour carries no net of its own, and its layer can read wrong, so both come from the polygon.
SandboxLog('polygons ' + IntToStr(Polys.Count));
for k := 0 to Polys.Count - 1 do
begin
    Pol := Polys.Items[k];
    NetS := '';
    if Pol.Net <> nil then NetS := Pol.Net.Name;
    Own := LayName(Pol.Layer);
    if Pol.Poured then Flag := '1' else Flag := '0';
    Pts := '';
    for i := 0 to Pol.PointCount - 1 do
    begin
        Seg := Pol.Segments[i];
        Pts := Pts + SegText(Seg);
    end;
    List1.Add('poly|' + Own + '|' + NetS + '||' + Pol.Name + '|||||||||' + Flag + '|' + Pts);
    GI := Pol.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eRegionObject, eTrackObject, eArcObject));
    Prim := GI.FirstPCBObject;
    while Prim <> nil do
    begin
        if Prim.ObjectId = eRegionObject then
        begin
            RegId := RegId + 1;
            NPour := NPour + 1;
            Rgn := Prim;
            List1.Add('pour|' + Own + '|' + NetS + '|' + Pol.Name + '|' + IntToStr(RegId) + '||||||||||');
            AddContours(Rgn, Own, NetS, IntToStr(RegId));
        end
        else
        begin
            Obj := Prim;
            if Prim.ObjectId = eTrackObject then
                List1.Add('track|' + Own + '|' + NetS + '||pour|' + PM(Obj.X1 - X0) + '|' + PM(Obj.Y1 - Y0) + '|' + PM(Obj.X2 - X0) + '|' + PM(Obj.Y2 - Y0) + '|' + PM(Obj.Width) + '|||||')
            else
                List1.Add('arc|' + Own + '|' + NetS + '||pour|' + PM(Obj.XCenter - X0) + '|' + PM(Obj.YCenter - Y0) + '|' + FmtNum(Obj.StartAngle, 4) + '|' + FmtNum(Obj.EndAngle, 4) + '|' + PM(Obj.LineWidth) + '|' + PM(Obj.Radius) + '||||');
        end;
        Prim := GI.NextPCBObject;
    end;
    Pol.GroupIterator_Destroy(GI);
end;
SandboxLog('save');
ResultText := IntToStr(List1.Count) + ' rows, ' + IntToStr(Polys.Count) + ' polygons, ' + IntToStr(NPour) + ' poured pieces';
if SandboxTick(0) then
    List1.Add('end||||' + IntToStr(List1.Count) + '||||||||||')
else
    ResultText := 'NOT COMPLETE, the loop guard cut the dump short. ' + ResultText;
Polys.Free;
List1.SaveToFile(DumpPath);

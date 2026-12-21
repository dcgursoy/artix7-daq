// Stage 7.1: board origin, 100 x 100 mm outline with 3 mm corners, and the layer stack region the DRC measures against.
// Body for run_altium_script. Reload the board afterwards, Altium shows the old outline until then.
var
    Board, BO, It, O, Reg, C : IDispatch;
    Seg : TPolySegment;
    Path : String;
    i, k, n, CX, CY, X0, Y0, W, H, R : Integer;
    A : Double;
Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
Board.LayerStack_V7.DielectricTop.DielectricHeight := MM(0.0254);
Board.LayerStack_V7.DielectricBottom.DielectricHeight := MM(0.0254);
SandboxLog('origin');
X0 := MM(50);
Y0 := MM(50);
Board.XOrigin := X0;
Board.YOrigin := Y0;
W := MM(100);
H := MM(100);
R := MM(3);
Reg := nil;
n := 0;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eRegionObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while SandboxTick(20) and (O <> nil) do
begin
    if (O.Kind = 3) and (O.Layer = eMultiLayer) then
    begin
        Reg := O;
        n := n + 1;
    end;
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
if n <> 1 then
begin
    ResultText := 'expected one layer-stack region, found ' + IntToStr(n);
    Exit;
end;
SandboxLog('contour');
C := PCBServer.PCBContourFactory;
for k := 0 to 3 do
begin
    if (k = 0) or (k = 3) then CX := X0 + W - R else CX := X0 + R;
    if (k = 0) or (k = 1) then CY := Y0 + H - R else CY := Y0 + R;
    for i := 0 to 30 do
    begin
        A := (k * 90 + i * 3) * Pi / 180;
        C.AddPoint(CX + Round(R * Cos(A)), CY + Round(R * Sin(A)));
    end;
end;
PCBServer.PreProcess;
SandboxLog('outline');
BO := Board.BoardOutline;
Seg := BO.Segments[0];
BO.PointCount := 8;
for k := 0 to 3 do
begin
    if (k = 0) or (k = 3) then CX := X0 + W - R else CX := X0 + R;
    if (k = 0) or (k = 1) then CY := Y0 + H - R else CY := Y0 + R;
    Seg.Kind := ePolySegmentArc;
    Seg.cx := CX;
    Seg.cy := CY;
    Seg.Radius := R;
    Seg.Angle1 := k * 90;
    Seg.Angle2 := k * 90 + 90;
    Seg.vx := CX + Round(R * Cos(k * Pi / 2));
    Seg.vy := CY + Round(R * Sin(k * Pi / 2));
    BO.Segments[k * 2] := Seg;
    Seg.Kind := ePolySegmentLine;
    Seg.vx := CX + Round(R * Cos((k + 1) * Pi / 2));
    Seg.vy := CY + Round(R * Sin((k + 1) * Pi / 2));
    BO.Segments[k * 2 + 1] := Seg;
end;
BO.Invalidate;
BO.Rebuild;
BO.Validate;
PCBServer.SendMessageToRobots(Reg.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
Reg.SetOutlineContour(C);
PCBServer.SendMessageToRobots(Reg.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
PCBServer.PostProcess;
SandboxLog('save');
SaveDoc(Path);
ResultText := 'origin ' + FmtMM(Board.XOrigin, 2) + ',' + FmtMM(Board.YOrigin, 2) + ' outline points ' + IntToStr(BO.PointCount) + ' region points ' + IntToStr(Reg.MainContour.Count);
for k := 0 to 7 do
    ResultText := ResultText + ' (' + FmtMM(BO.Segments[k].vx - X0, 2) + ',' + FmtMM(BO.Segments[k].vy - Y0, 2) + ')';

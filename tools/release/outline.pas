// Draws the board outline on Mechanical 1 as a 0.1 mm line, so the Gerber set has an outline file.
// It copies the board shape. Lines that are already on Mechanical 1 are left alone and stop the script.
var
    Board, It, O : IDispatch;
    Seg, Nxt : TPolySegment;
    Path : String;
    i, n, nOld, nLine, nArc : Integer;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
if Board = nil then
begin
    ResultText := 'open the board first';
    Exit;
end;
nOld := 0;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eTrackObject, eArcObject));
It.AddFilter_LayerSet(MkSet(eMechanical1));
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    nOld := nOld + 1;
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
if nOld > 0 then
begin
    ResultText := 'Mechanical 1 already holds ' + IntToStr(nOld) + ' lines, nothing drawn';
    Exit;
end;
nLine := 0;
nArc := 0;
n := Board.BoardOutline.PointCount;
PCBServer.PreProcess;
for i := 0 to n - 1 do
begin
    Seg := Board.BoardOutline.Segments[i];
    if Seg.Kind = ePolySegmentArc then
    begin
        O := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
        O.XCenter := Seg.cx;
        O.YCenter := Seg.cy;
        O.Radius := Seg.Radius;
        O.StartAngle := Seg.Angle1;
        O.EndAngle := Seg.Angle2;
        O.LineWidth := MM(0.1);
        nArc := nArc + 1;
    end
    else
    begin
        Nxt := Board.BoardOutline.Segments[(i + 1) mod n];
        O := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
        O.X1 := Seg.vx;
        O.Y1 := Seg.vy;
        O.X2 := Nxt.vx;
        O.Y2 := Nxt.vy;
        O.Width := MM(0.1);
        nLine := nLine + 1;
    end;
    O.Layer := eMechanical1;
    Board.AddPCBObject(O);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
end;
PCBServer.PostProcess;
SandboxLog('save');
SaveDoc(Path);
ResultText := IntToStr(nLine) + ' lines and ' + IntToStr(nArc) + ' arcs on Mechanical 1';

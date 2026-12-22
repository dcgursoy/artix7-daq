// Marks ball A1 of the two BGAs, U301 and U401, with a 0.8 mm dot at the corner of the body.
// footprints.py draws the pin 1 dot beside pad 1, and a BGA has no pad with that name, so both had no mark.
// The dots are free arcs on the board. The places keep 0.17 mm to every other print and more to the mask openings.
// Move the dot here when one of the two parts moves. Nothing is added when free arcs are there already.
var
    Board, It, O : IDispatch;
    Path : String;
    X0, Y0, i, nOld : Integer;
    Px, Py : Integer;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
if Board = nil then
begin
    ResultText := 'open the board first';
    Exit;
end;
X0 := Board.XOrigin;
Y0 := Board.YOrigin;
nOld := 0;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eArcObject));
It.AddFilter_LayerSet(MkSet(eTopOverlay));
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if O.Component = nil then nOld := nOld + 1;
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
if nOld > 0 then
begin
    ResultText := IntToStr(nOld) + ' free dots are there already';
    Exit;
end;
PCBServer.PreProcess;
for i := 1 to 2 do
begin
    if i = 1 then
    begin
        Px := MM(44.85);
        Py := MM(54.5);
    end
    else
    begin
        Px := MM(33.95);
        Py := MM(39.05);
    end;
    O := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    O.XCenter := X0 + Px;
    O.YCenter := Y0 + Py;
    O.Radius := MM(0.2);
    O.StartAngle := 0;
    O.EndAngle := 360;
    O.LineWidth := MM(0.4);
    O.Layer := eTopOverlay;
    Board.AddPCBObject(O);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
end;
PCBServer.PostProcess;
SandboxLog('save');
SaveDoc(Path);
ResultText := '2 dots added';

// Finishes the courtyards on the board. Body for run_altium_script. The library footprints stay as they are, and it can run again.
// 1. Altium counts the width of a courtyard line, so touching courtyards were reported. The lines get the smallest width there is.
// 2. C303 and C344 sit 0.325 mm apart, pad to pad, and DDR_DQ10 and VREF_DDR leave them no other place. Their two facing
//    sides keep 0.15 mm around the pads, not 0.25 mm. IPC-7351 allows 0.10 mm for chip parts on a dense board.
var
    Board, It, O : IDispatch;
    Lines : TInterfaceList;
    Path : String;
    X0, i, n, Lim : Integer;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
X0 := Board.XOrigin;
Lines := TInterfaceList.Create;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eTrackObject));
It.AddFilter_LayerSet(MkSet(eMechanical15));
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if O.Component <> nil then Lines.Add(O);
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
n := 0;
PCBServer.PreProcess;
for i := 0 to Lines.Count - 1 do
begin
    O := Lines.Items[i];
    PCBServer.SendMessageToRobots(O.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
    O.Width := 1;
    if O.Component.Name.Text = 'C303' then
    begin
        Lim := X0 + MM(50.45);
        if O.X1 < Lim then begin O.X1 := Lim; n := n + 1; end;
        if O.X2 < Lim then begin O.X2 := Lim; n := n + 1; end;
    end;
    if O.Component.Name.Text = 'C344' then
    begin
        Lim := X0 + MM(50.425);
        if O.X1 > Lim then begin O.X1 := Lim; n := n + 1; end;
        if O.X2 > Lim then begin O.X2 := Lim; n := n + 1; end;
    end;
    PCBServer.SendMessageToRobots(O.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
end;
PCBServer.PostProcess;
SaveDoc(Path);
ResultText := IntToStr(Lines.Count) + ' lines, ' + IntToStr(n) + ' line ends moved';
Lines.Free;

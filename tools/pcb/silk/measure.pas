// Measures the texts of silk_strings.txt on the open board. Body for run_altium_script. One text is added and taken away again.
// Result silk_sizes.psv: ink height|text|box width|box height|box left from X|box bottom from Y|Altium size|line. Lengths in mm.
var
    Board, O : IDispatch;
    Tx : IPCB_Text;
    R : TCoordRect;
    Path, Rec : String;
    k, p : Integer;
    Ink : Double;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Board := PCBServer.GetPCBBoardByPath(Path);
List1.LoadFromFile('C:\Users\Public\altium_mcp\artix7\silk_strings.txt');
List2.Clear;
PCBServer.PreProcess;
O := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
O.Layer := eTopOverlay;
O.XLocation := Board.XOrigin + MM(10);
O.YLocation := Board.YOrigin + MM(90);
O.Rotation := 0;
O.UseTTFonts := False;
O.FontID := 2;
O.Text := 'X';
Board.AddPCBObject(O);
PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
for k := 0 to List1.Count - 1 do
begin
    Rec := List1[k];
    p := Pos('|', Rec);
    if p > 0 then
    begin
        Ink := ParseNum(Copy(Rec, 1, p - 1));
        PCBServer.SendMessageToRobots(O.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
        O.Width := MM(0.15);
        if Ink > 1.2 then O.Width := MM(Ink * 0.15);
        O.Size := MM(Ink) - O.Width;
        O.Text := Copy(Rec, p + 1, 99);
        O.SetState_XSizeYSize;
        PCBServer.SendMessageToRobots(O.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
        Tx := O;
        R := Tx.BoundingRectangle;
        List2.Add(Rec + '|' + FmtMM(R.right - R.left, 4) + '|' + FmtMM(R.top - R.bottom, 4) + '|' + FmtMM(R.left - O.XLocation, 4) + '|' + FmtMM(R.bottom - O.YLocation, 4) + '|' + FmtMM(O.Size, 4) + '|' + FmtMM(O.Width, 4));
    end;
end;
Board.RemovePCBObject(O);
PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
PCBServer.PostProcess;
List2.SaveToFile('C:\Users\Public\altium_mcp\artix7\silk_sizes.psv');
ResultText := IntToStr(List2.Count) + ' texts measured';

// Stage 7.3: writes every pad of the board for check_import.py. Body for run_altium_script.
var
    Board : IPCB_Board;
    It, O : IDispatch;
    L : TStringList;
    S : String;
SaveDoc('C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc');
Board := PCBServer.GetPCBBoardByPath('C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc');
L := TStringList.Create;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(ePadObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while SandboxTick(60) and (O <> nil) do
begin
    if O.Component <> nil then
    begin
        if O.Net <> nil then S := O.Net.Name else S := '';
        L.Add(O.Component.Name.Text + '|' + O.Name + '|' + FmtMM(O.x - Board.XOrigin, 4) + '|' + FmtMM(O.y - Board.YOrigin, 4) + '|' + Board.LayerName(O.Layer) + '|' + FmtNum(O.Rotation, 1) + '|' + FmtMM(O.TopXSize, 4) + '|' + FmtMM(O.TopYSize, 4) + '|' + FmtMM(O.HoleSize, 4) + '|' + S);
    end;
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
L.SaveToFile('C:\Users\Public\altium_mcp\artix7\eco\board_pads.txt');
ResultText := IntToStr(L.Count) + ' pads';
L.Free;

// Stage 7.4: three fiducials on both sides, 1.0 mm copper, 2.0 mm mask opening, no paste. Free pads like the holes, no net.
// Body for run_altium_script. Removes what an earlier run made. The pours stay clear by copper\make_fiducials.py.
var
    Board, It, O, PC : IDispatch;
    P : IPCB_Pad;
    Victims : TInterfaceList;
    Path : String;
    i, s, OX, OY : Integer;
Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
        Board := PCBServer.GetPCBBoardByPath(Path);
        OX := Board.XOrigin;
        OY := Board.YOrigin;
        Victims := TInterfaceList.Create;
        It := Board.BoardIterator_Create;
        It.AddFilter_ObjectSet(MkSet(ePadObject));
        It.AddFilter_LayerSet(AllLayers);
        It.AddFilter_Method(eProcessAll);
        O := It.FirstPCBObject;
        while SandboxTick(18) and (SandboxTick(20) and (O <> nil)) do
        begin
            if (O.Component = nil) and (Copy(O.Name, 1, 3) = 'FID') then Victims.Add(O);
            O := It.NextPCBObject;
        end;
        Board.BoardIterator_Destroy(It);
        SbxPcbPreProcess;
        for i := 0 to Victims.Count - 1 do Board.RemovePCBObject(Victims.Items[i]);
        Victims.Free;
        for i := 1 to 3 do
            for s := 0 to 1 do
            begin
                P := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
                if i = 1 then P.X := OX + MM(8) else P.X := OX + MM(92);
                if i = 3 then P.Y := OY + MM(12) else P.Y := OY + MM(88);
                if s = 0 then P.Layer := eTopLayer else P.Layer := eBottomLayer;
                P.HoleSize := 0;
                P.TopXSize := MM(1.0);
                P.TopYSize := MM(1.0);
                P.MidXSize := MM(1.0);
                P.MidYSize := MM(1.0);
                P.BotXSize := MM(1.0);
                P.BotYSize := MM(1.0);
                P.TopShape := eRounded;
                P.MidShape := eRounded;
                P.BotShape := eRounded;
                if s = 0 then P.Name := 'FID' + IntToStr(i) else P.Name := 'FID' + IntToStr(i) + 'B';
                SandboxLog('mask ' + P.Name);
                PC := P.GetState_Cache;
                PC.SolderMaskExpansion := MM(0.5);
                PC.SolderMaskExpansionValid := eCacheManual;
                PC.PasteMaskExpansion := -MM(0.5);
                PC.PasteMaskExpansionValid := eCacheManual;
                P.SetState_Cache(PC);
                Board.AddPCBObject(P);
                PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, P.I_ObjectAddress);
                ResultText := ResultText + P.Name + ' ' + FmtMM(P.X - OX, 2) + ',' + FmtMM(P.Y - OY, 2) + ' mask ' + FmtMM(P.SolderMaskExpansion, 2) + ' paste ' + FmtMM(P.PasteMaskExpansion, 2) + '; ';
            end;
        SbxPcbPostProcess;
        SaveDoc(Path);

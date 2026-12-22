// Writes what the board holds of tools\pcb\rules.py to tools\pcb\rules\board_dump.txt for check_rules.py.
// Body for run_altium_script, pass snapshot=[] because it changes nothing. Lines, fields separated by a bar:
//   B  origin x, origin y, number of nets on the board
//   R  name, kind, priority, enabled, scope 1, scope 2, values in internal units, in the order of flat() in rules.py
//   C  class name, N for nets or P for pairs, members separated by blanks
//   P  pair name, positive net, negative net
// A value that cannot be read is written as a question mark, so the check can say so.
var
    Board, It, O : IDispatch;
    Rm : IPCB_ConfinementConstraint;
    BR : TCoordRect;
    Lines : TStringList;
    Path, OutFile, Kind, V, M : String;
    i, OX, OY, nNets : Integer;

function LayerOf(Idx : Integer) : Integer;
begin
    Result := eTopLayer;
    if Idx = 1 then Result := eMidLayer1;
    if Idx = 2 then Result := eMidLayer2;
    if Idx = 3 then Result := eMidLayer3;
    if Idx = 4 then Result := eMidLayer4;
    if Idx = 5 then Result := eBottomLayer;
end;

function KindName(RK : Integer) : String;
begin
    Result := '';
    if RK = eRule_Clearance then Result := 'clearance';
    if RK = eRule_MaxMinWidth then Result := 'width';
    if RK = eRule_RoutingViaStyle then Result := 'via';
    if RK = eRule_MaxMinHoleSize then Result := 'hole';
    if RK = eRule_HoleToHoleClearance then Result := 'h2h';
    if RK = eRule_SolderMaskExpansion then Result := 'mask';
    if RK = eRule_PasteMaskExpansion then Result := 'paste';
    if RK = eRule_MinimumSolderMaskSliver then Result := 'sliver';
    if RK = eRule_SilkToSolderMaskClearance then Result := 'silkmask';
    if RK = eRule_SilkToSilkClearance then Result := 'silksilk';
    if RK = eRule_PolygonConnectStyle then Result := 'polyconnect';
    if RK = eRule_DifferentialPairsRouting then Result := 'diffpair';
    if RK = eRule_RoutingLayers then Result := 'layers';
    if RK = eRule_BoardOutlineClearance then Result := 'outline';
    if RK = eRule_MinimumAnnularRing then Result := 'annular';
    if RK = eRule_MatchedLengths then Result := 'matched';
    if RK = eRule_MaxMinLength then Result := 'length';
    if RK = eRule_ComponentClearance then Result := 'component';
    if RK = eRule_ConfinementConstraint then Result := 'room';
end;

function Bar(X : Integer) : String;
begin
    Result := '|' + IntToStr(X);
end;

function Flag(X : Boolean) : String;
begin
    if BoolToStr(X, True) = 'True' then Result := '|1' else Result := '|0';
end;

procedure ReadValues(Q : IDispatch; K : String);
var
    j, L : Integer;
begin
    if (K = 'clearance') or (K = 'h2h') or (K = 'outline') then V := Bar(Q.Gap);
    if K = 'width' then
        for j := 0 to 5 do
        begin
            L := LayerOf(j);
            V := V + Bar(Q.MinWidth(L)) + Bar(Q.FavoredWidth(L)) + Bar(Q.MaxWidth(L));
        end;
    if K = 'via' then
        V := Bar(Q.MinHoleWidth) + Bar(Q.PreferedHoleWidth) + Bar(Q.MaxHoleWidth) + Bar(Q.MinWidth) + Bar(Q.PreferedWidth) + Bar(Q.MaxWidth);
    if (K = 'hole') or (K = 'length') then V := Bar(Q.MinLimit) + Bar(Q.MaxLimit);
    if (K = 'mask') or (K = 'paste') then V := Bar(Q.Expansion);
    if K = 'sliver' then V := Bar(Q.MinSolderMaskSliver);
    if K = 'silkmask' then V := Bar(Q.SilkToMaskGap);
    if K = 'silksilk' then V := Bar(Q.SilkToSilkClearance);
    if K = 'annular' then V := Bar(Q.Minimum);
    if K = 'polyconnect' then
    begin
        if Q.ConnectStyle = eDirectConnectToPlane then V := '|1|0|0|0'
        else V := '|0' + Bar(Q.ReliefConductorWidth) + Bar(Q.ReliefAirGap) + Bar(Q.ReliefEntries);
    end;
    if K = 'diffpair' then
    begin
        for j := 0 to 5 do
        begin
            L := LayerOf(j);
            V := V + Bar(Q.MinWidth(L)) + Bar(Q.PreferedWidth(L)) + Bar(Q.MaxWidth(L));
            V := V + Bar(Q.MinGap(L)) + Bar(Q.PreferedGap(L)) + Bar(Q.MaxGap(L));
        end;
        V := V + Bar(Q.MaxUncoupledLength);
    end;
    if K = 'layers' then
        for j := 0 to 5 do V := V + Flag(Q.RoutingLayers(LayerOf(j)));
    if K = 'component' then V := Bar(Q.Gap) + Bar(Q.VerticalGap);
    if K = 'matched' then
    begin
        V := Bar(Q.Tolerance);
        V := V + Flag(Q.CheckNetsInDiffPair);
    end;
end;

Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
OutFile := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\tools\pcb\rules\board_dump.txt';
Board := PCBServer.GetPCBBoardByPath(Path);
if Board = nil then
begin
    ResultText := 'open the board first ' + Path;
    Exit;
end;
OX := Board.XOrigin;
OY := Board.YOrigin;
nNets := 0;
Lines := TStringList.Create;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eRuleObject, eClassObject, eDifferentialPairObject, eNetObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if O.ObjectId = eNetObject then nNets := nNets + 1;
    if O.ObjectId = eRuleObject then
    begin
        Kind := KindName(O.RuleKind);
        if Kind <> '' then
        begin
            V := '';
            if Kind = 'room' then
            begin
                Rm := O;
                try
                    BR := Rm.BoundingRect;
                    V := Bar(BR.Left - OX) + Bar(BR.Bottom - OY) + Bar(BR.Right - OX) + Bar(BR.Top - OY);
                except
                    V := V + '|?';
                end;
            end
            else
            begin
                try
                    ReadValues(O, Kind);
                except
                    V := V + '|?';
                end;
            end;
            Lines.Add('R|' + O.Name + '|' + Kind + '|' + IntToStr(O.Priority) + '|' + IntToStr(Ord(O.Enabled)) + '|' + O.Scope1Expression + '|' + O.Scope2Expression + V);
        end;
    end;
    // Altium's own "All Nets" and "All Differential Pairs" are left out
    if (O.ObjectId = eClassObject) and (Copy(O.Name, 1, 4) <> 'All ') then
        if (O.MemberKind = eClassMemberKind_Net) or (O.MemberKind = eClassMemberKind_DifferentialPair) then
        begin
            M := '';
            i := 0;
            while O.MemberName[i] <> '' do
            begin
                if i > 0 then M := M + ' ';
                M := M + O.MemberName[i];
                i := i + 1;
            end;
            if O.MemberKind = eClassMemberKind_Net then Lines.Add('C|' + O.Name + '|N|' + M)
            else Lines.Add('C|' + O.Name + '|P|' + M);
        end;
    if O.ObjectId = eDifferentialPairObject then
        if (O.PositiveNet <> nil) and (O.NegativeNet <> nil) then
            Lines.Add('P|' + O.Name + '|' + O.PositiveNet.Name + '|' + O.NegativeNet.Name);
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
Lines.Insert(0, 'B|' + IntToStr(OX) + '|' + IntToStr(OY) + '|' + IntToStr(nNets));
Lines.SaveToFile(OutFile);
ResultText := IntToStr(Lines.Count) + ' lines, ' + IntToStr(nNets) + ' nets on the board, written to ' + OutFile;
Lines.Free;

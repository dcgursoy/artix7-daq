// Stage 7.2: net classes, classes of pairs and design rules of Artix7_DAQ.PcbDoc.
// Body for run_altium_script, timeout_seconds 300. Reads rules\classes.txt and rules\rules.txt, which
// tools\pcb\rules.py writes, so run that first. Safe to run again. It removes the classes it is about to make, all GRP_ classes and
// every ADQ_ rule except the rooms (ADQ_RM_, see rules\apply_rooms.pas), edits Altium's default rules in place and
// adds the project rules from general to special, because a rule added by script becomes priority 1 of its kind.
// WithPref 1 adds the ADQ_Pref_ guidance rules too, 0 leaves them out for the sign off DRC.
// Afterwards run dump_rules.pas and check_rules.py. Reload the board before any DRC that counts.
var
    Board, It, O, R, C : IDispatch;
    Rules, ClassRows, Fld, Parts, Ours, DefNames : TStringList;
    Victims, Defs : TInterfaceList;
    Path, Dir, Bad : String;
    i, k, WithPref, nR, nC, nD, nGone : Integer;

// field Idx of the current record, millimetres in the file, as internal units
function Num(Idx : Integer) : Integer;
begin
    Result := MM(ParseNum(Fld[Idx]));
end;

function LayerOf(Idx : Integer) : Integer;
begin
    Result := eTopLayer;
    if Idx = 1 then Result := eMidLayer1;
    if Idx = 2 then Result := eMidLayer2;
    if Idx = 3 then Result := eMidLayer3;
    if Idx = 4 then Result := eMidLayer4;
    if Idx = 5 then Result := eBottomLayer;
end;

function KindOf(Kind : String) : Integer;
begin
    Result := -1;
    if Kind = 'clearance' then Result := eRule_Clearance;
    if Kind = 'width' then Result := eRule_MaxMinWidth;
    if Kind = 'via' then Result := eRule_RoutingViaStyle;
    if Kind = 'mask' then Result := eRule_SolderMaskExpansion;
    if Kind = 'paste' then Result := eRule_PasteMaskExpansion;
    if Kind = 'polyconnect' then Result := eRule_PolygonConnectStyle;
    if Kind = 'diffpair' then Result := eRule_DifferentialPairsRouting;
    if Kind = 'layers' then Result := eRule_RoutingLayers;
    if Kind = 'outline' then Result := eRule_BoardOutlineClearance;
    if Kind = 'annular' then Result := eRule_MinimumAnnularRing;
    if Kind = 'matched' then Result := eRule_MatchedLengths;
    if Kind = 'length' then Result := eRule_MaxMinLength;
end;

// values of the current record, from field 6 on, in the order of flat() in rules.py
procedure SetValues(Q : IDispatch; Kind : String);
var
    j, L : Integer;
begin
    if (Kind = 'clearance') or (Kind = 'h2h') then Q.Gap := Num(6);
    if Kind = 'width' then
        for j := 0 to 5 do
        begin
            L := LayerOf(j);
            Q.MinWidth(L) := Num(6 + j * 3);
            Q.MaxWidth(L) := Num(8 + j * 3);
            Q.FavoredWidth(L) := Num(7 + j * 3);
        end;
    if Kind = 'via' then
    begin
        Q.MinHoleWidth := Num(6);
        Q.MaxHoleWidth := Num(8);
        Q.PreferedHoleWidth := Num(7);
        Q.MinWidth := Num(9);
        Q.MaxWidth := Num(11);
        Q.PreferedWidth := Num(10);
    end;
    if (Kind = 'hole') or (Kind = 'length') then
    begin
        Q.MinLimit := Num(6);
        Q.MaxLimit := Num(7);
    end;
    if (Kind = 'mask') or (Kind = 'paste') then Q.Expansion := Num(6);
    if Kind = 'sliver' then Q.MinSolderMaskSliver := Num(6);
    if Kind = 'silkmask' then Q.SilkToMaskGap := Num(6);
    if Kind = 'silksilk' then Q.SilkToSilkClearance := Num(6);
    if Kind = 'annular' then Q.Minimum := Num(6);
    if Kind = 'polyconnect' then
    begin
        if Fld[6] = '1' then Q.ConnectStyle := eDirectConnectToPlane
        else
        begin
            Q.ConnectStyle := eReliefConnectToPlane;
            Q.ReliefConductorWidth := Num(7);
            Q.ReliefAirGap := Num(8);
            Q.ReliefEntries := StrToInt(Fld[9]);
        end;
    end;
    if Kind = 'diffpair' then
    begin
        for j := 0 to 5 do
        begin
            L := LayerOf(j);
            Q.MinWidth(L) := Num(6 + j * 6);
            Q.MaxWidth(L) := Num(8 + j * 6);
            Q.PreferedWidth(L) := Num(7 + j * 6);
            Q.MinGap(L) := Num(9 + j * 6);
            Q.MaxGap(L) := Num(11 + j * 6);
            Q.PreferedGap(L) := Num(10 + j * 6);
        end;
        Q.MaxUncoupledLength := Num(42);
    end;
    if Kind = 'layers' then
        for j := 0 to 5 do
        begin
            L := LayerOf(j);
            if Fld[6 + j] = '1' then Q.RoutingLayers(L) := True else Q.RoutingLayers(L) := False;
        end;
    if Kind = 'component' then
    begin
        Q.Gap := Num(6);
        Q.VerticalGap := Num(7);
    end;
    if Kind = 'outline' then
    begin
        // this rule judges by its table of objects, the general gap alone is not used (GaN)
        Q.SetClearance(eObjectClearanceID_Track, eObjectClearanceID_OutlineEdge, Num(6));
        Q.SetClearance(eObjectClearanceID_Arc, eObjectClearanceID_OutlineEdge, Num(6));
        Q.SetClearance(eObjectClearanceID_Via, eObjectClearanceID_OutlineEdge, Num(6));
        Q.SetClearance(eObjectClearanceID_Fill, eObjectClearanceID_OutlineEdge, Num(6));
        Q.SetClearance(eObjectClearanceID_Region, eObjectClearanceID_OutlineEdge, Num(6));
        Q.SetClearance(eObjectClearanceID_SMDPad, eObjectClearanceID_OutlineEdge, Num(6));
        Q.SetClearance(eObjectClearanceID_THPad, eObjectClearanceID_OutlineEdge, Num(6));
        Q.Gap := Num(6);
    end;
    if Kind = 'matched' then
    begin
        Q.Tolerance := Num(6);
        // halves of a pair against each other, or the nets of a group against each other. The GaN rules left the
        // first of these switches off, so their check inside a pair never ran
        if Fld[7] = '1' then
        begin
            Q.CheckNetsInDiffPair := True;
            Q.CheckDiffPairVsDiffPair := False;
            Q.CheckBetweenXSignals := False;
            Q.CheckOtherElectricalObjects := False;
        end
        else
        begin
            Q.CheckNetsInDiffPair := False;
            Q.CheckDiffPairVsDiffPair := True;
            Q.CheckBetweenXSignals := False;
            Q.CheckOtherElectricalObjects := True;
        end;
    end;
end;

procedure SplitBar(Rec : String);
begin
    Fld.Clear;
    Fld.Delimiter := '|';
    Fld.StrictDelimiter := True;
    Fld.DelimitedText := Rec;
end;

procedure SplitBlank(Rec : String);
begin
    Parts.Clear;
    Parts.Delimiter := ' ';
    Parts.StrictDelimiter := True;
    Parts.DelimitedText := Rec;
end;

WithPref := 1;
Path := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.PcbDoc';
Dir := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\tools\pcb\rules\';
Board := PCBServer.GetPCBBoardByPath(Path);
if Board = nil then
begin
    ResultText := 'open the board first ' + Path;
    Exit;
end;
if (not FileExists(Dir + 'classes.txt')) or (not FileExists(Dir + 'rules.txt')) then
begin
    ResultText := 'run rules.py first';
    Exit;
end;
Rules := TStringList.Create;
ClassRows := TStringList.Create;
Fld := TStringList.Create;
Parts := TStringList.Create;
Ours := TStringList.Create;
DefNames := TStringList.Create;
Rules.LoadFromFile(Dir + 'rules.txt');
ClassRows.LoadFromFile(Dir + 'classes.txt');
Bad := '';
nR := 0;
nC := 0;
nD := 0;
for i := 0 to ClassRows.Count - 1 do
begin
    SplitBar(ClassRows[i]);
    Ours.Add(Fld[1]);
end;
SandboxLog('data read, ' + IntToStr(ClassRows.Count) + ' classes, ' + IntToStr(Rules.Count) + ' rule records');

// collect first, change afterwards, never inside the iterator
Victims := TInterfaceList.Create;
Defs := TInterfaceList.Create;
It := Board.BoardIterator_Create;
It.AddFilter_ObjectSet(MkSet(eRuleObject, eClassObject));
It.AddFilter_LayerSet(AllLayers);
It.AddFilter_Method(eProcessAll);
O := It.FirstPCBObject;
while O <> nil do
begin
    if O.ObjectId = eRuleObject then
    begin
        if (Copy(O.Name, 1, 4) = 'ADQ_') and (Copy(O.Name, 1, 7) <> 'ADQ_RM_') then Victims.Add(O);
        if Copy(O.Name, 1, 4) <> 'ADQ_' then
        begin
            DefNames.Add(O.Name);
            Defs.Add(O);
        end;
    end;
    if O.ObjectId = eClassObject then
        if (Ours.IndexOf(O.Name) >= 0) or (Copy(O.Name, 1, 4) = 'GRP_') then Victims.Add(O);
    O := It.NextPCBObject;
end;
Board.BoardIterator_Destroy(It);
nGone := Victims.Count;

PCBServer.PreProcess;
for i := 0 to Victims.Count - 1 do
begin
    O := Victims.Items[i];
    Board.RemovePCBObject(O);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
end;
SandboxLog('removed ' + IntToStr(nGone));

for i := 0 to ClassRows.Count - 1 do
begin
    SplitBar(ClassRows[i]);
    SplitBlank(Fld[2]);
    if Fld[0] = 'N' then C := PCBServer.PCBClassFactoryByClassMember(eClassMemberKind_Net)
    else C := PCBServer.PCBClassFactoryByClassMember(eClassMemberKind_DifferentialPair);
    C.SuperClass := False;
    C.Name := Fld[1];
    for k := 0 to Parts.Count - 1 do C.AddMemberByName(Parts[k]);
    Board.AddPCBObject(C);
    nC := nC + 1;
end;
SandboxLog('classes ' + IntToStr(nC));

for i := 0 to Rules.Count - 1 do
begin
    SplitBar(Rules[i]);
    if Fld[0] = 'D' then
    begin
        k := DefNames.IndexOf(Fld[1]);
        if k < 0 then Bad := Bad + 'default rule missing ' + Fld[1] + #13#10
        else
        begin
            SandboxLog('default ' + Fld[1]);
            R := Defs.Items[k];
            PCBServer.SendMessageToRobots(R.I_ObjectAddress, c_Broadcast, PCBM_BeginModify, c_NoEventData);
            try
                SetValues(R, Fld[2]);
            except
                Bad := Bad + Fld[1] + ' values ' + ExceptionMessage + #13#10;
            end;
            PCBServer.SendMessageToRobots(R.I_ObjectAddress, c_Broadcast, PCBM_EndModify, c_NoEventData);
            nD := nD + 1;
        end;
    end;
end;

for i := 0 to Rules.Count - 1 do
begin
    SplitBar(Rules[i]);
    if (Fld[0] = 'R') and ((WithPref = 1) or (Copy(Fld[1], 1, 9) <> 'ADQ_Pref_')) then
    begin
        SandboxLog('rule ' + Fld[1]);
        R := nil;
        try
            R := PCBServer.PCBRuleFactory(KindOf(Fld[2]));
            R.Name := Fld[1];
            R.Scope1Expression := Fld[3];
            R.Scope2Expression := Fld[4];
            R.Comment := Fld[5];
            SetValues(R, Fld[2]);
        except
            Bad := Bad + Fld[1] + ' ' + ExceptionMessage + #13#10;
        end;
        if R <> nil then
        begin
            Board.AddPCBObject(R);
            PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, R.I_ObjectAddress);
            nR := nR + 1;
        end;
    end;
end;
PCBServer.PostProcess;
SandboxLog('save');
SaveDoc(Path);
ResultText := 'removed ' + IntToStr(nGone) + ', classes ' + IntToStr(nC) + ', defaults edited ' + IntToStr(nD) + ', rules added ' + IntToStr(nR);
if Bad <> '' then ResultText := ResultText + #13#10 + 'PROBLEMS' + #13#10 + Bad;
Victims.Free;
Defs.Free;
Rules.Free;
ClassRows.Free;
Fld.Free;
Parts.Free;
Ours.Free;
DefNames.Free;

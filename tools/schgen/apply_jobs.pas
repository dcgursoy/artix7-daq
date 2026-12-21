// Redraws schematic sheets from the records files written by ops_to_lines.py (formats there).
// Body for the run_altium_script sandbox. Reads C:\Users\Public\altium_mcp\artix7\jobs.txt,
// one 'sheet_path|records_path' per line. Each sheet: clear parts, wires, labels, ports and
// our own notes (the title block stays), apply the records, save. One undo group per sheet.
// Every object of a placed part gets its own unique ID: Replicate copies the library's IDs,
// and shared IDs break Altium's compiler. After redrawing a sheet that already held parts,
// close and reopen the project, because its compiled model keeps the removed parts.
var
    Doc, LibDoc, Iter, Prim, Found, Rep, Obj, Param, Last, Sym : IDispatch;
    Lines, Jobs : TStringList;
    Victims : TInterfaceList;
    i, j, Placed, Gfx, Errs, NoteColor : Integer;
    Rec, Kind, CurLib, Err, Summary : String;
    PendingSym : Boolean;

function FS(Idx : Integer) : String;
var
    S : String;
    p, c : Integer;
begin
    S := Rec;
    for c := 1 to Idx do
    begin
        p := Pos('|', S);
        if p = 0 then S := '' else S := Copy(S, p + 1, Length(S));
    end;
    p := Pos('|', S);
    if p = 0 then Result := S else Result := Copy(S, 1, p - 1);
end;

function FI(Idx : Integer) : Integer;
begin
    Result := StrToInt(FS(Idx));
end;

function FM(Idx : Integer) : Integer;
begin
    Result := MilsToCoord(StrToInt(FS(Idx)));
end;

procedure Reg(O : IDispatch);
begin
    Doc.RegisterSchObjectInContainer(O);
    SchServer.RobotManager.SendMessage(Doc.I_ObjectAddress, c_BroadCast, SCHM_PrimitiveRegistration, O.I_ObjectAddress);
    Gfx := Gfx + 1;
end;

function Fresh(Kind2 : Integer; Loc : Boolean) : IDispatch;
begin
    Result := SchServer.SchObjectFactory(Kind2, eCreate_GlobalCopy);
    if Loc then Result.Location := Point(FM(1), FM(2));
end;

procedure FreshIds(Comp : IDispatch);
var
    It, O : IDispatch;
    K : TInterfaceList;
    m : Integer;
begin
    K := TInterfaceList.Create;
    It := Comp.SchIterator_Create;
    O := It.FirstSchObject;
    while O <> nil do
    begin
        K.Add(O);
        O := It.NextSchObject;
    end;
    Comp.SchIterator_Destroy(It);
    for m := 0 to K.Count - 1 do
    begin
        O := K.Items[m];
        O.UniqueId := GetWorkspace.DM_GenerateUniqueID;
    end;
    K.Free;
end;

function CountKids(Comp : IDispatch) : Integer;
var
    It, O : IDispatch;
begin
    Result := 0;
    It := Comp.SchIterator_Create;
    O := It.FirstSchObject;
    while O <> nil do
    begin
        Result := Result + 1;
        O := It.NextSchObject;
    end;
    Comp.SchIterator_Destroy(It);
end;

procedure CopyKids(Source : IDispatch; Target : IDispatch);
var
    It, O : IDispatch;
begin
    // Replicate sometimes returns a symbol without its pins and body: copy them over
    if CountKids(Target) >= CountKids(Source) then Exit;
    It := Source.SchIterator_Create;
    O := It.FirstSchObject;
    while O <> nil do
    begin
        if (O.Container <> nil) and (O.Container.ObjectId <> eSchComponent) then
            Target.AddSchObject(O.Replicate);
        O := It.NextSchObject;
    end;
    Source.SchIterator_Destroy(It);
end;

procedure PlacePart;
begin
    if FS(2) <> CurLib then
    begin
        CurLib := FS(2);
        LibDoc := SchServer.GetSchDocumentByPath(CurLib);
        if LibDoc = nil then
        begin
            Client.OpenDocument('SCHLIB', CurLib);
            LibDoc := SchServer.GetSchDocumentByPath(CurLib);
        end;
    end;
    Found := nil;
    Last := nil;
    Iter := LibDoc.SchLibIterator_Create;
    Iter.AddFilter_ObjectSet(MkSet(eSchComponent));
    Prim := Iter.FirstSchObject;
    while Prim <> nil do
    begin
        if Prim.LibReference = FS(3) then Found := Prim;
        Prim := Iter.NextSchObject;
    end;
    LibDoc.SchIterator_Destroy(Iter);
    if Found = nil then
    begin
        Errs := Errs + 1;
        Err := Err + 'missing ' + FS(3) + '; ';
        Exit;
    end;
    Rep := Found.Replicate;
    CopyKids(Found, Rep);
    Rep.Designator.Text := FS(1);
    Rep.LibraryPath := CurLib;
    Rep.SourceLibraryName := ExtractFileName(CurLib);
    Rep.Orientation := FI(6);
    if FI(8) > 1 then Rep.CurrentPartID := FI(8);
    Rep.UniqueId := FS(9);
    FreshIds(Rep);
    Reg(Rep);
    Rep.MoveByXY(FM(4) - Rep.Location.X, FM(5) - Rep.Location.Y);
    if FS(7) <> '' then Rep.Comment.Text := FS(7);
    Last := Rep;
    Placed := Placed + 1;
    if CountKids(Rep) < CountKids(Found) then
    begin
        Errs := Errs + 1;
        Err := Err + 'incomplete ' + FS(1) + '; ';
    end;
end;

procedure SetParam;
begin
    if Last = nil then Exit;
    Param := nil;
    Iter := Last.SchIterator_Create;
    Iter.AddFilter_ObjectSet(MkSet(eParameter));
    Prim := Iter.FirstSchObject;
    while Prim <> nil do
    begin
        if Prim.Name = FS(1) then Param := Prim;
        Prim := Iter.NextSchObject;
    end;
    Last.SchIterator_Destroy(Iter);
    if Param <> nil then
    begin
        Param.Text := FS(2);
        Exit;
    end;
    Param := SchServer.SchObjectFactory(eParameter, eCreate_Default);
    Param.Name := FS(1);
    Param.Text := FS(2);
    Param.IsHidden := True;
    Param.Location := Last.Location;
    Last.AddSchObject(Param);
    SchServer.RobotManager.SendMessage(Last.I_ObjectAddress, c_BroadCast, SCHM_PrimitiveRegistration, Param.I_ObjectAddress);
end;

procedure SetFootprint;
begin
    if Last = nil then Exit;
    Param := Last.AddSchImplementation;
    Param.ClearAllDatafileLinks;
    Param.Description := 'Footprint';
    Param.ModelName := FS(1);
    Param.ModelType := 'PCBLIB';
    Param.AddDataFileLink(FS(1), 'Artix7_DAQ.PcbLib', 'PCBLIB');
    Param.IsCurrent := True;
end;

procedure MoveText;
begin
    Found := nil;
    Iter := Doc.SchIterator_Create;
    Iter.AddFilter_ObjectSet(MkSet(eSchComponent));
    Prim := Iter.FirstSchObject;
    while Prim <> nil do
    begin
        if (Prim.Designator.Text = FS(1)) and ((FS(7) = '') or (IntToStr(Prim.CurrentPartID) = FS(7))) then Found := Prim;
        Prim := Iter.NextSchObject;
    end;
    Doc.SchIterator_Destroy(Iter);
    if Found = nil then
    begin
        Errs := Errs + 1;
        Err := Err + 'no part ' + FS(1) + '; ';
        Exit;
    end;
    if FS(2) = 'Designator' then Param := Found.Designator else Param := Found.Comment;
    Param.Location := Point(FM(3), FM(4));
    Param.Orientation := FI(5);
    Param.Justification := FI(6);
end;

procedure ApplySheet(SheetPath : String; LinesPath : String);
begin
    PendingSym := False;
    SandboxLog('open ' + SheetPath);
    Doc := OpenSchDoc(SheetPath);
    SchServer.ProcessControl.PreProcess(Doc, '');
    Victims := TInterfaceList.Create;
    Iter := Doc.SchIterator_Create;
    Iter.AddFilter_ObjectSet(MkSet(eSchComponent, eWire, eNetLabel, ePort, ePowerObject, eNoERC, eJunction, eSheetSymbol, eLabel));
    Obj := Iter.FirstSchObject;
    while Obj <> nil do
    begin
        // text labels: only our own notes (NoteColor), never the title block's
        if (Obj.ObjectId <> eLabel) or (Obj.Color = NoteColor) then Victims.Add(Obj);
        Obj := Iter.NextSchObject;
    end;
    Doc.SchIterator_Destroy(Iter);
    for i := 0 to Victims.Count - 1 do
    begin
        Obj := Victims.Items[i];
        Doc.RemoveSchObject(Obj);
        SchServer.RobotManager.SendMessage(Doc.I_ObjectAddress, c_BroadCast, SCHM_PrimitiveRegistration, Obj.I_ObjectAddress);
    end;
    Victims.Free;
    SandboxLog('apply ' + LinesPath);
    Lines := TStringList.Create;
    Lines.LoadFromFile(LinesPath);
    CurLib := '';
    Placed := 0;
    Gfx := 0;
    Errs := 0;
    Err := '';
    Last := nil;
    for i := 0 to Lines.Count - 1 do
    begin
        Rec := Lines[i];
        Kind := FS(0);
        if PendingSym and (Kind <> 'E') then
        begin
            // a sheet symbol is registered only after all its entries are attached
            Reg(Sym);
            PendingSym := False;
        end;
        if Kind = 'P' then PlacePart
        else if Kind = 'A' then SetParam
        else if Kind = 'F' then SetFootprint
        else if Kind = 'D' then MoveText
        else if Kind = 'W' then
        begin
            Obj := Fresh(eWire, True);
            Obj.InsertVertex := 1;
            Obj.SetState_Vertex(1, Point(FM(1), FM(2)));
            Obj.InsertVertex := 2;
            Obj.SetState_Vertex(2, Point(FM(3), FM(4)));
            Reg(Obj);
        end
        else if Kind = 'L' then
        begin
            Obj := Fresh(eNetLabel, True);
            Obj.Orientation := FI(3);
            Obj.Justification := FI(4);
            Obj.Text := FS(5);
            Reg(Obj);
        end
        else if Kind = 'G' then
        begin
            Obj := Fresh(ePowerObject, True);
            Obj.Orientation := FI(3);
            Obj.Style := FI(4);
            Obj.ShowNetName := (FS(5) = '1');
            Obj.Text := FS(6);
            Reg(Obj);
        end
        else if Kind = 'O' then
        begin
            Obj := Fresh(ePort, True);
            Obj.Style := FI(3);
            Obj.IOType := FI(4);
            Obj.Name := FS(6);
            Obj.AutoSize := False;
            Obj.Width := FM(5);
            Reg(Obj);
        end
        else if Kind = 'S' then
        begin
            Sym := Fresh(eSheetSymbol, False);
            Sym.Location := Point(FM(3), FM(4));
            Sym.XSize := FM(5);
            Sym.YSize := FM(6);
            Sym.SheetName.Text := FS(1);
            Sym.SheetFileName.Text := FS(2);
            Sym.SheetName.Location := Point(FM(3), FM(4) + MilsToCoord(100));
            Sym.SheetFileName.Location := Point(FM(3), FM(4));
            PendingSym := True;
        end
        else if Kind = 'E' then
        begin
            Obj := Fresh(eSheetEntry, False);
            Obj.Name := FS(1);
            Obj.Side := FI(2);
            Obj.DistanceFromTop := FM(3);
            Obj.IOType := FI(4);
            // without its own location every entry sits on one point and the compiler joins them
            if FI(2) = 0 then
                Obj.Location := Point(Sym.Location.X, Sym.Location.Y - FM(3))
            else
                Obj.Location := Point(Sym.Location.X + Sym.XSize, Sym.Location.Y - FM(3));
            Sym.AddSchObject(Obj);
        end
        else if Kind = 'T' then
        begin
            Obj := Fresh(eLabel, True);
            Obj.Text := FS(3);
            Obj.Color := NoteColor;
            Reg(Obj);
        end
        else if Kind = 'J' then Reg(Fresh(eJunction, True))
        else if Kind = 'N' then Reg(Fresh(eNoERC, True));
    end;
    if PendingSym then Reg(Sym);
    SchServer.ProcessControl.PostProcess(Doc, '');
    Lines.Free;
    SaveDoc(SheetPath);
    Summary := Summary + ExtractFileName(SheetPath) + ': placed=' + IntToStr(Placed) + ' registered=' + IntToStr(Gfx) + ' errors=' + IntToStr(Errs) + ' ' + Err + #13#10;
end;

Summary := '';
NoteColor := 8404992;  // dark blue, marks the notes written by this script
Jobs := TStringList.Create;
Jobs.LoadFromFile('C:\Users\Public\altium_mcp\artix7\jobs.txt');
for j := 0 to Jobs.Count - 1 do
begin
    Rec := Jobs[j];
    if Rec <> '' then ApplySheet(FS(0), FS(1));
end;
Jobs.Free;
ResultText := Summary;

// Fills the title block of all eight sheets. The standard block of Altium prints only the size, the date and the
// file name, so the other fields are texts that read the parameters of the sheet. Run it again after a sheet was
// built anew. It sets the parameters, moves a text that is there
// already and adds one that is missing.
var
    Doc, It, O, T : IDispatch;
    Sheets, Titles : TStringList;
    Base : String;
    i, W, nSet, nAdd : Integer;

procedure SetOne(PName, PValue : String);
begin
    It := Doc.SchIterator_Create;
    It.SetState_IterationDepth(eIterateFirstLevel);
    It.AddFilter_ObjectSet(MkSet(eParameter));
    O := It.FirstSchObject;
    while O <> nil do
    begin
        if (O.Name = PName) and (O.Text <> PValue) then
        begin
            SchServer.RobotManager.SendMessage(O.I_ObjectAddress, c_BroadCast, SCHM_BeginModify, c_NoEventData);
            O.Text := PValue;
            SchServer.RobotManager.SendMessage(O.I_ObjectAddress, c_BroadCast, SCHM_EndModify, c_NoEventData);
            nSet := nSet + 1;
        end;
        O := It.NextSchObject;
    end;
    Doc.SchIterator_Destroy(It);
end;

procedure PutText(TValue : String; X, Y : Integer);
var
    Found : Boolean;
begin
    Found := False;
    It := Doc.SchIterator_Create;
    It.SetState_IterationDepth(eIterateFirstLevel);
    It.AddFilter_ObjectSet(MkSet(eLabel));
    O := It.FirstSchObject;
    while O <> nil do
    begin
        if O.Text = TValue then
        begin
            Found := True;
            SchServer.RobotManager.SendMessage(O.I_ObjectAddress, c_BroadCast, SCHM_BeginModify, c_NoEventData);
            O.Location := Point(MilsToCoord(X), MilsToCoord(Y));
            SchServer.RobotManager.SendMessage(O.I_ObjectAddress, c_BroadCast, SCHM_EndModify, c_NoEventData);
        end;
        O := It.NextSchObject;
    end;
    Doc.SchIterator_Destroy(It);
    if not Found then
    begin
        T := SchServer.SchObjectFactory(eLabel, eCreate_Default);
        T.Text := TValue;
        T.FontID := SchServer.FontManager.GetFontID(10, 0, False, False, False, False, 'Times New Roman');
        T.Location := Point(MilsToCoord(X), MilsToCoord(Y));
        Doc.RegisterSchObjectInContainer(T);
        SchServer.RobotManager.SendMessage(Doc.I_ObjectAddress, c_BroadCast, SCHM_PrimitiveRegistration, T.I_ObjectAddress);
        nAdd := nAdd + 1;
    end;
end;

Base := 'C:\Users\Public\Documents\Altium\Artix7_DAQ\';
Sheets := TStringList.Create;
Titles := TStringList.Create;
Sheets.Add('Artix7_DAQ.SchDoc');
Titles.Add('Artix-7 DAQ, top sheet');
Sheets.Add('01_Power.SchDoc');
Titles.Add('Power');
Sheets.Add('02_Config_JTAG_USB.SchDoc');
Titles.Add('Configuration, JTAG and USB');
Sheets.Add('03_FPGA_Banks.SchDoc');
Titles.Add('FPGA banks');
Sheets.Add('04_DDR3L.SchDoc');
Titles.Add('DDR3L memory');
Sheets.Add('05_ADC_AFE.SchDoc');
Titles.Add('ADC and analog front end');
Sheets.Add('06_Clocking.SchDoc');
Titles.Add('Clocking');
Sheets.Add('07_Ethernet.SchDoc');
Titles.Add('Gigabit Ethernet');
nSet := 0;
nAdd := 0;
for i := 0 to Sheets.Count - 1 do
begin
    SandboxLog(Sheets[i]);
    Doc := OpenSchDoc(Base + Sheets[i]);
    SchServer.ProcessControl.PreProcess(Doc, '');
    SetOne('Title', Titles[i]);
    SetOne('DocumentNumber', 'ADQ-SCH-A');
    SetOne('Revision', 'A');
    SetOne('DrawnBy', 'D. Gursoy');
    // the block is 3500 mil wide and ends 200 mil from the right side of the sheet
    W := CoordToMils(Doc.SheetSizeX);
    PutText('=Title', W - 3400, 790);
    PutText('=DocumentNumber', W - 2900, 490);
    PutText('=Revision', W - 950, 490);
    PutText('=SheetNumber', W - 1442, 298);
    PutText('=SheetTotal', W - 1270, 298);
    PutText('=DrawnBy', W - 1200, 198);
    SchServer.ProcessControl.PostProcess(Doc, '');
    Doc.GraphicallyInvalidate;
    SaveDoc(Base + Sheets[i]);
end;
ResultText := IntToStr(nSet) + ' parameters set, ' + IntToStr(nAdd) + ' texts added';
Sheets.Free;
Titles.Free;

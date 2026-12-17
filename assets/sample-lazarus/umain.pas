unit UMain;

{ Small Lazarus app to try the skill. It has ONE bug on purpose: a negative price is accepted. }

{$mode objfpc}{$H+}

interface

uses
  Classes, SysUtils, Forms, Controls, StdCtrls, Dialogs, Grids, Menus, ComCtrls;

type
  TMainForm = class(TForm)
    BtnNew: TButton;
    BtnSave: TButton;
    CbUnit: TComboBox;
    CkActive: TCheckBox;
    EdName: TEdit;
    EdPrice: TEdit;
    Grid: TStringGrid;
    LbName: TLabel;
    LbPrice: TLabel;
    LbUnit: TLabel;
    MainMenu: TMainMenu;
    MiAbout: TMenuItem;
    MiHelp: TMenuItem;
    Status: TStatusBar;
    procedure BtnNewClick(Sender: TObject);
    procedure BtnSaveClick(Sender: TObject);
    procedure FormCreate(Sender: TObject);
    procedure MiAboutClick(Sender: TObject);
  private
    procedure LoadGrid;
    function DataFile: string;
  end;

var
  MainForm: TMainForm;

implementation

{$R *.lfm}

function TMainForm.DataFile: string;
begin
  Result := ExtractFilePath(ParamStr(0)) + 'products.csv';
end;

procedure TMainForm.LoadGrid;
var
  L, P: TStringList;
  I, J: Integer;
begin
  L := TStringList.Create;
  P := TStringList.Create;
  try
    if FileExists(DataFile) then L.LoadFromFile(DataFile);
    P.Delimiter := ';';
    P.StrictDelimiter := True;
    Grid.RowCount := L.Count + 1;
    for I := 0 to L.Count - 1 do
    begin
      P.DelimitedText := L[I];
      for J := 0 to 3 do Grid.Cells[J, I + 1] := P[J];
    end;
    Status.SimpleText := Format('%d products', [L.Count]);
  finally
    P.Free;
    L.Free;
  end;
end;

procedure TMainForm.FormCreate(Sender: TObject);
begin
  LoadGrid;
end;

procedure TMainForm.BtnNewClick(Sender: TObject);
begin
  EdName.Clear;
  EdPrice.Clear;
  CbUnit.ItemIndex := -1;
  CkActive.Checked := True;
  EdName.SetFocus;
end;

procedure TMainForm.BtnSaveClick(Sender: TObject);
var
  L: TStringList;
  Price: Double;
  F: TFormatSettings;
begin
  if Trim(EdName.Text) = '' then
  begin
    MessageDlg('Products', 'Fill in the name.', mtWarning, [mbOK], 0);
    Exit;
  end;
  F := DefaultFormatSettings;
  F.DecimalSeparator := '.';
  if not TryStrToFloat(EdPrice.Text, Price, F) then   // the bug: nothing refuses a negative price
  begin
    MessageDlg('Products', 'The price is not a number.', mtWarning, [mbOK], 0);
    Exit;
  end;
  L := TStringList.Create;
  try
    if FileExists(DataFile) then L.LoadFromFile(DataFile);
    L.Add(Format('%s;%s;%s;%s', [Trim(EdName.Text), CbUnit.Text, FormatFloat('0.00', Price, F), BoolToStr(CkActive.Checked, 'Yes', 'No')]));
    L.SaveToFile(DataFile);
  finally
    L.Free;
  end;
  LoadGrid;
end;

procedure TMainForm.MiAboutClick(Sender: TObject);
begin
  ShowMessage('Sample Products, made with Lazarus.');
end;

end.

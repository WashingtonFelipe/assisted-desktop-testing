program products;

{$mode objfpc}{$H+}

uses
  Interfaces, Forms, UMain;

{$R *.res}

begin
  RequireDerivedFormResource := True;
  Application.Title := 'Sample Products';
  Application.Scaled := True;
  Application.Initialize;
  Application.CreateForm(TMainForm, MainForm);
  Application.Run;
end.

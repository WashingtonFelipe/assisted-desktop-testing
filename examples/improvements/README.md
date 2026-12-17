# Suggestions, shown in code

`adt.py suggest` shows what would make a project easier to test. It changes nothing. Below is what each suggestion looks like after a yes. Each one was applied to a copy of a sample app and the test ran again.

## 1. Delphi: a fixed number for each field

**Evidence:** 17 steps had to find the field by its position on the screen. A new field would break the test.

```pascal
procedure TestId(AField: TWinControl; AId: Integer);
begin
  SetWindowLong(AField.Handle, GWL_ID, AId);
end;

// when the screen opens
TestId(EdName, 101);
TestId(EdEmail, 102);
```

| Step before | Step after |
|---|---|
| `{"target": {"class": "TEdit", "index": 1}}` | `{"target": {"id": "102"}}` |

If the app creates the window of the field again, call it again. Lazarus uses the same code and was tested too.

## 2. Delphi: a total the test can read

**Evidence:** the total was drawn, so it had to be read in the picture.

```pascal
// the panel does not draw its Caption: only the test reads it
PnlList.Caption := Format('People: %d', [Repository.Count]);
```

| Check before | Check after |
|---|---|
| `{"action": "check", "text": "11", "seen": "11"}` | `{"action": "check", "target": {"text": "People: 11"}}` |

## 3. C#: the rule outside the click, with its own test

**Evidence:** the project had no automatic test, and the rule lived inside the button.

```csharp
// before, inside the click of Save
if (edName.Text.Trim() == "") { MessageBox.Show("Fill in the name."); return; }

// after: the rule alone
public static class CustomerRules
{
    public static string Validate(string name)
    {
        return string.IsNullOrWhiteSpace(name) ? "Fill in the name." : null;
    }
}

// and its test, which needs no screen
Check("empty name",       "",             "Fill in the name.");
Check("name with spaces", "   ",          "Fill in the name.");
Check("name filled in",   "Mary Example", null);
```

The rule was then broken on purpose, accepting spaces. The test failed, as it should.

## 4. Back end: the same refusal as the screen

**Evidence:** the page refused quantity zero, and the back end accepted it.

```python
if not order.get('quantity', 0) > 0:
    return self.answer(400, {'error': 'Quantity must be greater than zero.'})
```

| Request with quantity 0 | Before | After |
|---|---|---|
| Answer | 201, order created | 400, refused |

## Português

O comando `suggest` mostra o que deixaria o projeto mais fácil de testar e não altera nada. Aqui está como cada sugestão fica no código, depois do seu sim: número fixo para cada campo (Delphi e Lazarus), total que o teste consegue ler (Delphi), regra separada do clique com teste próprio (C#) e a mesma recusa da tela no backend. Cada uma foi aplicada em uma cópia e testada de novo.

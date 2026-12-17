// Small app to try the skill:
//   C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /target:winexe SampleOrders.cs
// It has ONE bug on purpose: discounts above 10% are ignored.
using System;
using System.Globalization;
using System.Windows.Forms;

static class SampleOrders
{
    [STAThread]
    static void Main()
    {
        Application.EnableVisualStyles();
        var f = new Form { Text = "Sample Orders", Width = 420, Height = 260 };
        int y = 15;
        Func<string, string, TextBox> field = (label, value) =>
        {
            f.Controls.Add(new Label { Text = label, Left = 15, Top = y + 3, Width = 110 });
            var t = new TextBox { Left = 130, Top = y, Width = 120, Text = value };
            f.Controls.Add(t);
            y += 35;
            return t;
        };
        var quantity = field("Quantity", "1");
        var price = field("Unit price", "10.00");
        var discount = field("Discount %", "0");
        var total = field("Total", "");
        total.ReadOnly = true;
        var calculate = new Button { Text = "&Calculate", Left = 130, Top = y, Width = 120 };
        var delete = new Button { Text = "&Delete order", Left = 260, Top = y, Width = 120 };
        calculate.Click += (s, e) =>
        {
            var c = CultureInfo.InvariantCulture;
            decimal q;
            if (!decimal.TryParse(quantity.Text, NumberStyles.Any, c, out q) || q <= 0)
            {
                MessageBox.Show(f, "Quantity must be greater than zero.", "Sample Orders - warning");
                return;
            }
            decimal p = decimal.Parse(price.Text, c), d = decimal.Parse(discount.Text, c);
            if (d > 10) d = 0; // the bug
            total.Text = (q * p * (1 - d / 100)).ToString("0.00", c);
        };
        delete.Click += (s, e) => { total.Text = "DELETED"; };
        f.Controls.Add(calculate);
        f.Controls.Add(delete);
        Application.Run(f);
    }
}

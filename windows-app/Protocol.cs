// ============================================================================
//  Chargenprotokoll: Datei lesen, prüfen (SHA-256-Kette), auswerten, drucken, CSV
//  Format: siehe firmware/src/charge_format.h
// ============================================================================
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Printing;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;

namespace HonigUpdater
{
    public class ChargeRecord
    {
        public uint T; public int Nominal; public float Dev; public float Tare; public int Type; public int Flags;
        public float Fill => Nominal + Dev;
        public bool IsControl => (Flags & 0x01) != 0;
        public string Note()
        {
            var l = new List<string>();
            if ((Flags & 0x01) != 0) l.Add("Kontrolle geeicht");
            if ((Flags & 0x02) != 0) l.Add("Abbruch: unterfüllt");
            if ((Flags & 0x04) != 0) l.Add("Abbruch: überfüllt");
            if ((Flags & 0x08) != 0) l.Add("über Grenze");
            if ((Flags & 0x10) != 0) l.Add("nicht eingelernt");
            return string.Join(", ", l);
        }
        public string Code()
        {
            var l = new List<string>();
            if ((Flags & 0x01) != 0) l.Add("K");
            if ((Flags & 0x02) != 0) l.Add("AU");
            if ((Flags & 0x04) != 0) l.Add("AÜ");
            if ((Flags & 0x08) != 0) l.Add("G");
            if ((Flags & 0x10) != 0) l.Add("T");
            return string.Join(" ", l);
        }
    }

    public class ChargeFile
    {
        public const uint Magic = 0x31474843;
        public int Id, Version;
        public uint TStart, TEnd;
        public string Lot, Product, CtrlScale, Fw;
        public string[] TypeNames = new string[5];
        public float HobbockStart, TolTop;
        public bool Closed, Exported, TimeValid;
        public byte[] PrevHash = new byte[32], Hash = new byte[32];
        public List<ChargeRecord> Records = new List<ChargeRecord>();
        public byte[] Raw;
        public bool HashOk;              // gespeicherter Hash passt zum Inhalt
        public string ChainState = "";   // Ergebnis der Kettenprüfung

        static string Str(byte[] b, int off, int len)
        {
            int n = 0; while (n < len && b[off + n] != 0) n++;
            return Encoding.UTF8.GetString(b, off, n);
        }

        public static ChargeFile Parse(byte[] b)
        {
            if (b.Length < 256 || BitConverter.ToUInt32(b, 0) != Magic) throw new Exception("Keine Chargendatei");
            var c = new ChargeFile { Raw = b };
            c.Version = BitConverter.ToUInt16(b, 4);
            c.Id = BitConverter.ToUInt16(b, 6);
            c.TStart = BitConverter.ToUInt32(b, 8);
            c.TEnd = BitConverter.ToUInt32(b, 12);
            c.Lot = Str(b, 16, 24);
            c.Product = Str(b, 40, 16);
            c.CtrlScale = Str(b, 56, 40);
            c.Fw = Str(b, 96, 16);
            for (int i = 0; i < 5; i++) c.TypeNames[i] = Str(b, 112 + i * 12, 12);
            c.HobbockStart = BitConverter.ToSingle(b, 172);
            c.TolTop = BitConverter.ToSingle(b, 176);
            c.Closed = b[180] != 0; c.Exported = b[181] != 0; c.TimeValid = b[182] != 0;
            Array.Copy(b, 184, c.PrevHash, 0, 32);
            Array.Copy(b, 216, c.Hash, 0, 32);
            for (int o = 256; o + 12 <= b.Length; o += 12)
            {
                c.Records.Add(new ChargeRecord
                {
                    T = BitConverter.ToUInt32(b, o),
                    Nominal = BitConverter.ToUInt16(b, o + 4),
                    Dev = BitConverter.ToInt16(b, o + 6) / 10f,
                    Tare = BitConverter.ToUInt16(b, o + 8) / 10f,
                    Type = b[o + 10],
                    Flags = b[o + 11],
                });
            }
            if (c.Closed)
            {
                var copy = (byte[])b.Clone();
                for (int i = 216; i < 248; i++) copy[i] = 0;
                copy[181] = 0;
                using (var sha = SHA256.Create()) c.HashOk = sha.ComputeHash(copy).SequenceEqual(c.Hash);
            }
            return c;
        }

        public string TypeName(int t) => t >= 0 && t < 5 && TypeNames[t].Length > 0 ? TypeNames[t] : "Typ " + (t + 1);
        public static string Hex(byte[] h) => string.Concat(h.Select(x => x.ToString("X2")));
        public static bool IsZero(byte[] h) => h.All(x => x == 0);

        // Prüft Hash jeder Charge und die Kette zur Vorgängerin
        public static void CheckChain(IList<ChargeFile> all)
        {
            var byId = all.GroupBy(c => c.Id).ToDictionary(g => g.Key, g => g.First());
            foreach (var c in all)
            {
                if (!c.Closed) { c.ChainState = "läuft noch – Prüfsumme erst nach Abschluss"; continue; }
                if (!c.HashOk) { c.ChainState = "PRÜFSUMME FALSCH – Datei verändert!"; continue; }
                if (IsZero(c.PrevHash)) { c.ChainState = c.Id == 1 ? "Prüfsumme gültig · erste Charge" : "Prüfsumme gültig · ohne Vorgänger-Bezug"; continue; }
                if (byId.TryGetValue(c.Id - 1, out var p))
                    c.ChainState = p.Hash.SequenceEqual(c.PrevHash) ? "Prüfsumme gültig · Kette lückenlos"
                                                                      : "KETTE UNTERBROCHEN – Vorgänger passt nicht!";
                else c.ChainState = "Prüfsumme gültig · Vorgänger nicht im Archiv";
            }
        }

        public static DateTime? Local(uint t) => t < 1767225600 ? (DateTime?)null : DateTimeOffset.FromUnixTimeSeconds(t).LocalDateTime;
        public static string Fmt(uint t, bool time = true)
        {
            var d = Local(t);
            return d == null ? "–" : d.Value.ToString(time ? "dd.MM.yyyy HH:mm" : "dd.MM.yyyy");
        }
        public string FileName => $"{Id:00000}_{Safe(Lot)}.chg";
        static string Safe(string s) => new string(s.Select(ch => char.IsLetterOrDigit(ch) || ch == '-' || ch == '_' ? ch : '_').ToArray());
    }

    // --------------------------------------------------------- Auswertung --
    public class Group
    {
        public int Nominal, Type;
        public List<ChargeRecord> Auto = new List<ChargeRecord>(), Ctrl = new List<ChargeRecord>();
        public float Tu1 => Rules.Tu1(Nominal);
        public float Tu2 => 2 * Tu1;
        public int N => Auto.Count;
        public double Mean => N > 0 ? Auto.Average(r => r.Fill) : 0;
        public double Sd => N > 1 ? Math.Sqrt(Auto.Sum(r => Math.Pow(r.Fill - Mean, 2)) / (N - 1)) : 0;
        public double TareMean => N > 0 ? Auto.Average(r => r.Tare) : 0;
        public int Minus => Auto.Count(r => r.Dev < 0);
        public int OverTu1 => Auto.Count(r => r.Dev < -Tu1);
        public int OverTu2 => Auto.Count(r => r.Dev < -Tu2);
        public int Aborts => Auto.Count(r => (r.Flags & 0x06) != 0);
        public int OverLimit => Auto.Count(r => (r.Flags & 0x08) != 0);
        public bool MeanOk => N == 0 || Mean >= Nominal;
        public bool Tu1Ok => OverTu1 * 100 <= 2 * N;
        public bool Tu2Ok => OverTu2 == 0;
        public double CMean => Ctrl.Count > 0 ? Ctrl.Average(r => r.Fill) : 0;
        public bool CtrlOk => Ctrl.Count == 0 || (CMean >= Nominal && !Ctrl.Any(r => r.Dev < -Tu2) && Ctrl.Count(r => r.Dev < -Tu1) * 100 <= 2 * Ctrl.Count);
        public bool Ok => MeanOk && Tu1Ok && Tu2Ok && CtrlOk;
    }

    public static class Rules
    {
        // zulässige Minusabweichung nach § 9 Abs. 3 FPackV
        public static float Tu1(float qn)
        {
            if (qn <= 50) return 0.09f * qn;
            if (qn <= 100) return 4.5f;
            if (qn <= 200) return 0.045f * qn;
            if (qn <= 300) return 9f;
            if (qn <= 500) return 0.03f * qn;
            if (qn <= 1000) return 15f;
            return 0.015f * qn;
        }
        public const int Bins = 18;
        public static int Bin(float dev)
        {
            if (dev < -3f) return 0;
            int b = 1 + (int)Math.Floor((dev + 3f) / 0.5f);
            return Math.Min(b, Bins - 1);
        }
        public static List<Group> Groups(ChargeFile c)
        {
            var g = new List<Group>();
            foreach (var r in c.Records)
            {
                var x = g.FirstOrDefault(q => q.Nominal == r.Nominal && q.Type == r.Type);
                if (x == null) { x = new Group { Nominal = r.Nominal, Type = r.Type }; g.Add(x); }
                (r.IsControl ? x.Ctrl : x.Auto).Add(r);
            }
            return g.OrderByDescending(q => q.Nominal).ThenBy(q => q.Type).ToList();
        }
        public static int[] Histogram(ChargeFile c)
        {
            var h = new int[Bins];
            foreach (var r in c.Records) if (!r.IsControl) h[Bin(r.Dev)]++;
            return h;
        }
    }

    // ------------------------------------------------------------ CSV ------
    public static class Csv
    {
        static readonly CultureInfo De = CultureInfo.GetCultureInfo("de-DE");
        static string Q(string s) => "\"" + (s ?? "").Replace("\"", "\"\"") + "\"";
        public static void Write(string path, IEnumerable<ChargeFile> charges)
        {
            var sb = new StringBuilder();
            sb.AppendLine("Charge Nr;Losnummer;Erzeugnis;Glas Nr;Datum;Uhrzeit;Nennfüllmenge g;Füllmenge g;Abweichung g;Tara g;Glastyp;Art;Hinweis");
            foreach (var c in charges)
            {
                int i = 0;
                foreach (var r in c.Records)
                {
                    i++;
                    var d = ChargeFile.Local(r.T);
                    sb.Append(c.Id).Append(';').Append(Q(c.Lot)).Append(';').Append(Q(c.Product)).Append(';').Append(i).Append(';')
                      .Append(d?.ToString("dd.MM.yyyy") ?? "").Append(';').Append(d?.ToString("HH:mm:ss") ?? "").Append(';')
                      .Append(r.Nominal).Append(';').Append(r.Fill.ToString("0.0", De)).Append(';').Append(r.Dev.ToString("0.0", De)).Append(';')
                      .Append(r.IsControl ? "" : r.Tare.ToString("0.0", De)).Append(';').Append(Q(c.TypeName(r.Type))).Append(';')
                      .Append(r.IsControl ? "Kontrollwägung (geeicht)" : "Abfüller").Append(';').Append(Q(r.Note())).AppendLine();
                }
            }
            File.WriteAllText(path, sb.ToString(), new UTF8Encoding(true));
        }
    }

    // --------------------------------------------------------- Ausdruck ----
    // Zeichnet in Einheiten von 1/100 Zoll (wie der Drucker). A4 = 827 × 1169.
    public class Report
    {
        public string Company = "";
        public bool WithSingles = true;
        readonly List<ChargeFile> charges;
        readonly List<(ChargeFile c, int part)> pages = new List<(ChargeFile, int)>();
        const int RowsPerSinglePage = 2 * 66;
        int pageIdx;

        static readonly Color Ink = Color.FromArgb(30, 30, 30), Dim = Color.FromArgb(105, 105, 105),
            Line = Color.FromArgb(200, 200, 200), Under = Color.FromArgb(196, 52, 40), Good = Color.FromArgb(46, 139, 87),
            Over = Color.FromArgb(214, 140, 0), Honey = Color.FromArgb(242, 169, 0), Shade = Color.FromArgb(245, 241, 232);

        public Report(IEnumerable<ChargeFile> c)
        {
            charges = c.ToList();
        }

        void Layout()
        {
            pages.Clear();
            foreach (var c in charges)
            {
                pages.Add((c, 0));
                if (WithSingles)
                    for (int i = 0; i * RowsPerSinglePage < c.Records.Count; i++) pages.Add((c, i + 1));
            }
        }

        public int PageCount { get { Layout(); return pages.Count; } }

        public PrintDocument Document()
        {
            var doc = new PrintDocument { DocumentName = "Chargenprotokoll" };
            doc.DefaultPageSettings.Margins = new Margins(0, 0, 0, 0);
            doc.BeginPrint += (s, e) => { Layout(); pageIdx = 0; };
            doc.PrintPage += (s, e) =>
            {
                var b = e.PageBounds;
                var g = e.Graphics;
                g.TranslateTransform(-e.PageSettings.HardMarginX, -e.PageSettings.HardMarginY);
                DrawPage(g, pageIdx, b.Width, b.Height);
                pageIdx++;
                e.HasMorePages = pageIdx < pages.Count;
            };
            return doc;
        }

        public Bitmap RenderPage(int i)
        {
            Layout();
            var bmp = new Bitmap(827, 1169);
            bmp.SetResolution(100, 100);
            using (var g = Graphics.FromImage(bmp))
            {
                g.Clear(Color.White);
                g.PageUnit = GraphicsUnit.Display;
                DrawPage(g, i, 827, 1169);
            }
            return bmp;
        }

        public void DrawPage(Graphics g, int i, float W, float H)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
            var (c, part) = pages[i];
            float L = 60, R = W - 60;
            Footer(g, c, i, L, R, H);
            if (part == 0) Summary(g, c, L, R);
            else Singles(g, c, part, L, R);
        }

        static Font F(float pt, FontStyle s = FontStyle.Regular) => new Font("Segoe UI", pt, s, GraphicsUnit.Point);
        static void T(Graphics g, string s, Font f, Color c, float x, float y, float w = 0, StringAlignment a = StringAlignment.Near)
        {
            using (var br = new SolidBrush(c))
            using (var sf = new StringFormat { Alignment = a, Trimming = StringTrimming.EllipsisCharacter, FormatFlags = StringFormatFlags.NoWrap })
            {
                if (w > 0) g.DrawString(s, f, br, new RectangleF(x, y, w, 40), sf);
                else g.DrawString(s, f, br, x, y);
            }
        }
        static void HLine(Graphics g, float x1, float x2, float y, Color c, float w = 1)
        {
            using (var p = new Pen(c, w)) g.DrawLine(p, x1, y, x2, y);
        }

        void Footer(Graphics g, ChargeFile c, int i, float L, float R, float H)
        {
            using (var f = F(7.5f))
            {
                HLine(g, L, R, H - 58, Line);
                T(g, $"Chargenprotokoll {c.Lot} · gedruckt {DateTime.Now:dd.MM.yyyy HH:mm} · HonigUpdater", f, Dim, L, H - 52);
                T(g, $"Seite {i + 1} von {pages.Count}", f, Dim, R - 200, H - 52, 200, StringAlignment.Far);
            }
        }

        void Summary(Graphics g, ChargeFile c, float L, float R)
        {
            float y = 50;
            using (var f = F(18, FontStyle.Bold)) T(g, "Chargenprotokoll Honig", f, Ink, L, y);
            using (var f = F(9)) T(g, "Füllmengenkontrolle für Fertigpackungen gleicher Nennfüllmenge (§§ 9, 41 FPackV)", f, Dim, L, y + 34);
            if (!string.IsNullOrWhiteSpace(Company))
                using (var f = F(8.5f))
                {
                    var lines = Company.Replace("\r", "").Split('\n');
                    for (int k = 0; k < lines.Length && k < 5; k++) T(g, lines[k], f, Ink, R - 260, y + 2 + k * 15, 260, StringAlignment.Far);
                }
            y += 70;
            using (var hb = new SolidBrush(Honey)) g.FillRectangle(hb, L, y, R - L, 3);
            y += 14;

            var groups = Rules.Groups(c);
            var auto = c.Records.Where(r => !r.IsControl).ToList();
            double kg = auto.Sum(r => r.Fill) / 1000.0;
            var kv = new List<(string, string)>
            {
                ("Losnummer", c.Lot),
                ("Erzeugnis", c.Product),
                ("Charge Nr.", c.Id.ToString()),
                ("Abfüllzeitraum", ChargeFile.Fmt(c.TStart) + "  bis  " + (c.Closed ? ChargeFile.Fmt(c.TEnd) : "läuft noch")),
                ("Abgefüllt", $"{auto.Count} Gläser · {kg:0.00} kg  (Hobbock {c.HobbockStart / 1000:0.0} kg)"),
                ("Abfüllgerät", $"Honigabfüller, Firmware {c.Fw} – Füllmengen der internen Waage (nicht geeicht, Prozesswerte)"),
                ("Kontrollwaage", string.IsNullOrEmpty(c.CtrlScale) ? "– nicht eingetragen –" : c.CtrlScale + " (geeicht)"),
                ("Datenprüfung", c.ChainState + (c.Closed ? "  ·  SHA-256 " + ChargeFile.Hex(c.Hash).Substring(0, 16) + "…" : "")),
            };
            using (var fk = F(9)) using (var fv = F(9, FontStyle.Bold))
                foreach (var (k, v) in kv)
                {
                    T(g, k, fk, Dim, L, y);
                    var col = v.Contains("FALSCH") || v.Contains("UNTERBROCHEN") ? Under : Ink;
                    T(g, v, fv, col, L + 120, y, R - L - 120);
                    y += 19;
                }
            if (!c.TimeValid)
                using (var f = F(8.5f, FontStyle.Bold)) { T(g, "Hinweis: Uhr des Geräts war bei Chargenbeginn nicht gestellt.", f, Under, L, y); y += 18; }

            // --- Auswertung je Gruppe
            y += 12;
            using (var f = F(11, FontStyle.Bold)) T(g, "Auswertung je Nennfüllmenge und Glastyp", f, Ink, L, y);
            y += 24;
            string[] head = { "Nennf.", "Glas", "Tara Ø", "Anzahl", "Mittelwert", "Std.-abw.", "Min", "Max", "< Nenn", "> TU1", "> TU2", "Ergebnis" };
            float[] w = { 62, 64, 50, 48, 64, 56, 52, 52, 46, 54, 44, 0 };
            w[11] = R - L - w.Take(11).Sum();
            float x;
            using (var sb = new SolidBrush(Shade)) g.FillRectangle(sb, L, y - 2, R - L, 20);
            using (var f = F(7.5f, FontStyle.Bold))
            {
                x = L; for (int k = 0; k < head.Length; k++) { T(g, head[k], f, Dim, x + 3, y + 1, w[k] - 4, k >= 2 && k <= 10 ? StringAlignment.Far : StringAlignment.Near); x += w[k]; }
            }
            y += 22;
            bool allOk = true;
            using (var f = F(8.5f)) using (var fb = F(8.5f, FontStyle.Bold))
                foreach (var gr in groups.Where(q => q.N > 0))
                {
                    allOk &= gr.Ok;
                    string[] v =
                    {
                        gr.Nominal + " g", c.TypeName(gr.Type), gr.TareMean.ToString("0.0"), gr.N.ToString(), gr.Mean.ToString("0.0"),
                        gr.Sd.ToString("0.00"), gr.Auto.Min(r => r.Fill).ToString("0.0"), gr.Auto.Max(r => r.Fill).ToString("0.0"),
                        gr.Minus.ToString(), $"{gr.OverTu1} ({gr.Tu1:0.#} g)", gr.OverTu2.ToString(),
                        gr.Ok ? "✓ erfüllt" : "✗ NICHT erfüllt"
                    };
                    x = L;
                    for (int k = 0; k < v.Length; k++)
                    {
                        T(g, v[k], k == 11 ? fb : f, k == 11 ? (gr.Ok ? Good : Under) : Ink, x + 3, y, w[k] - 4, k >= 2 && k <= 10 ? StringAlignment.Far : StringAlignment.Near);
                        x += w[k];
                    }
                    y += 18; HLine(g, L, R, y - 2, Line);
                }
            if (!groups.Any(q => q.N > 0)) using (var f = F(9)) { T(g, "Keine Gläser in dieser Charge.", f, Dim, L, y); y += 18; }

            // --- Kontrollwägungen
            var cg = groups.Where(q => q.Ctrl.Count > 0).ToList();
            y += 10;
            using (var f = F(11, FontStyle.Bold)) T(g, "Kontrollwägungen mit geeichter Waage", f, Ink, L, y);
            y += 24;
            if (cg.Count == 0)
            {
                using (var f = F(8.5f)) T(g, "Keine Kontrollwägungen eingetragen.", f, Under, L, y);
                y += 20;
            }
            else
                using (var f = F(8.5f))
                    foreach (var gr in cg)
                    {
                        allOk &= gr.CtrlOk;
                        string s = $"{gr.Nominal} g {c.TypeName(gr.Type)}:  {gr.Ctrl.Count} Gläser  ·  Mittelwert {gr.CMean:0.0} g  ·  Min {gr.Ctrl.Min(r => r.Fill):0.0} g  ·  Max {gr.Ctrl.Max(r => r.Fill):0.0} g  ·  "
                                 + (gr.CtrlOk ? "erfüllt" : "NICHT erfüllt");
                        T(g, s, f, gr.CtrlOk ? Ink : Under, L, y, R - L);
                        y += 18;
                    }

            // --- Diagramm
            y += 12;
            using (var f = F(11, FontStyle.Bold)) T(g, "Verteilung der Abweichung von der Nennfüllmenge", f, Ink, L, y);
            y += 26;
            y = Histogram(g, Rules.Histogram(c), L, R, y, 190);

            // --- Ergebnis
            y += 16;
            var box = new RectangleF(L, y, R - L, 58);
            using (var p = new Pen(allOk ? Good : Under, 2)) g.DrawRectangle(p, box.X, box.Y, box.Width, box.Height);
            using (var f = F(11, FontStyle.Bold))
                T(g, allOk ? "Ergebnis: Anforderungen nach § 9 FPackV erfüllt" : "Ergebnis: Anforderungen nach § 9 FPackV NICHT erfüllt",
                  f, allOk ? Good : Under, L + 10, y + 6);
            using (var f = F(7.5f))
            {
                T(g, "Geprüft: Mittelwert ≥ Nennfüllmenge · zulässige Minusabweichung (TU1) bei höchstens 2 % der Gläser überschritten ·", f, Dim, L + 10, y + 28);
                T(g, "keine Füllmenge unter Nennfüllmenge − 2 × TU1 · Abbrüche wurden von Hand geprüft (siehe Einzelwerte, Spalte Hinweis).", f, Dim, L + 10, y + 41);
            }
            y += 80;

            int aborts = groups.Sum(q => q.Aborts);
            using (var f = F(8.5f))
            {
                if (aborts > 0) { T(g, $"Abgebrochene Füllungen: {aborts} – Verbleib/Nachbesserung: ______________________________________", f, Ink, L, y); y += 24; }
                y += 16;
                HLine(g, L, L + 230, y, Ink); HLine(g, L + 290, L + 520, y, Ink);
                T(g, "Datum", f, Dim, L, y + 4); T(g, "Unterschrift", f, Dim, L + 290, y + 4);
            }
        }

        float Histogram(Graphics g, int[] h, float L, float R, float y, float H)
        {
            float axisW = 34, plotL = L + axisW, plotW = R - plotL, bw = plotW / Rules.Bins;
            int mx = Math.Max(1, h.Max());
            int step = mx <= 5 ? 1 : (int)Math.Ceiling(mx / 4.0);
            using (var f = F(7)) using (var pen = new Pen(Color.FromArgb(225, 225, 225), 1))
                for (int v = 0; v <= mx; v += step)
                {
                    float yy = y + H - v * H / mx;
                    g.DrawLine(pen, plotL, yy, R, yy);
                    T(g, v.ToString(), f, Dim, L, yy - 7, axisW - 6, StringAlignment.Far);
                }
            for (int i = 0; i < Rules.Bins; i++)
            {
                if (h[i] == 0) continue;
                float bh = Math.Max(2, h[i] * H / mx);
                var col = i <= 6 ? Under : i <= 12 ? Good : Over;
                var rc = new RectangleF(plotL + i * bw + 1, y + H - bh, bw - 2, bh);
                using (var br = new SolidBrush(col)) g.FillRectangle(br, rc);
                if (i <= 6)   // unter Nenn: zusätzlich schraffiert (Schwarzweißdruck)
                    using (var hb = new HatchBrush(HatchStyle.WideUpwardDiagonal, Color.FromArgb(120, 255, 255, 255), Color.Transparent))
                        g.FillRectangle(hb, rc);
                using (var f = F(7)) T(g, h[i].ToString(), f, Ink, plotL + i * bw, y + H - bh - 13, bw, StringAlignment.Center);
            }
            // Null-Linie = Nennfüllmenge
            using (var p = new Pen(Ink, 1.5f) { DashStyle = DashStyle.Dash }) g.DrawLine(p, plotL + 7 * bw, y - 4, plotL + 7 * bw, y + H);
            HLine(g, plotL, R, y + H, Ink);
            string[] lab = { "", "−3", "−2,5", "−2", "−1,5", "−1", "−0,5", "0", "+0,5", "+1", "+1,5", "+2", "+2,5", "+3", "+3,5", "+4", "+4,5", "≥ +5" };
            using (var f = F(6.5f))
                for (int i = 0; i < Rules.Bins; i++)
                {
                    float lx = i == 0 || i == Rules.Bins - 1 ? plotL + i * bw : plotL + i * bw - bw / 2;
                    T(g, lab[i], f, Dim, lx, y + H + 3, bw, StringAlignment.Center);
                }
            y += H + 20;
            using (var f = F(7.5f))
            {
                float lx = plotL;
                void Key(Color c2, string s, bool hatch)
                {
                    var rc = new RectangleF(lx, y + 3, 10, 10);
                    using (var br = new SolidBrush(c2)) g.FillRectangle(br, rc);
                    if (hatch) using (var hb = new HatchBrush(HatchStyle.WideUpwardDiagonal, Color.FromArgb(120, 255, 255, 255), Color.Transparent)) g.FillRectangle(hb, rc);
                    T(g, s, f, Ink, lx + 14, y);
                    lx += 14 + g.MeasureString(s, f).Width + 18;
                }
                Key(Under, "unter Nennfüllmenge", true);
                Key(Good, "0 bis +3 g", false);
                Key(Over, "mehr als +3 g", false);
                T(g, "Abweichung in g  (gestrichelt = Nennfüllmenge)", f, Dim, R - 240, y, 240, StringAlignment.Far);
            }
            return y + 18;
        }

        void Singles(Graphics g, ChargeFile c, int part, float L, float R)
        {
            float y = 50;
            using (var f = F(12, FontStyle.Bold)) T(g, $"Einzelwerte · Charge {c.Lot} · {c.Product}", f, Ink, L, y);
            using (var f = F(7)) T(g, "Füllmengen in g (Abfüller-Waage) · Hinweis: K = Kontrollwägung geeichte Waage · AU = Abbruch unterfüllt · AÜ = Abbruch überfüllt · G = über Überfüll-Grenze · T = Glas nicht eingelernt", f, Dim, L, y + 24, R - L);
            y += 46;
            int start = (part - 1) * RowsPerSinglePage;
            var rows = c.Records.Skip(start).Take(RowsPerSinglePage).ToList();
            float colW = (R - L - 20) / 2;
            string[] head = { "Nr", "Zeit", "Nenn", "Füllm.", "Abw.", "Tara", "Glas", "Hinw." };
            float[] w = { 28, 62, 32, 42, 36, 38, 0, 40 };
            w[6] = colW - w.Sum();
            for (int col = 0; col < 2; col++)
            {
                float x0 = L + col * (colW + 20), yy = y;
                using (var sb = new SolidBrush(Shade)) g.FillRectangle(sb, x0, yy - 2, colW, 16);
                using (var f = F(6.5f, FontStyle.Bold))
                {
                    float x = x0;
                    for (int k = 0; k < head.Length; k++) { T(g, head[k], f, Dim, x + 2, yy, w[k] - 3, k >= 2 && k <= 5 ? StringAlignment.Far : StringAlignment.Near); x += w[k]; }
                }
                yy += 17;
                using (var f = F(6.5f))
                    for (int r = 0; r < RowsPerSinglePage / 2; r++)
                    {
                        int idx = col * (RowsPerSinglePage / 2) + r;
                        if (idx >= rows.Count) break;
                        var rec = rows[idx];
                        var d = ChargeFile.Local(rec.T);
                        string[] v =
                        {
                            (start + idx + 1).ToString(), d?.ToString("dd.MM. HH:mm") ?? "–", rec.Nominal.ToString(),
                            rec.Fill.ToString("0.0"), rec.Dev.ToString("+0.0;−0.0;0.0"), rec.IsControl ? "" : rec.Tare.ToString("0.0"),
                            c.TypeName(rec.Type), rec.Code()
                        };
                        float x = x0;
                        var col2 = rec.Dev < 0 && !rec.IsControl ? Under : Ink;
                        for (int k = 0; k < v.Length; k++) { T(g, v[k], f, k == 4 ? col2 : Ink, x + 2, yy, w[k] - 3, k >= 2 && k <= 5 ? StringAlignment.Far : StringAlignment.Near); x += w[k]; }
                        yy += 14.2f;
                    }
            }
        }
    }
}

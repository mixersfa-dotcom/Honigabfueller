// ============================================================================
//  HonigUpdater – Firmware-Update und Chargenprotokoll für den Honigabfüller
//  Update: neueste firmware.bin aus GitHub holen -> Gerät im Netz suchen ->
//          hochladen (Passwort + MD5-Prüfung) -> Gerät startet neu.
//  Protokoll: Chargen vom Gerät holen, im Archiv ablegen (Dokumente\Honigabfueller\Chargen),
//          Prüfsummen-Kette prüfen, ansehen, drucken, als CSV speichern. Stellt die Uhr.
// ============================================================================
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace HonigUpdater
{
    [DataContract] public class DeviceInfo
    {
        [DataMember(Name = "name")] public string Name;
        [DataMember(Name = "version")] public string Version;
        [DataMember(Name = "ip")] public string Ip;
        [DataMember(Name = "mode")] public string Mode;
        [DataMember(Name = "phase")] public int Phase;
        [DataMember(Name = "progress")] public int Progress;
        [DataMember(Name = "time")] public long Time;
        [DataMember(Name = "rtc")] public bool Rtc;
    }

    [DataContract] public class ChargeHead
    {
        [DataMember(Name = "id")] public int Id;
        [DataMember(Name = "lot")] public string Lot;
        [DataMember(Name = "product")] public string Product;
        [DataMember(Name = "start")] public long Start;
        [DataMember(Name = "end")] public long End;
        [DataMember(Name = "n")] public int N;
        [DataMember(Name = "closed")] public bool Closed;
        [DataMember(Name = "exported")] public bool Exported;
    }

    [DataContract] public class GhAsset
    {
        [DataMember(Name = "name")] public string Name;
        [DataMember(Name = "browser_download_url")] public string Url;
        [DataMember(Name = "size")] public long Size;
    }

    [DataContract] public class GhRelease
    {
        [DataMember(Name = "tag_name")] public string Tag;
        [DataMember(Name = "name")] public string Title;
        [DataMember(Name = "published_at")] public string Published;
        [DataMember(Name = "assets")] public List<GhAsset> Assets;
    }

    static class Json
    {
        public static T Parse<T>(string s)
        {
            using (var ms = new MemoryStream(Encoding.UTF8.GetBytes(s)))
                return (T)new DataContractJsonSerializer(typeof(T)).ReadObject(ms);
        }
    }

    // Lädt Daten in Blöcken hoch und meldet den Fortschritt
    class ProgressContent : HttpContent
    {
        readonly byte[] data; readonly Action<int> progress;
        public ProgressContent(byte[] d, Action<int> p) { data = d; progress = p; }
        protected override async Task SerializeToStreamAsync(Stream s, TransportContext c)
        {
            const int chunk = 4096;
            for (int i = 0; i < data.Length; i += chunk)
            {
                int n = Math.Min(chunk, data.Length - i);
                await s.WriteAsync(data, i, n);
                progress((int)((long)(i + n) * 100 / data.Length));
            }
        }
        protected override bool TryComputeLength(out long length) { length = data.Length; return true; }
    }

    /// Sprache der Oberfläche: "de" oder "en". Leer = wie Windows (Deutsch bei deutschem Windows, sonst Englisch).
    static class Lang
    {
        public static bool En;
        public static void Init(string setting)
        {
            En = setting == "en" || (setting != "de" && System.Globalization.CultureInfo.CurrentUICulture.TwoLetterISOLanguageName != "de");
        }
    }

    class Settings
    {
        public string Language = "";
        public string Repo = "mixersfa-dotcom/Honigabfueller";
        public string Password = "honig1234";
        public string ManualIp = "";
        public string Company = "";
        static string Path => System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "HonigUpdater", "settings.txt");
        public static Settings Load()
        {
            var s = new Settings();
            try
            {
                foreach (var line in File.ReadAllLines(Path))
                {
                    int i = line.IndexOf('='); if (i < 0) continue;
                    string k = line.Substring(0, i), v = line.Substring(i + 1);
                    if (k == "repo") s.Repo = v; else if (k == "password") s.Password = v; else if (k == "ip") s.ManualIp = v;
                    else if (k == "lang") s.Language = v;
                    else if (k == "company") s.Company = v.Replace("\\n", "\n");
                }
            }
            catch { }
            return s;
        }
        public void Save()
        {
            try
            {
                Directory.CreateDirectory(System.IO.Path.GetDirectoryName(Path));
                File.WriteAllLines(Path, new[] { "repo=" + Repo, "password=" + Password, "ip=" + ManualIp, "lang=" + Language, "company=" + Company.Replace("\r", "").Replace("\n", "\\n") });
            }
            catch { }
        }
    }

    class MainForm : Form
    {
        static string T(string de, string en) => Lang.En ? en : de;
        readonly Settings cfg = Settings.Load();
        readonly HttpClient http = new HttpClient { Timeout = TimeSpan.FromMinutes(5) };

        TextBox repoBox, pwBox, ipBox, logBox;
        Label releaseLbl;
        ListView devList;
        Button checkBtn, searchBtn, fileBtn, updateBtn;
        CheckBox localChk;
        ProgressBar bar;
        string localFile;
        GhRelease latest;
        byte[] latestBin;

        public MainForm()
        {
            http.DefaultRequestHeaders.ExpectContinue = false;
            Text = T("HONIGWERK Honigabfüller – Update & Chargenprotokoll", "HONIGWERK honey filler – update & batch record");
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }   // Logo aus der .exe für Fenster und Taskleiste
            Font = new Font("Segoe UI", 10f);
            ClientSize = new Size(860, 640);
            MinimumSize = new Size(720, 580);
            BackColor = Color.FromArgb(250, 246, 238);
            StartPosition = FormStartPosition.CenterScreen;

            var honey = Color.FromArgb(242, 169, 0);
            var grid = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(14), ColumnCount = 3, RowCount = 9 };
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 150));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 170));
            var tabs = new TabControl { Dock = DockStyle.Fill };
            var tabUpd = new TabPage(T("Gerät & Update", "Device & update")) { BackColor = BackColor };
            var tabProt = new TabPage(T("Chargenprotokoll", "Batch record")) { BackColor = BackColor };
            tabs.TabPages.Add(tabUpd); tabs.TabPages.Add(tabProt);
            Controls.Add(tabs);
            // Sprachauswahl oben rechts; Wechsel startet die App neu
            var langBar = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 34, FlowDirection = FlowDirection.RightToLeft, Padding = new Padding(8, 4, 8, 0) };
            var langBox = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = 110 };
            langBox.Items.AddRange(new object[] { "Deutsch", "English" });
            langBox.SelectedIndex = Lang.En ? 1 : 0;
            langBox.SelectedIndexChanged += (s, e) =>
            {
                bool en = langBox.SelectedIndex == 1;
                if (en == Lang.En) return;
                cfg.Language = en ? "en" : "de"; SaveCfg();
                Application.Restart(); Environment.Exit(0);
            };
            langBar.Controls.Add(langBox);
            langBar.Controls.Add(new Label { Text = "Sprache / Language", AutoSize = true, Margin = new Padding(0, 6, 6, 0) });
            Controls.Add(langBar);
            tabUpd.Controls.Add(grid);
            BuildProtocolTab(tabProt, honey);

            Label L(string t) => new Label { Text = t, AutoSize = true, Anchor = AnchorStyles.Left, Margin = new Padding(0, 8, 0, 0) };

            // 1) Firmware-Quelle
            grid.Controls.Add(L(T("GitHub-Repo", "GitHub repo")), 0, 0);
            repoBox = new TextBox { Text = cfg.Repo, Dock = DockStyle.Fill };
            grid.Controls.Add(repoBox, 1, 0);
            checkBtn = new Button { Text = T("Neueste Version", "Latest version"), Dock = DockStyle.Fill, Height = 32 };
            checkBtn.Click += async (s, e) => await CheckRelease();
            grid.Controls.Add(checkBtn, 2, 0);

            releaseLbl = new Label { Text = "–", AutoSize = true, ForeColor = Color.DimGray, Margin = new Padding(0, 4, 0, 8) };
            grid.Controls.Add(releaseLbl, 1, 1);

            localChk = new CheckBox { Text = T("Lokale .bin-Datei statt GitHub", "Local .bin file instead of GitHub"), AutoSize = true };
            grid.Controls.Add(localChk, 1, 2);
            fileBtn = new Button { Text = T("Datei wählen …", "Choose file …"), Dock = DockStyle.Fill, Height = 32 };
            fileBtn.Click += (s, e) => PickFile();
            grid.Controls.Add(fileBtn, 2, 2);

            // 2) Gerät
            grid.Controls.Add(L(T("Gerät", "Device")), 0, 3);
            devList = new ListView { View = View.Details, FullRowSelect = true, MultiSelect = false, Dock = DockStyle.Fill, Height = 110, HideSelection = false };
            devList.Columns.Add("Name", 150); devList.Columns.Add(T("Adresse", "Address"), 130); devList.Columns.Add("Version", 110); devList.Columns.Add("Status", 140);
            grid.Controls.Add(devList, 1, 3);
            searchBtn = new Button { Text = T("Im Netz suchen", "Search network"), Dock = DockStyle.Top, Height = 32 };
            searchBtn.Click += async (s, e) => await Discover();
            grid.Controls.Add(searchBtn, 2, 3);

            grid.Controls.Add(L(T("oder IP-Adresse", "or IP address")), 0, 4);
            ipBox = new TextBox { Text = cfg.ManualIp, Dock = DockStyle.Fill };
            grid.Controls.Add(ipBox, 1, 4);

            grid.Controls.Add(L(T("Update-Passwort", "Update password")), 0, 5);
            pwBox = new TextBox { Text = cfg.Password, UseSystemPasswordChar = true, Dock = DockStyle.Fill };
            grid.Controls.Add(pwBox, 1, 5);

            // 3) Update
            updateBtn = new Button { Text = T("Update starten", "Start update"), Dock = DockStyle.Fill, Height = 44, BackColor = honey, FlatStyle = FlatStyle.Flat, Font = new Font("Segoe UI", 12f, FontStyle.Bold) };
            updateBtn.FlatAppearance.BorderSize = 0;
            updateBtn.Click += async (s, e) => await RunUpdate();
            grid.Controls.Add(updateBtn, 1, 6);
            bar = new ProgressBar { Dock = DockStyle.Fill, Height = 22 };
            grid.Controls.Add(bar, 1, 7);

            logBox = new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, Dock = DockStyle.Fill, BackColor = Color.White };
            grid.Controls.Add(logBox, 0, 8);
            grid.SetColumnSpan(logBox, 3);
            grid.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            for (int i = 1; i < 8; i++) grid.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            grid.RowStyles.Add(new RowStyle(SizeType.Percent, 100));

            Log(T("1. Am Honigabfüller: Menü → PC / Update → »Mit PC verbinden«.", "1. On the honey filler: Menu → PC / Update → \"Connect to PC\"."));
            Log(T("2. Hier: »Im Netz suchen«, Gerät auswählen.", "2. Here: \"Search network\", select the device."));
            Log(T("3. »Update starten« – oder im Reiter Chargenprotokoll »Vom Gerät holen«.", "3. \"Start update\" – or in the Batch record tab \"Fetch from device\"."));
            Shown += async (s, e) => { LoadArchive(); await CheckRelease(); };
            FormClosing += (s, e) => SaveCfg();
        }

        void SaveCfg() { cfg.Repo = repoBox.Text.Trim(); cfg.Password = pwBox.Text; cfg.ManualIp = ipBox.Text.Trim(); if (companyBox != null) cfg.Company = companyBox.Text; cfg.Save(); }

        void Log(string t)
        {
            if (InvokeRequired) { BeginInvoke(new Action(() => Log(t))); return; }
            logBox.AppendText(DateTime.Now.ToString("HH:mm:ss") + "  " + t + Environment.NewLine);
            if (protStatus != null) protStatus.Text = t;
        }

        void Busy(bool b)
        {
            checkBtn.Enabled = searchBtn.Enabled = updateBtn.Enabled = fileBtn.Enabled = !b;
            if (fetchBtn != null) fetchBtn.Enabled = previewBtn.Enabled = printBtn.Enabled = csvBtn.Enabled = !b;
            UseWaitCursor = b;
        }

        void PickFile()
        {
            using (var d = new OpenFileDialog { Filter = "Firmware (*.bin)|*.bin", Title = T("Firmware wählen", "Choose firmware") })
                if (d.ShowDialog(this) == DialogResult.OK) { localFile = d.FileName; localChk.Checked = true; Log(T("Lokale Datei: ", "Local file: ") + localFile); }
        }

        // ------------------------------------------------------------ GitHub --
        async Task CheckRelease()
        {
            Busy(true);
            try
            {
                SaveCfg();
                string repo = repoBox.Text.Trim();
                var req = new HttpRequestMessage(HttpMethod.Get, "https://api.github.com/repos/" + repo + "/releases/latest");
                req.Headers.UserAgent.ParseAdd("HonigUpdater/1.0");
                req.Headers.Accept.ParseAdd("application/vnd.github+json");
                var res = await http.SendAsync(req);
                if (res.StatusCode == HttpStatusCode.NotFound) { releaseLbl.Text = T("Kein Release gefunden (Repo öffentlich? Tag gesetzt?)", "No release found (repo public? tag set?)"); return; }
                res.EnsureSuccessStatusCode();
                latest = Json.Parse<GhRelease>(await res.Content.ReadAsStringAsync());
                latestBin = null;
                var asset = latest.Assets?.FirstOrDefault(a => a.Name == "firmware.bin");
                string date = DateTime.TryParse(latest.Published, out var d) ? d.ToLocalTime().ToString("dd.MM.yyyy") : "";
                releaseLbl.Text = asset != null
                    ? T($"Neueste Version: {latest.Tag}  ({date})", $"Latest version: {latest.Tag}  ({date})")
                    : T($"Release {latest.Tag} enthält keine firmware.bin", $"Release {latest.Tag} contains no firmware.bin");
                releaseLbl.ForeColor = asset != null ? Color.DarkGreen : Color.Firebrick;
                Log("GitHub: " + releaseLbl.Text);
            }
            catch (Exception ex) { releaseLbl.Text = T("GitHub nicht erreichbar", "GitHub not reachable"); releaseLbl.ForeColor = Color.Firebrick; Log(T("GitHub-Fehler: ", "GitHub error: ") + ex.Message); }
            finally { Busy(false); }
        }

        async Task<byte[]> GetFirmware()
        {
            if (localChk.Checked)
            {
                if (string.IsNullOrEmpty(localFile) || !File.Exists(localFile)) throw new Exception(T("Bitte zuerst eine .bin-Datei wählen.", "Please choose a .bin file first."));
                return File.ReadAllBytes(localFile);
            }
            if (latest == null) await CheckRelease();
            var asset = latest?.Assets?.FirstOrDefault(a => a.Name == "firmware.bin");
            if (asset == null) throw new Exception(T("Keine firmware.bin im neuesten Release gefunden.", "No firmware.bin found in the latest release."));
            if (latestBin != null) return latestBin;
            Log(T("Lade ", "Downloading ") + latest.Tag + T(" von GitHub …", " from GitHub …"));
            var req = new HttpRequestMessage(HttpMethod.Get, asset.Url);
            req.Headers.UserAgent.ParseAdd("HonigUpdater/1.0");
            var res = await http.SendAsync(req);
            res.EnsureSuccessStatusCode();
            latestBin = await res.Content.ReadAsByteArrayAsync();
            return latestBin;
        }

        // ------------------------------------------------------ Gerätesuche --
        static IEnumerable<IPAddress> BroadcastAddresses()
        {
            yield return IPAddress.Broadcast;
            foreach (var nic in NetworkInterface.GetAllNetworkInterfaces())
            {
                if (nic.OperationalStatus != OperationalStatus.Up) continue;
                foreach (var ua in nic.GetIPProperties().UnicastAddresses)
                {
                    if (ua.Address.AddressFamily != AddressFamily.InterNetwork || ua.IPv4Mask == null) continue;
                    byte[] ip = ua.Address.GetAddressBytes(), m = ua.IPv4Mask.GetAddressBytes(), b = new byte[4];
                    for (int i = 0; i < 4; i++) b[i] = (byte)(ip[i] | ~m[i]);
                    yield return new IPAddress(b);
                }
            }
        }

        async Task Discover()
        {
            Busy(true);
            devList.Items.Clear();
            Log(T("Suche Honigabfüller im Netz …", "Searching for the honey filler on the network …"));
            var found = new Dictionary<string, DeviceInfo>();
            try
            {
                using (var udp = new UdpClient(0) { EnableBroadcast = true })
                {
                    byte[] q = Encoding.ASCII.GetBytes("HONIG?");
                    foreach (var a in BroadcastAddresses().Distinct())
                        try { await udp.SendAsync(q, q.Length, new IPEndPoint(a, 4210)); } catch { }
                    var until = DateTime.Now.AddSeconds(2.5);
                    Task<UdpReceiveResult> rx = null;
                    while (DateTime.Now < until)
                    {
                        if (rx == null) rx = udp.ReceiveAsync();
                        if (await Task.WhenAny(rx, Task.Delay(300)) != rx) continue;
                        var done = rx; rx = null;
                        if (done.IsFaulted) continue;
                        try
                        {
                            var d = Json.Parse<DeviceInfo>(Encoding.UTF8.GetString(done.Result.Buffer));
                            d.Ip = string.IsNullOrEmpty(d.Ip) ? done.Result.RemoteEndPoint.Address.ToString() : d.Ip;
                            found[d.Ip] = d;
                        }
                        catch { }
                    }
                }
            }
            catch (Exception ex) { Log(T("Suche fehlgeschlagen: ", "Search failed: ") + ex.Message); }
            foreach (var d in found.Values)
            {
                var it = new ListViewItem(new[] { d.Name, d.Ip, d.Version, d.Mode == "update" ? T("bereit für Update", "ready for update") : T("beschäftigt", "busy") }) { Tag = d };
                devList.Items.Add(it);
            }
            if (devList.Items.Count > 0) devList.Items[0].Selected = true;
            Log(found.Count == 0
                ? T("Kein Gerät gefunden. Ist am Gerät »Mit PC verbinden« gedrückt und der PC im selben WLAN? Bei Hotspot: mit »Honigabfueller« verbinden, IP 192.168.4.1.", "No device found. Was \"Connect to PC\" pressed on the device and is the PC on the same Wi-Fi? With hotspot: connect to \"Honigabfueller\", IP 192.168.4.1.")
                : T($"{found.Count} Gerät(e) gefunden.", $"{found.Count} device(s) found."));
            Busy(false);
        }

        string TargetIp()
        {
            if (devList.SelectedItems.Count > 0) return ((DeviceInfo)devList.SelectedItems[0].Tag).Ip;
            return ipBox.Text.Trim();
        }

        // ------------------------------------------------------------ Update --
        async Task RunUpdate()
        {
            string ip = TargetIp();
            if (string.IsNullOrEmpty(ip)) { Log(T("Bitte Gerät suchen oder IP-Adresse eintragen.", "Please search for the device or enter its IP address.")); return; }
            if (pwBox.Text.Length < 8) { Log(T("Update-Passwort fehlt (mind. 8 Zeichen, steht am Gerät unter Menü → Update).", "Update password missing (min. 8 characters, shown on the device under Menu → Update).")); return; }
            SaveCfg();
            Busy(true);
            bar.Value = 0;
            try
            {
                // Gerät bereit?
                var infoTxt = await http.GetStringAsync($"http://{ip}/info");
                var info = Json.Parse<DeviceInfo>(infoTxt);
                if (info.Mode != "update") throw new Exception(T("Gerät ist nicht bereit (am Gerät: Menü → PC / Update → Mit PC verbinden).", "Device is not ready (on the device: Menu → PC / Update → Connect to PC)."));
                Log(T($"Gerät {info.Name} ({ip}), aktuelle Version {info.Version}", $"Device {info.Name} ({ip}), current version {info.Version}"));

                byte[] bin = await GetFirmware();
                if (bin.Length < 100000 || bin[0] != 0xE9) throw new Exception(T("Datei ist keine gültige ESP32-Firmware.", "File is not a valid ESP32 firmware."));
                string md5;
                using (var h = MD5.Create()) md5 = string.Concat(h.ComputeHash(bin).Select(x => x.ToString("x2")));
                Log(T($"Sende Firmware ({bin.Length / 1024} kB, MD5 {md5}) …", $"Sending firmware ({bin.Length / 1024} kB, MD5 {md5}) …"));

                var content = new MultipartFormDataContent();
                var file = new ProgressContent(bin, p => BeginInvoke(new Action(() => bar.Value = Math.Min(100, p))));
                file.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/octet-stream");
                content.Add(file, "firmware", "firmware.bin");
                var req = new HttpRequestMessage(HttpMethod.Post, $"http://{ip}/update") { Content = content };
                req.Headers.Add("X-Auth", pwBox.Text);
                req.Headers.Add("X-MD5", md5);
                req.Headers.Add("X-Size", bin.Length.ToString());
                var res = await http.SendAsync(req);
                string body = await res.Content.ReadAsStringAsync();
                if (res.StatusCode == HttpStatusCode.Unauthorized) throw new Exception(T("Passwort falsch.", "Wrong password."));
                if (!res.IsSuccessStatusCode) throw new Exception(body);
                bar.Value = 100;
                Log(T("Erfolgreich übertragen und geprüft. Das Gerät startet neu (WLAN geht danach wieder aus).", "Transferred and verified successfully. The device restarts (Wi-Fi turns off again afterwards)."));
                MessageBox.Show(this, T("Update erfolgreich.\nDer Honigabfüller startet jetzt neu.", "Update successful.\nThe honey filler is restarting now."), T("Fertig", "Done"), MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
            catch (Exception ex)
            {
                Log(T("FEHLER: ", "ERROR: ") + ex.Message);
                MessageBox.Show(this, ex.Message, T("Update fehlgeschlagen", "Update failed"), MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
            finally { Busy(false); }
        }

        // ===================================================== Chargenprotokoll ==
        ListView chargeList;
        TextBox companyBox;
        CheckBox singlesChk;
        Label protStatus;
        Button fetchBtn, previewBtn, printBtn, csvBtn, folderBtn;
        List<ChargeFile> archive = new List<ChargeFile>();

        static string ArchiveDir => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "Honigabfueller", "Chargen");

        void BuildProtocolTab(TabPage page, Color honey)
        {
            var g = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(12), ColumnCount = 1, RowCount = 5 };
            page.Controls.Add(g);
            var bar = new FlowLayoutPanel { Dock = DockStyle.Fill, AutoSize = true, WrapContents = true };
            Button B(string t, bool accent = false)
            {
                var b = new Button { Text = t, AutoSize = true, Height = 36, Padding = new Padding(8, 2, 8, 2), Margin = new Padding(0, 0, 8, 6) };
                if (accent) { b.BackColor = honey; b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.Font = new Font("Segoe UI", 10f, FontStyle.Bold); }
                bar.Controls.Add(b);
                return b;
            }
            fetchBtn = B(T("Vom Gerät holen", "Fetch from device"), true);
            previewBtn = B(T("Ansehen …", "View …"));
            printBtn = B(T("Drucken / PDF …", "Print / PDF …"));
            csvBtn = B(T("Als CSV speichern …", "Save as CSV …"));
            folderBtn = B(T("Archiv-Ordner öffnen", "Open archive folder"));
            fetchBtn.Click += async (s, e) => await FetchCharges();
            previewBtn.Click += (s, e) => Preview();
            printBtn.Click += (s, e) => PrintSelected();
            csvBtn.Click += (s, e) => SaveCsv();
            folderBtn.Click += (s, e) => { Directory.CreateDirectory(ArchiveDir); System.Diagnostics.Process.Start("explorer.exe", ArchiveDir); };
            g.Controls.Add(bar, 0, 0);

            chargeList = new ListView { View = View.Details, FullRowSelect = true, CheckBoxes = true, Dock = DockStyle.Fill, HideSelection = false };
            chargeList.Columns.Add(T("Nr", "No."), 50); chargeList.Columns.Add(T("Losnummer", "Lot no."), 110); chargeList.Columns.Add(T("Erzeugnis", "Product"), 90);
            chargeList.Columns.Add(T("Beginn", "Start"), 120); chargeList.Columns.Add(T("Ende", "End"), 120); chargeList.Columns.Add(T("Gläser", "Jars"), 60);
            chargeList.Columns.Add("FPackV", 90); chargeList.Columns.Add(T("Datenprüfung", "Data check"), 230);
            chargeList.DoubleClick += (s, e) => Preview();
            g.Controls.Add(chargeList, 0, 1);

            var opt = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 2, AutoSize = true };
            opt.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 170));
            opt.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            opt.Controls.Add(new Label { Text = T("Betrieb (Kopf des\nAusdrucks, mehrzeilig)", "Business (printout\nheader, multi-line)"), AutoSize = true, Margin = new Padding(0, 8, 0, 0) }, 0, 0);
            companyBox = new TextBox { Multiline = true, Height = 70, Dock = DockStyle.Fill, Text = cfg.Company, ScrollBars = ScrollBars.Vertical };
            companyBox.Leave += (s, e) => SaveCfg();
            opt.Controls.Add(companyBox, 1, 0);
            singlesChk = new CheckBox { Text = T("Einzelwerte aller Gläser anhängen (für die Behörde empfohlen)", "Append individual values of all jars (recommended for the authority)"), Checked = true, AutoSize = true };
            opt.Controls.Add(singlesChk, 1, 1);
            g.Controls.Add(opt, 0, 2);

            protStatus = new Label { AutoSize = true, ForeColor = Color.DimGray, Margin = new Padding(0, 6, 0, 0),
                Text = T("Archiv: ", "Archive: ") + ArchiveDir + T(" – Dateien dort aufbewahren (mind. bis zur nächsten Kontrolle) und sichern.", " – keep the files there (at least until the next inspection) and back them up.") };
            g.Controls.Add(protStatus, 0, 3);
            g.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            g.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
            g.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            g.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        }

        void LoadArchive()
        {
            archive = LoadArchiveFrom(ArchiveDir);
            chargeList.Items.Clear();
            foreach (var c in archive.OrderByDescending(x => x.Id))
            {
                var groups = Rules.Groups(c);
                bool ok = groups.All(q => q.Ok);
                var it = new ListViewItem(new[]
                {
                    c.Id.ToString(), c.Lot, c.Product, ChargeFile.Fmt(c.TStart), c.Closed ? ChargeFile.Fmt(c.TEnd) : T("läuft", "running"),
                    c.Records.Count(r => !r.IsControl).ToString(), ok ? T("erfüllt", "met") : T("NICHT erfüllt", "NOT met"), c.ChainState
                }) { Tag = c };
                if (!ok || c.ChainState.Contains("FALSCH") || c.ChainState.Contains("UNTERBROCHEN")) it.ForeColor = Color.Firebrick;
                chargeList.Items.Add(it);
            }
        }

        public static List<ChargeFile> LoadArchiveFrom(string dir)
        {
            var list = new List<ChargeFile>();
            if (!Directory.Exists(dir)) return list;
            foreach (var f in Directory.GetFiles(dir, "*.chg"))
            {
                try { list.Add(ChargeFile.Parse(File.ReadAllBytes(f))); } catch { }
            }
            // je Nummer die abgeschlossene Fassung bevorzugen
            list = list.GroupBy(c => c.Id).Select(gr => gr.OrderByDescending(c => c.Closed).ThenByDescending(c => c.Records.Count).First()).ToList();
            ChargeFile.CheckChain(list);
            return list;
        }

        async Task FetchCharges()
        {
            string ip = TargetIp();
            if (string.IsNullOrEmpty(ip)) { Log(T("Bitte im Reiter »Gerät & Update« das Gerät suchen oder die IP eintragen.", "Please search for the device or enter the IP in the \"Device & update\" tab.")); return; }
            SaveCfg();
            Busy(true);
            try
            {
                var info = Json.Parse<DeviceInfo>(await http.GetStringAsync($"http://{ip}/info"));
                // Uhr stellen, wenn sie mehr als 5 s abweicht
                long now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
                if (Math.Abs(info.Time - now) > 5)
                {
                    var tr = new HttpRequestMessage(HttpMethod.Post, $"http://{ip}/time?t={now}");
                    tr.Headers.Add("X-Auth", pwBox.Text);
                    var tres = await http.SendAsync(tr);
                    Log(T("Uhr des Geräts gestellt: ", "Device clock set: ") + await tres.Content.ReadAsStringAsync());
                }
                else if (!info.Rtc) Log(T("Achtung: Gerät meldet kein Uhrmodul.", "Caution: device reports no clock module."));

                var lreq = new HttpRequestMessage(HttpMethod.Get, $"http://{ip}/charges");
                lreq.Headers.Add("X-Auth", pwBox.Text);
                var lres = await http.SendAsync(lreq);
                if (lres.StatusCode == HttpStatusCode.Unauthorized) throw new Exception(T("Passwort falsch.", "Wrong password."));
                if (lres.StatusCode == HttpStatusCode.NotFound) throw new Exception(T("Gerät kennt kein Chargenprotokoll – bitte zuerst die Firmware aktualisieren.", "Device has no batch record – please update the firmware first."));
                lres.EnsureSuccessStatusCode();
                var heads = Json.Parse<List<ChargeHead>>(await lres.Content.ReadAsStringAsync());
                Directory.CreateDirectory(ArchiveDir);
                var have = LoadArchiveFrom(ArchiveDir).ToDictionary(c => c.Id);
                int got = 0;
                foreach (var h in heads.OrderBy(x => x.Id))
                {
                    if (h.Closed && h.Exported && have.TryGetValue(h.Id, out var old) && old.Closed) continue;   // schon im Archiv
                    var req = new HttpRequestMessage(HttpMethod.Get, $"http://{ip}/charge?id={h.Id}");
                    req.Headers.Add("X-Auth", pwBox.Text);
                    var res = await http.SendAsync(req);
                    res.EnsureSuccessStatusCode();
                    var bytes = await res.Content.ReadAsByteArrayAsync();
                    var c = ChargeFile.Parse(bytes);
                    string name = c.Closed ? c.FileName : c.FileName.Replace(".chg", "_laufend.chg");
                    if (c.Closed)
                    {
                        if (!c.HashOk) { Log(T($"Charge {c.Id}: Prüfsumme passt nicht – Datei wird trotzdem gespeichert und markiert.", $"Batch {c.Id}: checksum does not match – file is saved anyway and marked.")); }
                        foreach (var f in Directory.GetFiles(ArchiveDir, $"{c.Id:00000}_*_laufend.chg")) File.Delete(f);
                        string target = Path.Combine(ArchiveDir, name);
                        if (File.Exists(target) && !File.ReadAllBytes(target).SequenceEqual(bytes))
                            target = Path.Combine(ArchiveDir, Path.GetFileNameWithoutExtension(name) + "_" + DateTime.Now.ToString("yyyyMMddHHmmss") + ".chg");
                        File.WriteAllBytes(target, bytes);
                        var mreq = new HttpRequestMessage(HttpMethod.Post, $"http://{ip}/exported?id={c.Id}");
                        mreq.Headers.Add("X-Auth", pwBox.Text);
                        await http.SendAsync(mreq);
                    }
                    else File.WriteAllBytes(Path.Combine(ArchiveDir, name), bytes);
                    got++;
                }
                LoadArchive();
                Log(T($"{heads.Count} Chargen auf dem Gerät, {got} übertragen. Archiv: {ArchiveDir}", $"{heads.Count} batches on the device, {got} transferred. Archive: {ArchiveDir}"));
            }
            catch (Exception ex)
            {
                Log(T("FEHLER: ", "ERROR: ") + ex.Message);
                MessageBox.Show(this, ex.Message + T("\n\nAm Gerät: Menü → PC / Update → »Mit PC verbinden«.", "\n\nOn the device: Menu → PC / Update → \"Connect to PC\"."), T("Protokoll holen", "Fetch record"), MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
            finally { Busy(false); }
        }

        List<ChargeFile> Selected()
        {
            var l = chargeList.CheckedItems.Cast<ListViewItem>().Select(i => (ChargeFile)i.Tag).ToList();
            if (l.Count == 0) l = chargeList.SelectedItems.Cast<ListViewItem>().Select(i => (ChargeFile)i.Tag).ToList();
            if (l.Count == 0) MessageBox.Show(this, T("Bitte eine Charge auswählen (oder mehrere ankreuzen).", "Please select a batch (or tick several)."), T("Chargenprotokoll", "Batch record"));
            return l.OrderBy(c => c.Id).ToList();
        }

        Report MakeReport(List<ChargeFile> l) { SaveCfg(); return new Report(l) { Company = companyBox.Text, WithSingles = singlesChk.Checked }; }

        void Preview()
        {
            var l = Selected(); if (l.Count == 0) return;
            using (var dlg = new PrintPreviewDialog { Document = MakeReport(l).Document(), Width = 900, Height = 1000, UseAntiAlias = true })
            {
                dlg.Text = T("Chargenprotokoll – Vorschau", "Batch record – preview");
                try { dlg.ShowDialog(this); }
                catch (Exception ex) { MessageBox.Show(this, T("Vorschau braucht einen installierten Drucker (z. B. »Microsoft Print to PDF«).\n", "Preview needs an installed printer (e.g. \"Microsoft Print to PDF\").\n") + ex.Message); }
            }
        }

        void PrintSelected()
        {
            var l = Selected(); if (l.Count == 0) return;
            var doc = MakeReport(l).Document();
            using (var dlg = new PrintDialog { Document = doc, UseEXDialog = true })
                if (dlg.ShowDialog(this) == DialogResult.OK)
                {
                    try { doc.Print(); Log(T("Gedruckt: ", "Printed: ") + string.Join(", ", l.Select(c => c.Lot))); }
                    catch (Exception ex) { Log(T("Druckfehler: ", "Print error: ") + ex.Message); }
                }
        }

        void SaveCsv()
        {
            var l = Selected(); if (l.Count == 0) return;
            using (var d = new SaveFileDialog { Filter = T("CSV für Excel (*.csv)|*.csv", "CSV for Excel (*.csv)|*.csv"), FileName = "Chargen_" + string.Join("_", l.Select(c => c.Lot)) + ".csv" })
                if (d.ShowDialog(this) == DialogResult.OK) { Csv.Write(d.FileName, l); Log(T("CSV gespeichert: ", "CSV saved: ") + d.FileName); }
        }
    }

    static class Program
    {
        [STAThread]
        static int Main(string[] args)
        {
            // Prüfmodus für die automatische Build-Kontrolle:
            //   HonigUpdater.exe --render <Ordner mit .chg> <Ausgabeordner>
            if (args.Length == 3 && args[0] == "--render")
            {
                try
                {
                    var list = MainForm.LoadArchiveFrom(args[1]);
                    Directory.CreateDirectory(args[2]);
                    var sb = new StringBuilder();
                    bool chainOk = true;
                    foreach (var c in list.OrderBy(x => x.Id))
                    {
                        sb.AppendLine($"{c.Id};{c.Lot};{c.Records.Count};{c.HashOk};{c.ChainState};{string.Join(",", Rules.Groups(c).Select(g => $"{g.Nominal}:{g.N}:{g.Mean:0.00}:{g.Ok}"))}");
                        if (c.Closed && !c.ChainState.StartsWith("Prüfsumme gültig")) chainOk = false;
                    }
                    var rep = new Report(list.OrderBy(x => x.Id)) { Company = "Imkerei Muster\nBienenweg 1\n12345 Honigdorf", WithSingles = true };
                    int n = rep.PageCount;
                    for (int i = 0; i < n; i++) using (var b = rep.RenderPage(i)) b.Save(Path.Combine(args[2], $"seite_{i + 1:00}.png"));
                    Csv.Write(Path.Combine(args[2], "chargen.csv"), list);
                    File.WriteAllText(Path.Combine(args[2], "pruefung.txt"), sb.ToString(), Encoding.UTF8);
                    return chainOk && list.Count > 0 ? 0 : 2;
                }
                catch (Exception ex) { File.WriteAllText(Path.Combine(args[2], "fehler.txt"), ex.ToString()); return 1; }
            }

            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Lang.Init(Settings.Load().Language);
            Application.Run(new MainForm());
            return 0;
        }
    }
}

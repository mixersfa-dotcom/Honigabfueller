// ============================================================================
//  HonigUpdater – Firmware-Update für den Honigabfüller über WLAN
//  Ablauf: neueste firmware.bin aus GitHub holen -> Gerät im Netz suchen ->
//          hochladen (Passwort + MD5-Prüfung) -> Gerät startet neu.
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

    class Settings
    {
        public string Repo = "mixersfa-dotcom/Honigabfueller";
        public string Password = "honig1234";
        public string ManualIp = "";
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
                File.WriteAllLines(Path, new[] { "repo=" + Repo, "password=" + Password, "ip=" + ManualIp });
            }
            catch { }
        }
    }

    class MainForm : Form
    {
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
            Text = "Honigabfüller – Firmware-Update";
            Font = new Font("Segoe UI", 10f);
            ClientSize = new Size(720, 600);
            MinimumSize = new Size(640, 560);
            BackColor = Color.FromArgb(250, 246, 238);
            StartPosition = FormStartPosition.CenterScreen;

            var honey = Color.FromArgb(242, 169, 0);
            var grid = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(14), ColumnCount = 3, RowCount = 9 };
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 150));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 170));
            Controls.Add(grid);

            Label L(string t) => new Label { Text = t, AutoSize = true, Anchor = AnchorStyles.Left, Margin = new Padding(0, 8, 0, 0) };

            // 1) Firmware-Quelle
            grid.Controls.Add(L("GitHub-Repo"), 0, 0);
            repoBox = new TextBox { Text = cfg.Repo, Dock = DockStyle.Fill };
            grid.Controls.Add(repoBox, 1, 0);
            checkBtn = new Button { Text = "Neueste Version", Dock = DockStyle.Fill, Height = 32 };
            checkBtn.Click += async (s, e) => await CheckRelease();
            grid.Controls.Add(checkBtn, 2, 0);

            releaseLbl = new Label { Text = "–", AutoSize = true, ForeColor = Color.DimGray, Margin = new Padding(0, 4, 0, 8) };
            grid.Controls.Add(releaseLbl, 1, 1);

            localChk = new CheckBox { Text = "Lokale .bin-Datei statt GitHub", AutoSize = true };
            grid.Controls.Add(localChk, 1, 2);
            fileBtn = new Button { Text = "Datei wählen …", Dock = DockStyle.Fill, Height = 32 };
            fileBtn.Click += (s, e) => PickFile();
            grid.Controls.Add(fileBtn, 2, 2);

            // 2) Gerät
            grid.Controls.Add(L("Gerät"), 0, 3);
            devList = new ListView { View = View.Details, FullRowSelect = true, MultiSelect = false, Dock = DockStyle.Fill, Height = 110, HideSelection = false };
            devList.Columns.Add("Name", 150); devList.Columns.Add("Adresse", 130); devList.Columns.Add("Version", 110); devList.Columns.Add("Status", 140);
            grid.Controls.Add(devList, 1, 3);
            searchBtn = new Button { Text = "Im Netz suchen", Dock = DockStyle.Top, Height = 32 };
            searchBtn.Click += async (s, e) => await Discover();
            grid.Controls.Add(searchBtn, 2, 3);

            grid.Controls.Add(L("oder IP-Adresse"), 0, 4);
            ipBox = new TextBox { Text = cfg.ManualIp, Dock = DockStyle.Fill };
            grid.Controls.Add(ipBox, 1, 4);

            grid.Controls.Add(L("Update-Passwort"), 0, 5);
            pwBox = new TextBox { Text = cfg.Password, UseSystemPasswordChar = true, Dock = DockStyle.Fill };
            grid.Controls.Add(pwBox, 1, 5);

            // 3) Update
            updateBtn = new Button { Text = "Update starten", Dock = DockStyle.Fill, Height = 44, BackColor = honey, FlatStyle = FlatStyle.Flat, Font = new Font("Segoe UI", 12f, FontStyle.Bold) };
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

            Log("1. Am Honigabfüller: Menü → Update → »Update starten«.");
            Log("2. Hier: »Im Netz suchen«, Gerät auswählen, »Update starten«.");
            Shown += async (s, e) => { await CheckRelease(); };
            FormClosing += (s, e) => SaveCfg();
        }

        void SaveCfg() { cfg.Repo = repoBox.Text.Trim(); cfg.Password = pwBox.Text; cfg.ManualIp = ipBox.Text.Trim(); cfg.Save(); }

        void Log(string t)
        {
            if (InvokeRequired) { BeginInvoke(new Action(() => Log(t))); return; }
            logBox.AppendText(DateTime.Now.ToString("HH:mm:ss") + "  " + t + Environment.NewLine);
        }

        void Busy(bool b) { checkBtn.Enabled = searchBtn.Enabled = updateBtn.Enabled = fileBtn.Enabled = !b; UseWaitCursor = b; }

        void PickFile()
        {
            using (var d = new OpenFileDialog { Filter = "Firmware (*.bin)|*.bin", Title = "Firmware wählen" })
                if (d.ShowDialog(this) == DialogResult.OK) { localFile = d.FileName; localChk.Checked = true; Log("Lokale Datei: " + localFile); }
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
                if (res.StatusCode == HttpStatusCode.NotFound) { releaseLbl.Text = "Kein Release gefunden (Repo öffentlich? Tag gesetzt?)"; return; }
                res.EnsureSuccessStatusCode();
                latest = Json.Parse<GhRelease>(await res.Content.ReadAsStringAsync());
                latestBin = null;
                var asset = latest.Assets?.FirstOrDefault(a => a.Name == "firmware.bin");
                string date = DateTime.TryParse(latest.Published, out var d) ? d.ToLocalTime().ToString("dd.MM.yyyy") : "";
                releaseLbl.Text = asset != null
                    ? $"Neueste Version: {latest.Tag}  ({date})"
                    : $"Release {latest.Tag} enthält keine firmware.bin";
                releaseLbl.ForeColor = asset != null ? Color.DarkGreen : Color.Firebrick;
                Log("GitHub: " + releaseLbl.Text);
            }
            catch (Exception ex) { releaseLbl.Text = "GitHub nicht erreichbar"; releaseLbl.ForeColor = Color.Firebrick; Log("GitHub-Fehler: " + ex.Message); }
            finally { Busy(false); }
        }

        async Task<byte[]> GetFirmware()
        {
            if (localChk.Checked)
            {
                if (string.IsNullOrEmpty(localFile) || !File.Exists(localFile)) throw new Exception("Bitte zuerst eine .bin-Datei wählen.");
                return File.ReadAllBytes(localFile);
            }
            if (latest == null) await CheckRelease();
            var asset = latest?.Assets?.FirstOrDefault(a => a.Name == "firmware.bin");
            if (asset == null) throw new Exception("Keine firmware.bin im neuesten Release gefunden.");
            if (latestBin != null) return latestBin;
            Log("Lade " + latest.Tag + " von GitHub …");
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
            Log("Suche Honigabfüller im Netz …");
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
            catch (Exception ex) { Log("Suche fehlgeschlagen: " + ex.Message); }
            foreach (var d in found.Values)
            {
                var it = new ListViewItem(new[] { d.Name, d.Ip, d.Version, d.Mode == "update" ? "bereit für Update" : "beschäftigt" }) { Tag = d };
                devList.Items.Add(it);
            }
            if (devList.Items.Count > 0) devList.Items[0].Selected = true;
            Log(found.Count == 0
                ? "Kein Gerät gefunden. Ist am Gerät »Update starten« gedrückt und der PC im selben WLAN? Bei Hotspot: mit »Honigabfueller« verbinden, IP 192.168.4.1."
                : $"{found.Count} Gerät(e) gefunden.");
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
            if (string.IsNullOrEmpty(ip)) { Log("Bitte Gerät suchen oder IP-Adresse eintragen."); return; }
            if (pwBox.Text.Length < 8) { Log("Update-Passwort fehlt (mind. 8 Zeichen, steht am Gerät unter Menü → Update)."); return; }
            SaveCfg();
            Busy(true);
            bar.Value = 0;
            try
            {
                // Gerät bereit?
                var infoTxt = await http.GetStringAsync($"http://{ip}/info");
                var info = Json.Parse<DeviceInfo>(infoTxt);
                if (info.Mode != "update") throw new Exception("Gerät ist nicht im Update-Modus (am Gerät: Menü → Update → Update starten).");
                Log($"Gerät {info.Name} ({ip}), aktuelle Version {info.Version}");

                byte[] bin = await GetFirmware();
                if (bin.Length < 100000 || bin[0] != 0xE9) throw new Exception("Datei ist keine gültige ESP32-Firmware.");
                string md5;
                using (var h = MD5.Create()) md5 = string.Concat(h.ComputeHash(bin).Select(x => x.ToString("x2")));
                Log($"Sende Firmware ({bin.Length / 1024} kB, MD5 {md5}) …");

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
                if (res.StatusCode == HttpStatusCode.Unauthorized) throw new Exception("Passwort falsch.");
                if (!res.IsSuccessStatusCode) throw new Exception(body);
                bar.Value = 100;
                Log("Erfolgreich übertragen und geprüft. Das Gerät startet neu (WLAN geht danach wieder aus).");
                MessageBox.Show(this, "Update erfolgreich.\nDer Honigabfüller startet jetzt neu.", "Fertig", MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
            catch (Exception ex)
            {
                Log("FEHLER: " + ex.Message);
                MessageBox.Show(this, ex.Message, "Update fehlgeschlagen", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
            finally { Busy(false); }
        }
    }

    static class Program
    {
        [STAThread]
        static void Main()
        {
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm());
        }
    }
}

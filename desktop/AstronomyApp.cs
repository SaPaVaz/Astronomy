using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Astronomy - Learn & Play")]
[assembly: AssemblyDescription("Astronomy - Learn & Play Desktop App & Installer")]
[assembly: AssemblyProduct("Astronomy")]
[assembly: AssemblyCompany("Astronomy by AlifFandra")]
[assembly: AssemblyVersion("2.0.0.0")]
[assembly: AssemblyFileVersion("2.0.0.0")]

namespace AstronomyDesktop
{
    internal static class Program
    {
        private const string AppName = "Astronomy";
        private const string AppDisplayName = "Astronomy - Learn & Play";
        private const string AppUrl = "https://web-astronomy-byaliffandra.vercel.app/?installed=1";
        private const string UninstallRegKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\AstronomyLearnPlay";

        private static string InstallDir
        {
            get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Astronomy"); }
        }

        private static string InstalledExePath
        {
            get { return Path.Combine(InstallDir, "Astronomy.exe"); }
        }

        private static string InstalledIconPath
        {
            get { return Path.Combine(InstallDir, "astronomy.ico"); }
        }

        private static string ProfileDir
        {
            get { return Path.Combine(InstallDir, "Profile"); }
        }

        private static string DesktopShortcutPath
        {
            get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), AppName + ".lnk"); }
        }

        private static string StartMenuShortcutPath
        {
            get
            {
                string programs = Environment.GetFolderPath(Environment.SpecialFolder.Programs);
                return Path.Combine(programs, AppName + ".lnk");
            }
        }

        [DllImport("shell32.dll", CharSet = CharSet.Auto, SetLastError = true)]
        private static extern void SHChangeNotify(int wEventId, uint uFlags, IntPtr dwItem1, IntPtr dwItem2);

        private static void NotifyShellChanged()
        {
            try
            {
                SHChangeNotify(0x08000000, 0x0000, IntPtr.Zero, IntPtr.Zero);
            }
            catch { }
        }

        [STAThread]
        private static void Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            bool hasUninstall = false;
            bool hasInstaller = false;
            bool hasSilentInstall = false;
            if (args != null)
            {
                foreach (string arg in args)
                {
                    if (string.Equals(arg, "--uninstall", StringComparison.OrdinalIgnoreCase)) hasUninstall = true;
                    if (string.Equals(arg, "--installer", StringComparison.OrdinalIgnoreCase)) hasInstaller = true;
                    if (string.Equals(arg, "--install", StringComparison.OrdinalIgnoreCase)) hasSilentInstall = true;
                }
            }

            if (hasSilentInstall)
            {
                InstallApp();
                return;
            }

            if (hasUninstall)
            {
                DialogResult confirm = MessageBox.Show(
                    "Hapus aplikasi Astronomy dari Desktop, Start Menu, dan laptop ini?",
                    "Uninstall " + AppName,
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Question
                );
                if (confirm == DialogResult.Yes)
                {
                    UninstallApp(true);
                }
                return;
            }

            string currentExe = Path.GetFullPath(Application.ExecutablePath);
            string targetExe = Path.GetFullPath(InstalledExePath);
            bool runningFromInstallDir = string.Equals(currentExe, targetExe, StringComparison.OrdinalIgnoreCase);

            if (runningFromInstallDir && !hasInstaller)
            {
                LaunchStandaloneApp();
                return;
            }

            Application.Run(new InstallerForm());
        }

        internal static string FindChromiumBrowser()
        {
            string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string programFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string programFilesX86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);

            string[] candidates = new string[]
            {
                Path.Combine(programFilesX86, @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(programFiles, @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(programFiles, @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(programFilesX86, @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(localAppData, @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(localAppData, @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(programFiles, @"BraveSoftware\Brave-Browser\Application\brave.exe"),
                Path.Combine(localAppData, @"BraveSoftware\Brave-Browser\Application\brave.exe"),
            };

            foreach (string path in candidates)
            {
                if (!string.IsNullOrEmpty(path) && File.Exists(path))
                {
                    return path;
                }
            }
            return null;
        }

        internal static void LaunchStandaloneApp()
        {
            try
            {
                Directory.CreateDirectory(ProfileDir);
                string browser = FindChromiumBrowser();
                if (!string.IsNullOrEmpty(browser))
                {
                    string browserArgs =
                        "--app=\"" + AppUrl + "\" " +
                        "--user-data-dir=\"" + ProfileDir + "\" " +
                        "--no-first-run " +
                        "--no-default-browser-check";
                    ProcessStartInfo psi = new ProcessStartInfo
                    {
                        FileName = browser,
                        Arguments = browserArgs,
                        UseShellExecute = false,
                        WorkingDirectory = InstallDir
                    };
                    Process.Start(psi);
                    return;
                }
            }
            catch
            {
                // Fallback to default browser below
            }

            try
            {
                Process.Start(new ProcessStartInfo { FileName = AppUrl, UseShellExecute = true });
            }
            catch (Exception ex)
            {
                MessageBox.Show("Gagal membuka Astronomy: " + ex.Message, AppName, MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private static void WriteEmbeddedResource(string resourceName, string outputPath)
        {
            Assembly asm = Assembly.GetExecutingAssembly();
            using (Stream stream = asm.GetManifestResourceStream(resourceName))
            {
                if (stream == null) return;
                using (FileStream fs = new FileStream(outputPath, FileMode.Create, FileAccess.Write))
                {
                    stream.CopyTo(fs);
                }
            }
        }

        private static void CreateShortcut(string shortcutPath, string targetPath, string iconPath, string description)
        {
            Type shellType = Type.GetTypeFromProgID("WScript.Shell");
            if (shellType == null) return;
            object shell = Activator.CreateInstance(shellType);
            object shortcut = shellType.InvokeMember(
                "CreateShortcut",
                BindingFlags.InvokeMethod,
                null,
                shell,
                new object[] { shortcutPath }
            );
            Type scType = shortcut.GetType();
            scType.InvokeMember("TargetPath", BindingFlags.SetProperty, null, shortcut, new object[] { targetPath });
            scType.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, shortcut, new object[] { Path.GetDirectoryName(targetPath) });
            scType.InvokeMember("IconLocation", BindingFlags.SetProperty, null, shortcut, new object[] { iconPath + ",0" });
            scType.InvokeMember("Description", BindingFlags.SetProperty, null, shortcut, new object[] { description });
            scType.InvokeMember("Save", BindingFlags.InvokeMethod, null, shortcut, null);
        }

        internal static void InstallApp()
        {
            Directory.CreateDirectory(InstallDir);

            // Reset dedicated app profile on fresh install so the user starts logged out cleanly
            try
            {
                if (Directory.Exists(ProfileDir))
                {
                    Directory.Delete(ProfileDir, true);
                }
            }
            catch
            {
                // Ignore if locked
            }
            Directory.CreateDirectory(ProfileDir);

            string currentExe = Path.GetFullPath(Application.ExecutablePath);
            string targetExe = Path.GetFullPath(InstalledExePath);
            if (!string.Equals(currentExe, targetExe, StringComparison.OrdinalIgnoreCase))
            {
                File.Copy(currentExe, targetExe, true);
            }

            WriteEmbeddedResource("astronomy.ico", InstalledIconPath);

            CreateShortcut(DesktopShortcutPath, targetExe, InstalledIconPath, AppDisplayName);
            CreateShortcut(StartMenuShortcutPath, targetExe, InstalledIconPath, AppDisplayName);
            NotifyShellChanged();

            using (RegistryKey key = Registry.CurrentUser.CreateSubKey(UninstallRegKey))
            {
                if (key != null)
                {
                    key.SetValue("DisplayName", AppDisplayName);
                    key.SetValue("DisplayIcon", InstalledIconPath);
                    key.SetValue("Publisher", "Astronomy by AlifFandra");
                    key.SetValue("DisplayVersion", "2.0");
                    key.SetValue("InstallLocation", InstallDir);
                    key.SetValue("UninstallString", "\"" + targetExe + "\" --uninstall");
                    key.SetValue("NoModify", 1, RegistryValueKind.DWord);
                    key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                }
            }
        }

        internal static void UninstallApp(bool showMessage)
        {
            try { if (File.Exists(DesktopShortcutPath)) File.Delete(DesktopShortcutPath); } catch { }
            try { if (File.Exists(StartMenuShortcutPath)) File.Delete(StartMenuShortcutPath); } catch { }
            try { Registry.CurrentUser.DeleteSubKeyTree(UninstallRegKey, false); } catch { }

            string currentExe = Path.GetFullPath(Application.ExecutablePath);
            string targetExe = Path.GetFullPath(InstalledExePath);
            bool selfInInstallDir = string.Equals(currentExe, targetExe, StringComparison.OrdinalIgnoreCase);

            if (selfInInstallDir)
            {
                try
                {
                    Process.Start(new ProcessStartInfo
                    {
                        FileName = "cmd.exe",
                        Arguments = "/c timeout /t 2 /nobreak >nul & rmdir /s /q \"" + InstallDir + "\"",
                        WindowStyle = ProcessWindowStyle.Hidden,
                        CreateNoWindow = true,
                        UseShellExecute = false
                    });
                }
                catch { }
            }
            else
            {
                try
                {
                    if (Directory.Exists(InstallDir)) Directory.Delete(InstallDir, true);
                }
                catch { }
            }

            if (showMessage)
            {
                MessageBox.Show("Aplikasi Astronomy berhasil dihapus dari laptop.", AppName, MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
        }

        internal static bool IsInstalled()
        {
            return File.Exists(InstalledExePath) || File.Exists(DesktopShortcutPath) || File.Exists(StartMenuShortcutPath);
        }

        internal static Image LoadLogoImage()
        {
            try
            {
                Assembly asm = Assembly.GetExecutingAssembly();
                using (Stream stream = asm.GetManifestResourceStream("astronomy.png"))
                {
                    if (stream != null)
                    {
                        return Image.FromStream(stream);
                    }
                }
            }
            catch { }
            return null;
        }

        internal static Icon LoadAppIcon()
        {
            try
            {
                Assembly asm = Assembly.GetExecutingAssembly();
                using (Stream stream = asm.GetManifestResourceStream("astronomy.ico"))
                {
                    if (stream != null)
                    {
                        return new Icon(stream);
                    }
                }
            }
            catch { }
            return SystemIcons.Application;
        }
    }

    internal sealed class InstallerForm : Form
    {
        private readonly Button _installBtn;
        private readonly Button _uninstallBtn;
        private readonly Label _statusLabel;

        public InstallerForm()
        {
            Text = "Astronomy · Installer";
            Icon = Program.LoadAppIcon();
            ClientSize = new Size(470, 310);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.FromArgb(8, 15, 32);
            ForeColor = Color.FromArgb(238, 245, 255);
            Font = new Font("Segoe UI", 9.5f);

            PictureBox logo = new PictureBox
            {
                Location = new Point(26, 26),
                Size = new Size(88, 88),
                SizeMode = PictureBoxSizeMode.Zoom,
                BackColor = Color.Transparent,
                Image = Program.LoadLogoImage()
            };
            Controls.Add(logo);

            Label eyebrow = new Label
            {
                Text = "APLIKASI DESKTOP WINDOWS",
                Location = new Point(130, 28),
                AutoSize = true,
                ForeColor = Color.FromArgb(88, 180, 255),
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold)
            };
            Controls.Add(eyebrow);

            Label title = new Label
            {
                Text = "Astronomy · Learn & Play",
                Location = new Point(128, 48),
                AutoSize = true,
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 17f, FontStyle.Bold)
            };
            Controls.Add(title);

            Label desc = new Label
            {
                Text = "Pasang aplikasi Astronomy langsung ke Desktop & Start Menu laptopmu. Terbuka di jendela aplikasi sendiri tanpa tab browser.",
                Location = new Point(130, 84),
                Size = new Size(315, 56),
                ForeColor = Color.FromArgb(180, 198, 224),
                Font = new Font("Segoe UI", 9.5f)
            };
            Controls.Add(desc);

            Label features = new Label
            {
                Text = "✓  Ikon biru Astronomy di Desktop & pencarian Start Menu\n✓  Jendela aplikasi mandiri (tanpa tab browser baru)\n✓  Mulai fresh (log out awal) & mendukung mode Offline",
                Location = new Point(28, 148),
                Size = new Size(416, 62),
                ForeColor = Color.FromArgb(196, 214, 238),
                Font = new Font("Segoe UI", 9.2f)
            };
            Controls.Add(features);

            _statusLabel = new Label
            {
                Text = Program.IsInstalled()
                    ? "Astronomy sudah terpasang. Klik Install untuk pasang ulang / perbarui."
                    : "Siap dipasang. Klik tombol Install di bawah.",
                Location = new Point(28, 216),
                Size = new Size(416, 24),
                ForeColor = Color.FromArgb(131, 223, 176),
                Font = new Font("Segoe UI", 9f)
            };
            Controls.Add(_statusLabel);

            _installBtn = new Button
            {
                Text = "Install & Buka Astronomy",
                Location = new Point(28, 248),
                Size = new Size(276, 42),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(24, 118, 238),
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            _installBtn.FlatAppearance.BorderColor = Color.FromArgb(90, 182, 255);
            _installBtn.Click += OnInstallClick;
            Controls.Add(_installBtn);

            _uninstallBtn = new Button
            {
                Text = "Uninstall",
                Location = new Point(314, 248),
                Size = new Size(128, 42),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(25, 39, 64),
                ForeColor = Color.FromArgb(224, 234, 248),
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                Cursor = Cursors.Hand,
                Enabled = Program.IsInstalled()
            };
            _uninstallBtn.FlatAppearance.BorderColor = Color.FromArgb(72, 98, 138);
            _uninstallBtn.Click += OnUninstallClick;
            Controls.Add(_uninstallBtn);
        }

        private void OnInstallClick(object sender, EventArgs e)
        {
            _installBtn.Enabled = false;
            _statusLabel.Text = "Memasang Astronomy ke Desktop & Start Menu…";
            Application.DoEvents();
            try
            {
                Program.InstallApp();
                _statusLabel.Text = "Berhasil terpasang! Membuka aplikasi Astronomy…";
                _uninstallBtn.Enabled = true;
                Application.DoEvents();
                Program.LaunchStandaloneApp();
                Close();
            }
            catch (Exception ex)
            {
                _statusLabel.ForeColor = Color.FromArgb(255, 138, 152);
                _statusLabel.Text = "Gagal memasang: " + ex.Message;
                _installBtn.Enabled = true;
            }
        }

        private void OnUninstallClick(object sender, EventArgs e)
        {
            DialogResult confirm = MessageBox.Show(
                "Hapus aplikasi Astronomy dari Desktop & Start Menu?",
                "Uninstall Astronomy",
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Question
            );
            if (confirm != DialogResult.Yes) return;
            Program.UninstallApp(false);
            _uninstallBtn.Enabled = false;
            _statusLabel.Text = "Aplikasi Astronomy sudah dihapus dari laptop.";
        }
    }
}

using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Aaron AI Core v6.0 Setup")]
[assembly: AssemblyDescription("Official Installer for Aaron AI Core")]
[assembly: AssemblyCompany("Aaron AI Suite")]
[assembly: AssemblyProduct("Aaron AI Core v6.0")]
[assembly: AssemblyCopyright("Copyright © 2026 Aaron AI")]
[assembly: AssemblyVersion("6.0.0.0")]
[assembly: AssemblyFileVersion("6.0.0.0")]

namespace AaronAISetup
{
    public class SetupWizardForm : Form
    {
        private int currentStep = 0;
        private Panel contentPanel;
        private Button btnBack;
        private Button btnNext;
        private Button btnCancel;

        // Step 1: Directory selection
        private TextBox txtInstallDir;
        private Button btnBrowse;

        // Step 2: Options
        private CheckBox chkDesktopShortcut;
        private CheckBox chkStartMenuShortcut;
        private CheckBox chkLaunchAfter;

        // Step 3: Progress
        private ProgressBar progressBar;
        private Label lblStatus;

        // Colors
        private readonly Color bgDark = Color.FromArgb(11, 15, 25);
        private readonly Color cardBg = Color.FromArgb(17, 24, 39);
        private readonly Color textMain = Color.FromArgb(248, 250, 252);
        private readonly Color textMuted = Color.FromArgb(148, 163, 184);
        private readonly Color accent = Color.FromArgb(16, 185, 129);
        private readonly Color btnBg = Color.FromArgb(30, 41, 59);

        private string targetDir;

        public SetupWizardForm()
        {
            InitializeComponent();
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            targetDir = Path.Combine(localApp, @"Programs\Aaron AI Core");
            ShowStep(0);
        }

        private void InitializeComponent()
        {
            this.Text = "Установка — Aaron AI Core v6.0";
            this.Size = new Size(620, 440);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.BackColor = bgDark;
            this.ForeColor = textMain;
            this.Font = new Font("Segoe UI", 9.5F);

            try
            {
                using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("AaronLogoIco"))
                {
                    if (s != null) this.Icon = new Icon(s);
                }
            }
            catch { }

            // Header Banner
            Panel topBanner = new Panel
            {
                Dock = DockStyle.Top,
                Height = 70,
                BackColor = cardBg
            };

            Label lblTitle = new Label
            {
                Text = "⚡ Мастер установки Aaron AI Core v6.0",
                Font = new Font("Segoe UI", 14F, FontStyle.Bold),
                ForeColor = textMain,
                Location = new Point(24, 14),
                AutoSize = true
            };

            Label lblSub = new Label
            {
                Text = "Автономная установка рабочего пространства ИИ и интеграция с Windows",
                Font = new Font("Segoe UI", 9F),
                ForeColor = textMuted,
                Location = new Point(26, 42),
                AutoSize = true
            };

            topBanner.Controls.Add(lblTitle);
            topBanner.Controls.Add(lblSub);
            this.Controls.Add(topBanner);

            // Bottom Nav
            Panel bottomPanel = new Panel
            {
                Dock = DockStyle.Bottom,
                Height = 60,
                BackColor = cardBg
            };

            btnCancel = new Button
            {
                Text = "Отмена",
                Size = new Size(100, 34),
                Location = new Point(488, 13),
                BackColor = btnBg,
                ForeColor = textMain,
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand
            };
            btnCancel.FlatAppearance.BorderColor = Color.FromArgb(51, 65, 85);
            btnCancel.Click += (s, e) => this.Close();

            btnNext = new Button
            {
                Text = "Далее >",
                Size = new Size(110, 34),
                Location = new Point(368, 13),
                BackColor = accent,
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat,
                Font = new Font("Segoe UI", 9.5F, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            btnNext.FlatAppearance.BorderSize = 0;
            btnNext.Click += OnNextClicked;

            btnBack = new Button
            {
                Text = "< Назад",
                Size = new Size(100, 34),
                Location = new Point(258, 13),
                BackColor = btnBg,
                ForeColor = textMain,
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Enabled = false
            };
            btnBack.FlatAppearance.BorderColor = Color.FromArgb(51, 65, 85);
            btnBack.Click += OnBackClicked;

            bottomPanel.Controls.Add(btnBack);
            bottomPanel.Controls.Add(btnNext);
            bottomPanel.Controls.Add(btnCancel);
            this.Controls.Add(bottomPanel);

            // Content
            contentPanel = new Panel
            {
                Dock = DockStyle.Fill,
                BackColor = bgDark,
                Padding = new Padding(24)
            };
            this.Controls.Add(contentPanel);
        }

        private void ShowStep(int step)
        {
            currentStep = step;
            contentPanel.Controls.Clear();
            btnBack.Enabled = (step > 0 && step < 3);

            if (step == 0) // Welcome
            {
                btnNext.Text = "Далее >";
                btnNext.Enabled = true;

                Label welcomeHeader = new Label
                {
                    Text = "Добро пожаловать в программу установки Aaron AI Core",
                    Font = new Font("Segoe UI", 12F, FontStyle.Bold),
                    ForeColor = textMain,
                    Location = new Point(24, 20),
                    AutoSize = true
                };

                Label welcomeDesc = new Label
                {
                    Text = "Программа установит Aaron AI Core v6.0 на ваш компьютер.\n\n" +
                           "В состав сборки входит:\n" +
                           "• Модульное ядро Aaron AI Core v6.0 (Cloud API, Local Qwen, Offline RAG)\n" +
                           "• Автономный Launcher для фоновой загрузки зависимостей\n" +
                           "• Интеграция с Панелью задач Windows и Google OAuth 2.0\n" +
                           "• Создание удобных ярлыков на Рабочем столе и в меню Пуск\n\n" +
                           "Нажмите «Далее», чтобы продолжить установку.",
                    Font = new Font("Segoe UI", 9.5F),
                    ForeColor = textMuted,
                    Location = new Point(26, 60),
                    Size = new Size(540, 180)
                };

                contentPanel.Controls.Add(welcomeHeader);
                contentPanel.Controls.Add(welcomeDesc);
            }
            else if (step == 1) // Choose destination
            {
                btnNext.Text = "Далее >";
                btnNext.Enabled = true;

                Label lblPrompt = new Label
                {
                    Text = "Выберите папку для установки приложения:",
                    Font = new Font("Segoe UI", 10.5F, FontStyle.Bold),
                    ForeColor = textMain,
                    Location = new Point(24, 20),
                    AutoSize = true
                };

                Label lblSub = new Label
                {
                    Text = "Программа будет установлена в следующую папку.",
                    Font = new Font("Segoe UI", 9F),
                    ForeColor = textMuted,
                    Location = new Point(26, 48),
                    AutoSize = true
                };

                txtInstallDir = new TextBox
                {
                    Text = targetDir,
                    Location = new Point(26, 85),
                    Size = new Size(420, 30),
                    BackColor = cardBg,
                    ForeColor = textMain,
                    BorderStyle = BorderStyle.FixedSingle,
                    Font = new Font("Segoe UI", 9.5F)
                };

                btnBrowse = new Button
                {
                    Text = "Обзор...",
                    Location = new Point(456, 84),
                    Size = new Size(95, 30),
                    BackColor = btnBg,
                    ForeColor = textMain,
                    FlatStyle = FlatStyle.Flat,
                    Cursor = Cursors.Hand
                };
                btnBrowse.FlatAppearance.BorderColor = Color.FromArgb(51, 65, 85);
                btnBrowse.Click += (s, e) =>
                {
                    using (FolderBrowserDialog fbd = new FolderBrowserDialog())
                    {
                        fbd.SelectedPath = txtInstallDir.Text;
                        if (fbd.ShowDialog() == DialogResult.OK)
                        {
                            txtInstallDir.Text = fbd.SelectedPath;
                        }
                    }
                };

                Label lblNote = new Label
                {
                    Text = "Требуется на диске: ~5 МБ для ядра (библиотеки Python докачиваются автоматически).",
                    Font = new Font("Segoe UI", 8.5F),
                    ForeColor = textMuted,
                    Location = new Point(26, 130),
                    AutoSize = true
                };

                contentPanel.Controls.Add(lblPrompt);
                contentPanel.Controls.Add(lblSub);
                contentPanel.Controls.Add(txtInstallDir);
                contentPanel.Controls.Add(btnBrowse);
                contentPanel.Controls.Add(lblNote);
            }
            else if (step == 2) // Options
            {
                btnNext.Text = "Установить";
                btnNext.Enabled = true;

                Label lblPrompt = new Label
                {
                    Text = "Дополнительные задачи:",
                    Font = new Font("Segoe UI", 11F, FontStyle.Bold),
                    ForeColor = textMain,
                    Location = new Point(24, 20),
                    AutoSize = true
                };

                Label lblSub = new Label
                {
                    Text = "Выберите ярлыки, которые необходимо создать:",
                    Font = new Font("Segoe UI", 9F),
                    ForeColor = textMuted,
                    Location = new Point(26, 48),
                    AutoSize = true
                };

                chkDesktopShortcut = new CheckBox
                {
                    Text = "Создать ярлык на Рабочем столе (Desktop Shortcut)",
                    Checked = true,
                    ForeColor = textMain,
                    Location = new Point(30, 85),
                    Size = new Size(500, 26)
                };

                chkStartMenuShortcut = new CheckBox
                {
                    Text = "Создать ярлык в меню «Пуск» (Start Menu)",
                    Checked = true,
                    ForeColor = textMain,
                    Location = new Point(30, 118),
                    Size = new Size(500, 26)
                };

                chkLaunchAfter = new CheckBox
                {
                    Text = "Запустить Aaron AI Core сразу после завершения установки",
                    Checked = true,
                    ForeColor = accent,
                    Font = new Font("Segoe UI", 9.5F, FontStyle.Bold),
                    Location = new Point(30, 160),
                    Size = new Size(500, 26)
                };

                contentPanel.Controls.Add(lblPrompt);
                contentPanel.Controls.Add(lblSub);
                contentPanel.Controls.Add(chkDesktopShortcut);
                contentPanel.Controls.Add(chkStartMenuShortcut);
                contentPanel.Controls.Add(chkLaunchAfter);
            }
            else if (step == 3) // Installing
            {
                btnBack.Enabled = false;
                btnNext.Enabled = false;
                btnCancel.Enabled = false;

                Label lblHeader = new Label
                {
                    Text = "Установка Aaron AI Core v6.0...",
                    Font = new Font("Segoe UI", 11F, FontStyle.Bold),
                    ForeColor = textMain,
                    Location = new Point(24, 20),
                    AutoSize = true
                };

                lblStatus = new Label
                {
                    Text = "Подготовка файлов...",
                    Font = new Font("Segoe UI", 9F),
                    ForeColor = textMuted,
                    Location = new Point(26, 50),
                    Size = new Size(520, 22)
                };

                progressBar = new ProgressBar
                {
                    Location = new Point(26, 85),
                    Size = new Size(520, 26),
                    Style = ProgressBarStyle.Continuous,
                    Value = 0
                };

                contentPanel.Controls.Add(lblHeader);
                contentPanel.Controls.Add(lblStatus);
                contentPanel.Controls.Add(progressBar);

                Thread worker = new Thread(DoInstallation);
                worker.IsBackground = true;
                worker.Start();
            }
            else if (step == 4) // Finish
            {
                btnBack.Visible = false;
                btnCancel.Visible = false;
                btnNext.Text = "Завершить";
                btnNext.Enabled = true;

                Label lblDoneTitle = new Label
                {
                    Text = "Установка успешно завершена!",
                    Font = new Font("Segoe UI", 13F, FontStyle.Bold),
                    ForeColor = accent,
                    Location = new Point(24, 25),
                    AutoSize = true
                };

                Label lblDoneDesc = new Label
                {
                    Text = "Приложение Aaron AI Core v6.0 успешно установлено на ваш компьютер.\n\n" +
                           "Папка установки:\n" + targetDir + "\n\n" +
                           "Созданы все необходимые ярлыки интеграции с Windows.\n" +
                           "Нажмите «Завершить» для выхода из программы установки.",
                    Font = new Font("Segoe UI", 9.5F),
                    ForeColor = textMuted,
                    Location = new Point(26, 68),
                    Size = new Size(530, 160)
                };

                contentPanel.Controls.Add(lblDoneTitle);
                contentPanel.Controls.Add(lblDoneDesc);
            }
        }

        private void OnNextClicked(object sender, EventArgs e)
        {
            if (currentStep == 1)
            {
                targetDir = txtInstallDir.Text.Trim();
                if (string.IsNullOrEmpty(targetDir)) return;
            }
            if (currentStep == 4)
            {
                if (chkLaunchAfter != null && chkLaunchAfter.Checked)
                {
                    string launcherPath = Path.Combine(targetDir, "Aaron_AI_Launcher.exe");
                    if (File.Exists(launcherPath))
                    {
                        try { Process.Start(launcherPath); } catch { }
                    }
                }
                this.Close();
                return;
            }
            ShowStep(currentStep + 1);
        }

        private void OnBackClicked(object sender, EventArgs e)
        {
            if (currentStep > 0)
            {
                ShowStep(currentStep - 1);
            }
        }

        private void UpdateProgress(int value, string text)
        {
            if (this.InvokeRequired)
            {
                this.BeginInvoke(new Action<int, string>(UpdateProgress), value, text);
                return;
            }
            progressBar.Value = Math.Max(0, Math.Min(100, value));
            lblStatus.Text = text;
        }

        private void DoInstallation()
        {
            try
            {
                UpdateProgress(10, "Создание папки назначения...");
                Directory.CreateDirectory(targetDir);

                // Unpack payload
                string[] resources = new string[]
                {
                    "AaronLauncherExe:Aaron_AI_Launcher.exe",
                    "AaronCorePy:aaron_ai_core.py",
                    "AaronLogoIco:logo.ico",
                    "AaronMascotPng:guide_mascot.png",
                    "AaronCredsJson:credentials.json",
                    "AaronReqsTxt:requirements.txt"
                };

                int idx = 0;
                foreach (string r in resources)
                {
                    string[] parts = r.Split(':');
                    string resName = parts[0];
                    string fileName = parts[1];
                    string destPath = Path.Combine(targetDir, fileName);

                    UpdateProgress(20 + (idx * 10), "Извлечение: " + fileName + "...");
                    using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream(resName))
                    {
                        if (s != null)
                        {
                            using (FileStream fs = new FileStream(destPath, FileMode.Create, FileAccess.Write))
                            {
                                s.CopyTo(fs);
                            }
                        }
                    }
                    idx++;
                }

                // Create uninstaller batch
                string uninstallerPath = Path.Combine(targetDir, "uninstall.cmd");
                string uninstContent = "@echo off\r\n" +
                                      "chcp 65001 >nul\r\n" +
                                      "echo Удаление Aaron AI Core...\r\n" +
                                      "taskkill /f /im Aaron_AI_Launcher.exe >nul 2>&1\r\n" +
                                      "del /f /q \"%USERPROFILE%\\Desktop\\Aaron AI Core.lnk\" >nul 2>&1\r\n" +
                                      "rmdir /s /q \"%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Aaron AI Core\" >nul 2>&1\r\n" +
                                      "echo Ярлыки удалены. Вы можете удалить папку: " + targetDir + "\r\n" +
                                      "pause\r\n";
                File.WriteAllText(uninstallerPath, uninstContent, Encoding.UTF8);

                // Shortcuts
                string launcherExe = Path.Combine(targetDir, "Aaron_AI_Launcher.exe");
                string iconPath = Path.Combine(targetDir, "logo.ico");

                if (chkDesktopShortcut != null && chkDesktopShortcut.Checked)
                {
                    UpdateProgress(80, "Создание ярлыка на Рабочем столе...");
                    string desktopDir = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                    CreateShortcut(Path.Combine(desktopDir, "Aaron AI Core.lnk"), launcherExe, targetDir, iconPath);
                }

                if (chkStartMenuShortcut != null && chkStartMenuShortcut.Checked)
                {
                    UpdateProgress(90, "Создание ярлыка в меню «Пуск»...");
                    string programsDir = Environment.GetFolderPath(Environment.SpecialFolder.Programs);
                    string startMenuDir = Path.Combine(programsDir, "Aaron AI Core");
                    Directory.CreateDirectory(startMenuDir);
                    CreateShortcut(Path.Combine(startMenuDir, "Aaron AI Core.lnk"), launcherExe, targetDir, iconPath);
                }

                // Registry AppUserModelID
                try
                {
                    Microsoft.Win32.RegistryKey key = Microsoft.Win32.Registry.CurrentUser.CreateSubKey(@"Software\Classes\AppUserModelId\AaronAI.Core.DesktopSuite.v6");
                    if (key != null)
                    {
                        key.SetValue("DisplayName", "Aaron AI Core");
                        key.SetValue("IconUri", iconPath);
                        key.Close();
                    }
                }
                catch { }

                UpdateProgress(100, "Установка успешно завершена!");
                Thread.Sleep(400);

                this.BeginInvoke(new Action(() => ShowStep(4)));
            }
            catch (Exception ex)
            {
                this.BeginInvoke(new Action(() =>
                {
                    MessageBox.Show("Ошибка при установке:\n" + ex.Message, "Ошибка установки", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    this.Close();
                }));
            }
        }

        private void CreateShortcut(string shortcutPath, string targetPath, string workingDir, string iconPath)
        {
            try
            {
                Type shellType = Type.GetTypeFromProgID("WScript.Shell");
                if (shellType != null)
                {
                    object shell = Activator.CreateInstance(shellType);
                    object shortcut = shellType.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { shortcutPath });
                    Type scType = shortcut.GetType();
                    scType.InvokeMember("TargetPath", BindingFlags.SetProperty, null, shortcut, new object[] { targetPath });
                    scType.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, shortcut, new object[] { workingDir });
                    scType.InvokeMember("Description", BindingFlags.SetProperty, null, shortcut, new object[] { "Aaron AI Core v6.0 — Multimodal AI Suite" });
                    if (File.Exists(iconPath))
                    {
                        scType.InvokeMember("IconLocation", BindingFlags.SetProperty, null, shortcut, new object[] { iconPath });
                    }
                    scType.InvokeMember("Save", BindingFlags.InvokeMethod, null, shortcut, null);
                }
            }
            catch { }
        }

        [STAThread]
        public static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupWizardForm());
        }
    }
}

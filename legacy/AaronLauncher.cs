using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Aaron AI Core v6.0 — Native Instant Launcher")]
[assembly: AssemblyDescription("Instant Native Launcher for Aaron AI Core")]
[assembly: AssemblyCompany("Aaron AI Suite")]
[assembly: AssemblyProduct("Aaron AI Core v6.0")]
[assembly: AssemblyCopyright("Copyright © 2026 Aaron AI")]
[assembly: AssemblyVersion("6.0.0.0")]
[assembly: AssemblyFileVersion("6.0.0.0")]

namespace AaronAILauncher
{
    public static class Program
    {
        private static void ExtractResourceIfMissingOrUpdated(string resourceName, string targetPath)
        {
            try
            {
                using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream(resourceName))
                {
                    if (s == null) return;
                    if (File.Exists(targetPath))
                    {
                        FileInfo fi = new FileInfo(targetPath);
                        if (fi.Length == s.Length) return;
                        try { File.SetAttributes(targetPath, FileAttributes.Normal); } catch { }
                    }
                    using (FileStream fs = new FileStream(targetPath, FileMode.Create, FileAccess.Write))
                    {
                        s.CopyTo(fs);
                    }
                }
            }
            catch { }
        }

        private static string FindPythonWindowless()
        {
            string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string[] versions = new string[] { "Python313", "Python312", "Python311", "Python310", "Python39", "Python38" };

            foreach (string ver in versions)
            {
                string c1 = Path.Combine(localAppData, "Programs", "Python", ver, "pythonw.exe");
                if (File.Exists(c1)) return c1;
                string c2 = Path.Combine(progFiles, ver, "pythonw.exe");
                if (File.Exists(c2)) return c2;
                string c3 = Path.Combine(@"C:\", ver, "pythonw.exe");
                if (File.Exists(c3)) return c3;
            }
            return "pythonw.exe";
        }

        [STAThread]
        public static void Main()
        {
            try
            {
                string exeDir = AppDomain.CurrentDomain.BaseDirectory;
                string localPy = Path.Combine(exeDir, "aaron_ai_core.py");
                string workDir = exeDir;
                string targetPy = localPy;

                string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                string hiddenEngineDir = Path.Combine(localAppData, "AaronAICore", ".engine_core");
                bool inEngineDir = exeDir.TrimEnd('\\', '/').Equals(hiddenEngineDir.TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase);

                if (!File.Exists(localPy) || inEngineDir)
                {
                    Directory.CreateDirectory(hiddenEngineDir);
                    workDir = hiddenEngineDir;
                    targetPy = Path.Combine(hiddenEngineDir, "aaron_ai_core.py");

                    ExtractResourceIfMissingOrUpdated("AaronCorePy", targetPy);
                    ExtractResourceIfMissingOrUpdated("AaronNativeDll", Path.Combine(hiddenEngineDir, "aaron_native_core.dll"));
                    ExtractResourceIfMissingOrUpdated("AaronLogoIco", Path.Combine(hiddenEngineDir, "logo.ico"));
                    ExtractResourceIfMissingOrUpdated("AaronMascotPng", Path.Combine(hiddenEngineDir, "guide_mascot.png"));
                    ExtractResourceIfMissingOrUpdated("AaronCredsJson", Path.Combine(hiddenEngineDir, "credentials.json"));
                }

                string pyw = FindPythonWindowless();
                ProcessStartInfo psi = new ProcessStartInfo
                {
                    FileName = pyw,
                    Arguments = "\"" + targetPy + "\"",
                    WorkingDirectory = workDir,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden
                };
                Process.Start(psi);
            }
            catch (Exception ex)
            {
                MessageBox.Show("Ошибка запуска Aaron AI Core:\n" + ex.Message, "Aaron AI Core", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
}

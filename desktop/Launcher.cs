using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("ResolveAI")]
[assembly: AssemblyProduct("ResolveAI")]
class ResolveAI {
    [STAThread]
    static int Main() {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string runtime = Path.Combine(root, "runtime", "pythonw.exe");
        if (!File.Exists(runtime))
            runtime = Path.Combine(root, "backend", ".venv", "Scripts", "pythonw.exe");
        try {
            var p = new ProcessStartInfo(runtime, "\"" + Path.Combine(root,"backend","desktop_app.py") + "\"");
            p.WorkingDirectory = root;
            p.UseShellExecute = false;
            using (var process = Process.Start(p)) {
                process.WaitForExit();
                return process.ExitCode;
            }
        } catch (Exception e) {
            MessageBox.Show(e.Message, "ResolveAI could not start");
            return 1;
        }
    }
}

using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;

[assembly: AssemblyTitle("CopyCat VS")]
[assembly: AssemblyProduct("CopyCat VS")]
[assembly: AssemblyVersion("1.2.0.0")]

internal static class Launcher
{
    const string UvRelease = "https://github.com/astral-sh/uv/releases/download/0.10.12/uv-x86_64-pc-windows-msvc.zip";
    const string UvSha256 = "4c1d55501869b3330d4aabf45ad6024ce2367e0f3af83344395702d272c22e88";
    const string WebApp = "http://127.0.0.1:3927/";
    static readonly string Home = Path.GetFullPath(Environment.GetEnvironmentVariable("COPYCAT_HOME") ??
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "CopyCatVS"));

    static string Digest(Stream data)
    {
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant();
    }

    static string ExtractApp()
    {
        using (var data = Assembly.GetExecutingAssembly().GetManifestResourceStream("CopyCat.zip"))
        {
            var target = Path.Combine(Home, "app-" + Digest(data).Substring(0, 12));
            if (Directory.Exists(target)) return target;
            data.Position = 0;
            var staging = target + "." + Guid.NewGuid().ToString("N");
            using (var zip = new ZipArchive(data, ZipArchiveMode.Read)) zip.ExtractToDirectory(staging);
            Directory.Move(staging, target);
            return target;
        }
    }

    static string InstallUv()
    {
        var uv = Path.Combine(Home, "uv-0.10.12.exe");
        if (File.Exists(uv)) return uv;
        Console.WriteLine("Downloading the Windows setup tool...");
        var archive = Path.Combine(Home, "uv.zip");
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        using (var web = new WebClient())
        {
            web.Headers[HttpRequestHeader.UserAgent] = "CopyCatVS/1.2";
            web.DownloadFile(UvRelease, archive);
        }
        using (var file = File.OpenRead(archive))
            if (Digest(file) != UvSha256) throw new InvalidDataException("Setup tool checksum did not match.");
        using (var zip = ZipFile.OpenRead(archive)) zip.GetEntry("uv.exe").ExtractToFile(uv + ".part", true);
        File.Move(uv + ".part", uv);
        File.Delete(archive);
        return uv;
    }

    static void Run(string tool, string args)
    {
        var info = new ProcessStartInfo(tool, args) { UseShellExecute = false };
        using (var child = Process.Start(info))
        {
            child.WaitForExit();
            if (child.ExitCode != 0) throw new InvalidOperationException(Path.GetFileName(tool) + " exited with code " + child.ExitCode + ".");
        }
    }

    static void Set(string key, string value) { Environment.SetEnvironmentVariable(key, value); }

    static int Launch(string[] args)
    {
        Console.Title = "CopyCat VS";
        Console.WriteLine("CopyCat VS  |  Local English and Hindi speech\n");
        Directory.CreateDirectory(Home);
        var package = ExtractApp();
        Directory.SetCurrentDirectory(package);
        var runtime = Path.Combine(Home, "runtime");
        var python = Path.Combine(runtime, "Scripts", "python.exe");
        var install = Path.Combine(Home, "installed.txt");
        var last = File.Exists(install) ? File.ReadAllLines(install) : new string[0];
        var mode = last.Length == 2 ? last[1] : "";
        bool serve = Array.IndexOf(args, "--serve") >= 0;
        bool repair = Array.IndexOf(args, "--setup") >= 0;
        if (Array.IndexOf(args, "--cpu") >= 0) mode = "cpu";
        else if (Array.IndexOf(args, "--nvidia") >= 0) mode = "nvidia";
        else if (repair || (mode != "cpu" && mode != "nvidia"))
        {
            Console.WriteLine("First setup downloads Python, dependencies and 3.9 GB of speech models.");
            Console.WriteLine("Files stay on this computer: " + Home);
            Console.WriteLine("Noncommercial use only. Use your own voice or get permission first.");
            Console.WriteLine("Model terms and credits: " + Path.Combine(package, "NOTICE.txt"));
            Console.WriteLine("\n  1   Standard CPU - Windows x64, 16 GB RAM recommended");
            Console.WriteLine("  2   NVIDIA GPU - recent drivers and 8 GB VRAM recommended");
            Console.WriteLine("  L   Read model terms and credits");
            while (true)
            {
                Console.Write("Choose 1 or 2 to set up, L to review terms, or Q to quit: ");
                var choice = Console.ReadLine();
                if (choice == null || choice.Equals("Q", StringComparison.OrdinalIgnoreCase)) return 0;
                if (choice == "1" || choice == "2") { mode = choice == "1" ? "cpu" : "nvidia"; break; }
                if (choice.Equals("L", StringComparison.OrdinalIgnoreCase)) Process.Start(Path.Combine(package, "NOTICE.txt"));
            }
        }
        Set("COPYCAT_HOME", Home);
        Set("UV_PROJECT_ENVIRONMENT", runtime);
        Set("UV_CACHE_DIR", Path.Combine(Home, "cache"));
        // uv creates a minor-version junction, which exFAT media do not support.
        // Keep the interpreter on the local Windows volume even with an external data root.
        var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        Set("UV_PYTHON_INSTALL_DIR", Path.Combine(local, "CopyCatVS", "python"));
        Set("UV_PYTHON_BIN_DIR", Path.Combine(local, "CopyCatVS", "bin"));
        Set("UV_PYTHON_NO_REGISTRY", "1");
        if (new DriveInfo(Path.GetPathRoot(Home)).DriveFormat != "NTFS") Set("UV_LINK_MODE", "copy");
        Set("UV_HTTP_TIMEOUT", "180");
        Set("UV_NO_PROGRESS", "1");
        Set("PYTHONHOME", null);
        Set("PYTHONPATH", null);
        Set("VIRTUAL_ENV", null);
        Set("HF_HOME", Path.Combine(Home, "hf"));
        Set("HF_HUB_OFFLINE", "1");
        Set("HF_HUB_DISABLE_TELEMETRY", "1");
        Set("PYTHONUTF8", "1");
        Set("PYTHONNOUSERSITE", "1");
        if (repair || !File.Exists(python) || last.Length != 2 || last[0] != package || last[1] != mode)
        {
            var uv = InstallUv();
            Console.WriteLine("Setting up the private " + mode + " runtime...");
            Run(uv, "python install 3.11.15 --no-bin --no-registry");
            Run(uv, "sync --frozen --managed-python --python 3.11.15 --no-dev --no-install-project --extra " + mode);
            File.WriteAllLines(install, new string[] { package, mode });
        }
        Run(python, "-B app/models.py");
        Console.WriteLine("\nOpening CopyCat VS. Keep this window open while working. Press Ctrl+C to quit.");
        Console.WriteLine("Exports: " + Path.Combine(Home, "exports"));
        Run(python, "-B -u app/server.py" + (serve ? " --serve" : ""));
        return 0;
    }

    static int Main(string[] args)
    {
        bool first;
        using (var mutex = new Mutex(true, @"Local\CopyCatVS-3927", out first))
        {
            try
            {
                if (!first) { Process.Start(WebApp); return 0; }
                return Launch(args);
            }
            catch (Exception error)
            {
                Console.Error.WriteLine("\nCopyCat VS could not start: " + error.Message);
                Console.Error.WriteLine("Check free space and your connection. For missing DLLs, install Microsoft's x64 Visual C++ runtime: https://aka.ms/vs/17/release/vc_redist.x64.exe");
                Console.Error.WriteLine("Relaunch to resume downloads, or run with --setup to change the runtime.");
                if (!Console.IsInputRedirected && Array.IndexOf(args, "--serve") < 0) { Console.WriteLine("Press Enter to exit."); Console.ReadLine(); }
                return 1;
            }
        }
    }
}

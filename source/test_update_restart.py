import os, subprocess, sys, tempfile
from pathlib import Path
from PyQt5.QtCore import QCoreApplication, QTimer
from update_signal import listen

if len(sys.argv)>1 and sys.argv[1]=='--pet':
    app=QCoreApplication([])
    check=listen(app)
    timer=QTimer()
    timer.timeout.connect(check)
    timer.start(100)
    QTimer.singleShot(12000,lambda:app.exit(3))
    print(os.getpid(),flush=True)
    sys.exit(app.exec_())

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'Probe.cs'
        src.write_text('''using System.Diagnostics;
partial class Launcher {
 public static int ProbeMain(string[] args) {
   using(var p=Process.GetProcessById(int.Parse(args[0]))) {
     try { StopForUpdate(p); } catch (System.Exception e) { System.Console.WriteLine(e.GetType().Name);return 2; }
     return p.HasExited ? 0:1;
   }
 }
}
class Test { public static int Main(string[] args) {return Launcher.ProbeMain(args);} }
''')
        exe=Path(td)/'probe.exe'
        subprocess.run([os.environ['WINDIR']+r'\Microsoft.NET\Framework64\v4.0.30319\csc.exe','/nologo','/main:Test','/out:'+str(exe),
            '/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:System.Web.Extensions.dll',
            '/r:System.Windows.Forms.dll','/r:System.Drawing.dll','UpdateLauncher.cs','FileDelta.cs',str(src)],check=True)
        with subprocess.Popen([sys.executable,__file__,'--pet'],stdout=subprocess.PIPE) as pet:
            pid=int(pet.stdout.readline())
            assert pet.poll() is None
            subprocess.run([str(exe),str(pid)],check=True,timeout=12)
            assert pet.wait(2)==0
            print("Updater requested clean Qt exit and waited for the old process")

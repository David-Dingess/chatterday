# Takes the shared browser's Chrome windows out of the taskbar and Alt+Tab (chrome-host.cjs runs this once Chrome is
# up). They are parked far off the screen already; this keeps the host from tripping over a second Chrome icon.
# Prints how many windows it changed.
param([Parameter(Mandatory = $true)][int]$ProcessId)
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class ChatterdayTuck {
  delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc f, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr h, uint cmd);
  [DllImport("user32.dll", EntryPoint = "GetWindowLongPtrW")] static extern IntPtr GetLong(IntPtr h, int i);
  [DllImport("user32.dll", EntryPoint = "SetWindowLongPtrW")] static extern IntPtr SetLong(IntPtr h, int i, IntPtr v);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int c);
  public static int Run(uint pid) {
    int n = 0;
    EnumWindows((h, l) => {
      uint p; GetWindowThreadProcessId(h, out p);
      if (p != pid || !IsWindowVisible(h) || GetWindow(h, 4) != IntPtr.Zero) return true;        // (4: its owner; a window of its own has none)
      long ex = GetLong(h, -20).ToInt64();                                                       // (-20: the extended style)
      if ((ex & 0x80) != 0) return true;                                                         // a tool window already
      ShowWindow(h, 0);                                                                          // the taskbar only notices the change on a window shown afresh
      SetLong(h, -20, new IntPtr((ex | 0x80) & ~0x40000L));                                      // tool window, and not an "app window"
      ShowWindow(h, 4);                                                                          // shown again, without taking the keyboard
      n++;
      return true;
    }, IntPtr.Zero);
    return n;
  }
}
"@
# (the publishing window opens a moment after the first: twice, a few seconds apart, catches both)
$n = [ChatterdayTuck]::Run([uint32]$ProcessId)
Start-Sleep -Seconds 4
$n += [ChatterdayTuck]::Run([uint32]$ProcessId)
$n

package main

import (
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
)

func init() {
	setupLinux = ensureLinux
	pickExport = linuxSave
	revealExport = func(path string) error {
		cmd := exec.Command("xdg-open", filepath.Dir(path))
		if err := cmd.Start(); err != nil {
			return err
		}
		go cmd.Wait()
		return nil
	}
}

// The picker owns filename selection and overwrite confirmation. The model
// supplies only the validated basename. Never pass a shell expression.
func linuxSave(name string) (string, error) {
	if os.Getenv("DISPLAY") == "" && os.Getenv("WAYLAND_DISPLAY") == "" {
		return "", errors.New("Save As unavailable without a desktop session. Use Download via ChatGPT")
	}
	const title = "Xel 3D Studio - Save As"
	var cmd *exec.Cmd
	if zen, err := exec.LookPath("zenity"); err == nil {
		cmd = exec.Command(zen, "--file-selection", "--save", "--confirm-overwrite", "--title="+title, "--filename="+name)
	} else if kde, err := exec.LookPath("kdialog"); err == nil {
		cmd = exec.Command(kde, "--title", title, "--getsavefilename", name, "*"+filepath.Ext(name))
	} else {
		cmd = exec.Command("python3", "-I", "-c", `import tkinter as tk,sys,os
from tkinter import filedialog
root=tk.Tk()
root.withdraw()
path=filedialog.asksaveasfilename(parent=root,title=sys.argv[1],initialdir=os.path.expanduser("~"),initialfile=sys.argv[2],defaultextension=os.path.splitext(sys.argv[2])[1],confirmoverwrite=True)
root.destroy()
print(path or "")`, title, name)
	}
	if home, e := os.UserHomeDir(); e == nil {
		cmd.Dir = home
	}
	b, err := cmd.Output()
	if err != nil {
		var exit *exec.ExitError
		if errors.As(err, &exit) && exit.ExitCode() == 1 && (len(exit.Stderr) == 0 || !strings.Contains(string(exit.Stderr), "Traceback") && !strings.Contains(string(exit.Stderr), "Error")) {
			return "", saveCancelled
		}
		return "", fmt.Errorf("Save As unavailable. Install Zenity, KDialog or python3-tk, or use Download via ChatGPT (%w)", err)
	}
	path := strings.TrimSuffix(string(b), "\n")
	if path == "" {
		return "", saveCancelled
	}
	if strings.ContainsAny(path, "\r\n") {
		return "", errors.New("Select a single file")
	}
	return path, nil
}

// Run installation only on an explicit engine check or workspace open. A
// plain tools/list during discovery must never download or install packages.
func ensureLinux() error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	ctx, cancel := context.WithTimeout(setupContext, 30*time.Minute)
	defer cancel()
	script := filepath.Join(filepath.Dir(exe), "install.py")
	cmd := exec.CommandContext(ctx, "python3", "-I", "-B", script)
	cmd.Dir = filepath.Dir(script)
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	cmd.Cancel = func() error { return syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL) }
	cmd.WaitDelay = 5 * time.Second
	// Keep installation diagnostics off the MCP transport.
	if _, err = cmd.Output(); err != nil {
		var exit *exec.ExitError
		if errors.As(err, &exit) {
			detail := strings.TrimSpace(string(exit.Stderr))
			if len(detail) > 650 {
				detail = detail[len(detail)-650:]
			}
			return fmt.Errorf("Linux engine setup failed: %s", detail)
		}
		return fmt.Errorf("Linux setup requires Python 3.11 or newer: %w", err)
	}
	return nil
}

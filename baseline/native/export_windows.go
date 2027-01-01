package main

import (
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"time"
	"unicode/utf16"
	"unsafe"
)

// Win64 OPENFILENAMEW, including the reserved fields at the end.
type saveDialog struct {
	size                           uint32
	owner, instance                uintptr
	filter, custom                 *uint16
	maxCustom, index               uint32
	file                           *uint16
	maxFile                        uint32
	fileTitle                      *uint16
	maxTitle                       uint32
	initial, title                 *uint16
	flags                          uint32
	offset, extension              uint16
	defaultExtension               *uint16
	data, hook, template, reserved uintptr
	reservedSize, flagsEx          uint32
}

func init() {
	setupLock = func() (func(), error) {
		home, err := engineHome()
		if err != nil {
			return nil, err
		}
		if err = os.MkdirAll(filepath.Dir(home), 0700); err != nil {
			return nil, err
		}
		deadline := time.Now().Add(20 * time.Minute)
		for {
			h, e := syscall.CreateFile(wide(home+".lock"), syscall.GENERIC_WRITE, 0, nil, syscall.OPEN_ALWAYS, syscall.FILE_ATTRIBUTE_NORMAL, 0)
			if e == nil {
				return func() { syscall.CloseHandle(h) }, nil
			}
			if e != syscall.Errno(32) || time.Now().After(deadline) {
				return nil, e
			}
			select {
			case <-setupContext.Done():
				return nil, setupContext.Err()
			case <-time.After(500 * time.Millisecond):
			}
		}
	}
	pickExport = windowsSave
	revealExport = windowsFolder
}
func wide(s string) *uint16 { p, _ := syscall.UTF16PtrFromString(s); return p }
func windowsSave(name string) (string, error) {
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()
	dlg := syscall.NewLazyDLL("comdlg32.dll")
	ext := strings.TrimPrefix(filepath.Ext(name), ".")
	filter := utf16.Encode([]rune(strings.ToUpper(ext) + " file (*." + ext + ")\x00*." + ext + "\x00\x00"))
	filename := make([]uint16, 32768)
	text, err := syscall.UTF16FromString(name)
	if err != nil {
		return "", err
	}
	copy(filename, text)
	d := saveDialog{index: 1, filter: &filter[0], file: &filename[0], maxFile: uint32(len(filename)), title: wide("Xel 3D Studio - Save As"), defaultExtension: wide(ext),
		// EXPLORER, NOCHANGEDIR, OVERWRITEPROMPT, PATHMUSTEXIST, HIDEREADONLY,
		// NOTESTFILECREATE, DONTADDTORECENT, NODEREFERENCELINKS.
		flags: 0x80000 | 8 | 2 | 0x800 | 4 | 0x10000 | 0x2000000 | 0x100000}
	d.size = uint32(unsafe.Sizeof(d))
	ok, _, _ := dlg.NewProc("GetSaveFileNameW").Call(uintptr(unsafe.Pointer(&d)))
	runtime.KeepAlive(&d)
	if ok == 0 {
		code, _, _ := dlg.NewProc("CommDlgExtendedError").Call()
		if code == 0 {
			return "", saveCancelled
		}
		return "", fmt.Errorf("Windows could not open Save As (0x%X). Retry or use ChatGPT download", code)
	}
	return syscall.UTF16ToString(filename), nil
}
func windowsFolder(path string) error {
	dir := filepath.Dir(path)
	if st, err := os.Stat(dir); err != nil || !st.IsDir() {
		return fmt.Errorf("The destination folder is no longer available")
	}
	// Give the shell a verified directory as data. Never execute the exported file.
	r, _, _ := syscall.NewLazyDLL("shell32.dll").NewProc("ShellExecuteW").Call(0,
		uintptr(unsafe.Pointer(wide("open"))), uintptr(unsafe.Pointer(wide(dir))), 0, 0, 1)
	if r <= 32 {
		return fmt.Errorf("Windows could not open the folder (code %d). Copy the path into File Explorer", r)
	}
	return nil
}

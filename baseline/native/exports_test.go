package main

import (
	"bytes"
	"encoding/base64"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestVerifiedExport(t *testing.T) {
	dir := t.TempDir()
	dst := filepath.Join(dir, "Prüfung 日本.zip")
	b := bytes.Repeat([]byte{0, 1, 2, 3, 200, 234}, 150000)
	if err := os.WriteFile(dst, []byte("original"), 0600); err != nil {
		t.Fatal(err)
	}
	ignore := func(string, int) {}
	if writeExport(dst, b, digest(b[4:]), ignore) == nil {
		t.Fatal("corrupt bytes accepted")
	}
	if old, _ := os.ReadFile(dst); string(old) != "original" {
		t.Fatal("failed export replaced destination")
	}
	counts := map[string]int{}
	if e := writeExport(dst, b, digest(b), func(stage string, n int) {
		if n < counts[stage] || n > len(b) {
			t.Fatal(stage, n)
		}
		counts[stage] = n
	}); e != nil {
		t.Fatal(e)
	}
	if counts["writing"] != len(b) || counts["verifying"] != len(b) {
		t.Fatal(counts)
	}
	if got, _ := os.ReadFile(dst); !bytes.Equal(got, b) {
		t.Fatal("bad readback")
	}
	if e := verifyExport(dst, digest(b[2:]), len(b), ignore); e == nil {
		t.Fatal("mismatch not detected")
	}
	if writeExport(dir, b, digest(b), ignore) == nil {
		t.Fatal("directory accepted")
	}
	if files, _ := os.ReadDir(dir); len(files) != 1 {
		t.Fatal("temporary files not cleaned up")
	}
}

func TestExportProtocol(t *testing.T) {
	origPick, origReveal := pickExport, revealExport
	defer func() { pickExport = origPick; revealExport = origReveal }()
	dst := filepath.Join(t.TempDir(), "Local.step")
	send := func(a M) M {
		t.Helper()
		r, e := exportTool(a)
		if e != nil {
			t.Fatal(e)
		}
		return r["_meta"].(M)
	}
	reject := func(a M) {
		t.Helper()
		if _, e := exportTool(a); e == nil {
			t.Fatal("invalid request accepted")
		}
	}
	start := func(name string) M {
		return M{"action": "begin", "name": name, "size": 3, "hash": digest([]byte("abc"))}
	}
	for _, name := range []string{"../../a.zip", "bad.exe", "a:1.step", "x/1.3mf", "x.exe.zip"} {
		reject(start(name))
	}
	id := arg(send(start("Part.step")), "id")
	reject(M{"action": "save", "id": id})
	reject(M{"action": "chunk", "offset": 1, "id": id, "blob": "YWJj"})
	reject(M{"action": "chunk", "offset": 0, "id": token(), "blob": "YWJj"})
	reject(M{"action": "folder", "id": id, "path": dst})
	send(M{"action": "chunk", "id": id, "offset": 0, "blob": "YWJk"})
	reject(M{"action": "save", "id": id})
	for _, test := range []struct{ path, state string }{{"", "cancelled"}, {dst + ".exe", "failed"}, {dst, "saved"}} {
		pickExport = func(name string) (string, error) {
			if test.path == "" {
				return "", saveCancelled
			}
			return test.path, nil
		}
		id = arg(send(start("Part.step")), "id")
		send(M{"action": "chunk", "id": id, "offset": 0, "blob": base64.StdEncoding.EncodeToString([]byte("abc"))})
		reject(M{"action": "save", "id": id, "path": dst})
		send(M{"action": "save", "id": id})
		deadline := time.Now().Add(time.Second * 5)
		for {
			s := send(M{"action": "status", "id": id})
			if s["state"] == test.state {
				break
			}
			if time.Now().After(deadline) {
				t.Fatal(s)
			}
			time.Sleep(time.Millisecond * 10)
		}
		if test.state != "saved" {
			reject(M{"action": "folder", "id": id})
		}
	}
	revealExport = func(p string) error {
		if p != dst {
			t.Fatal(p)
		}
		return nil
	}
	if _, err := exportTool(M{"action": "folder", "id": id}); err != nil {
		t.Fatal(err)
	}
	reject(M{"action": "folder", "id": token()})
}

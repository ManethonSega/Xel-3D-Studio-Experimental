package main

import (
	"archive/zip"
	"context"
	"crypto/sha256"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"time"
)

//go:embed engines.json
var engineLock []byte

type archive struct {
	URL, SHA256 string
	Size        int64
}
type engines struct{ python, parcad string }

func engineHome() (string, error) {
	r, e := store()
	if e != nil {
		return "", e
	}
	defer r.Close()
	return filepath.Join(filepath.Dir(r.Name()), "Engines", digest(engineLock)[:16]), nil
}
func paths(home string) engines {
	return engines{filepath.Join(home, "py", "python.exe"), filepath.Join(home, "parcad-cli-x86_64-pc-windows-msvc", "parcad.exe")}
}

// Keep Linux engines separate from both documents and the program directory.
// Absolute overrides also support an administrator-managed installation.
func linuxPath(name, relative string) string {
	for _, key := range []string{"XEL_" + name, "XEL_TEST_" + name} {
		if p := os.Getenv(key); filepath.IsAbs(p) {
			return p
		}
	}
	root := os.Getenv("XEL_ENGINE_DIR")
	if !filepath.IsAbs(root) {
		home, e := os.UserHomeDir()
		if e != nil {
			return ""
		}
		root = filepath.Join(home, ".local", "share", "xel-3d-studio", "engines-32")
	}
	return filepath.Join(root, relative)
}

func autoLinux() bool {
	if os.Getenv("XEL_AUTO_INSTALL") == "0" {
		return false
	}
	// Never replace an administrator's custom engine selection.
	for _, name := range []string{"PYTHON", "PARCAD", "RECOGNITION", "SURFACE", "SLICER", "BLENDER"} {
		if os.Getenv("XEL_"+name) != "" || os.Getenv("XEL_TEST_"+name) != "" {
			return false
		}
	}
	return true
}

func installed() (engines, error) {
	if runtime.GOOS != "windows" {
		py := linuxPath("PYTHON", "py/bin/python")
		if os.Getenv("XEL_TEST_PARCAD") != "" && os.Getenv("XEL_PYTHON") == "" {
			py, _ = exec.LookPath("python")
		}
		pc := linuxPath("PARCAD", "parcad/parcad")
		for _, p := range []string{py, pc} {
			if !filepath.IsAbs(p) {
				return engines{}, invalid
			}
			if _, err := exec.LookPath(p); err != nil {
				return engines{}, errors.New("Check the configured Linux CAD engine paths or run python3 install.py")
			}
		}
		return engines{py, pc}, nil
	}
	home, e := engineHome()
	if e != nil {
		return engines{}, e
	}
	eng := paths(home)
	for _, p := range []string{eng.python, eng.parcad, filepath.Join(home, "ready")} {
		if st, e := os.Stat(p); e != nil || !st.Mode().IsRegular() {
			return engines{}, errors.New("Call cad_setup until ready, then retry cad_part")
		}
	}
	return eng, nil
}

func (a archive) verify(path string) bool {
	f, e := os.Open(path)
	if e != nil {
		return false
	}
	defer f.Close()
	h := sha256.New()
	n, e := io.Copy(h, io.LimitReader(f, a.Size+1))
	return e == nil && n == a.Size && fmt.Sprintf("%x", h.Sum(nil)) == a.SHA256
}

func (a archive) fetch(cache string) error {
	path := filepath.Join(cache, a.SHA256)
	if a.verify(path) {
		return nil
	}
	tmp, e := os.CreateTemp(cache, "partial-")
	if e != nil {
		return e
	}
	defer os.Remove(tmp.Name())
	defer tmp.Close()
	client := http.Client{Timeout: 12 * time.Minute}
	req, e := http.NewRequestWithContext(setupContext, http.MethodGet, a.URL, nil)
	if e != nil {
		return e
	}
	resp, e := client.Do(req)
	if e != nil {
		return e
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		return fmt.Errorf("%s returned %d", filepath.Base(a.URL), resp.StatusCode)
	}
	_, e = io.Copy(tmp, io.LimitReader(resp.Body, a.Size+1))
	if e != nil {
		return e
	}
	if e = tmp.Close(); e != nil {
		return e
	}
	if !a.verify(tmp.Name()) {
		return fmt.Errorf("Size or SHA-256 mismatch for %s", filepath.Base(a.URL))
	}
	return os.Rename(tmp.Name(), path)
}

func extract(path, dir string) error {
	z, e := zip.OpenReader(path)
	if e != nil {
		return e
	}
	defer z.Close()
	if e = os.MkdirAll(dir, 0700); e != nil {
		return e
	}
	r, e := os.OpenRoot(dir)
	if e != nil {
		return e
	}
	defer r.Close()
	for _, f := range z.File {
		if err := setupContext.Err(); err != nil {
			return err
		}
		if f.FileInfo().IsDir() {
			continue
		}
		name := filepath.FromSlash(f.Name)
		if !filepath.IsLocal(name) || !f.Mode().IsRegular() {
			return invalid
		}
		if e = r.MkdirAll(filepath.Dir(name), 0700); e != nil {
			return e
		}
		if e = func() error {
			in, e := f.Open()
			if e != nil {
				return e
			}
			defer in.Close()
			out, e := r.OpenFile(name, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0600)
			if e != nil {
				return e
			}
			_, e = io.Copy(out, in)
			c := out.Close()
			if e != nil {
				return e
			}
			return c
		}(); e != nil {
			return e
		}
	}
	return nil
}

func provision() error {
	if runtime.GOOS != "windows" {
		return errors.New("Run python3.12 install.py in the Linux package")
	}
	home, e := engineHome()
	if e != nil {
		return e
	}
	cache := home + ".downloads"
	if e = os.MkdirAll(cache, 0700); e != nil {
		return e
	}
	var packages []archive
	if json.Unmarshal(engineLock, &packages) != nil || len(packages) < 3 {
		return invalid
	}
	var wg sync.WaitGroup
	slots := make(chan bool, 5)
	failures := make(chan error, len(packages))
	for _, a := range packages {
		slots <- true
		wg.Go(func() {
			defer func() { <-slots }()
			if e := a.fetch(cache); e != nil {
				failures <- e
			}
		})
	}
	wg.Wait()
	close(failures)
	if e = <-failures; e != nil {
		return e
	}
	stage, e := os.MkdirTemp(filepath.Dir(home), "cad-")
	if e != nil {
		return e
	}
	defer os.RemoveAll(stage)
	for i, a := range packages {
		dst := filepath.Join(stage, "py", "Lib", "site-packages")
		if i == 0 {
			dst = filepath.Join(stage, "py")
		} else if i == 1 {
			dst = stage
		}
		p := filepath.Join(cache, a.SHA256)
		if !a.verify(p) {
			return errors.New("CAD download changed during setup")
		}
		if e = extract(p, dst); e != nil {
			return fmt.Errorf("Unpack %s: %w", filepath.Base(a.URL), e)
		}
	}
	if e = os.WriteFile(filepath.Join(stage, "py", "python312._pth"), []byte("python312.zip\n.\nLib/site-packages\nimport site\n"), 0600); e != nil {
		return e
	}
	eng := paths(stage)
	ctx, cancel := context.WithTimeout(setupContext, 90*time.Second)
	defer cancel()
	for _, cmd := range []*exec.Cmd{exec.CommandContext(ctx, eng.python, "-I", "-c", "import cadquery as c, shapely, skfem, scipy.sparse.linalg, fcl, cv2, skimage.metrics, skimage.feature; assert fcl.BVHModel; assert c.Workplane().box(1,1,1).val().isValid()"), exec.CommandContext(ctx, eng.parcad, "--version")} {
		cmd.Dir = stage
		if b, e := cmd.CombinedOutput(); e != nil {
			return fmt.Errorf("Engine startup: %w %s", e, strings.TrimSpace(string(b)))
		}
	}
	if e = os.WriteFile(filepath.Join(stage, "ready"), engineLock, 0600); e != nil {
		return e
	}
	if e = replaceEngine(stage, home, digest(engineLock)); e != nil {
		return e
	}
	os.RemoveAll(cache)
	return nil
}

// Executable mappings and antivirus handles may briefly outlive the startup probe.
// Retry the atomic rename only. Never remove an existing installation.
func publishEngine(stage, home string) error {
	for attempt := 0; ; attempt++ {
		err := os.Rename(stage, home)
		if err == nil || runtime.GOOS != "windows" || attempt >= 14 {
			return err
		}
		if _, check := os.Stat(home); !os.IsNotExist(check) {
			return err
		}
		time.Sleep(time.Duration(min(100*(attempt+1), 750)) * time.Millisecond)
	}
}

// Verify all extracted files against a manifest made when the pinned archives
// were installed. A missing manifest (including older installs) requires repair.
type installedEntry struct {
	Size int64
	SHA  string
}
type installation struct {
	Pin   string
	Files map[string]installedEntry
}

func fileHash(path string) (installedEntry, error) {
	f, e := os.Open(path)
	if e != nil {
		return installedEntry{}, e
	}
	defer f.Close()
	sum := sha256.New()
	n, e := io.Copy(sum, f)
	return installedEntry{n, fmt.Sprintf("%x", sum.Sum(nil))}, e
}
func inventory(home, pin string) error {
	m := installation{Pin: pin, Files: map[string]installedEntry{}}
	e := filepath.WalkDir(home, func(path string, d os.DirEntry, e error) error {
		if e != nil {
			return e
		}
		if d.IsDir() {
			return nil
		}
		rel, e := filepath.Rel(home, path)
		if e != nil {
			return e
		}
		if err := setupContext.Err(); err != nil {
			return err
		}
		entry, e := fileHash(path)
		if e != nil {
			return e
		}
		m.Files[rel] = entry
		return nil
	})
	if e != nil {
		return e
	}
	b, e := json.Marshal(m)
	if e != nil {
		return e
	}
	return os.WriteFile(filepath.Join(home, ".xel-files"), b, 0600)
}
func intact(home, pin string) bool {
	b, e := os.ReadFile(filepath.Join(home, ".xel-files"))
	var m installation
	if e != nil || json.Unmarshal(b, &m) != nil || m.Pin != pin || len(m.Files) == 0 {
		return false
	}
	for name, want := range m.Files {
		if setupContext.Err() != nil {
			return false
		}
		if !filepath.IsLocal(name) {
			return false
		}
		got, e := fileHash(filepath.Join(home, name))
		if e != nil || got != want {
			return false
		}
	}
	return true
}
func replaceEngine(stage, home, pin string) error {
	if err := inventory(stage, pin); err != nil {
		return err
	}
	backup := home + ".repair-" + token()
	_, err := os.Stat(home)
	prior := err == nil
	if prior {
		if e := os.Rename(home, backup); e != nil {
			return fmt.Errorf("Close busy Xel jobs and retry repair: %w", e)
		}
	}
	if err = publishEngine(stage, home); err != nil {
		if prior {
			if e := os.Rename(backup, home); e != nil {
				return fmt.Errorf("Engine rollback at %s: %w", backup, e)
			}
		}
		return err
	}
	if prior {
		os.RemoveAll(backup)
	}
	return nil
}

var setupLinux = func() error { return nil }

var setupLock = func() (func(), error) { return func() {}, nil }

type checkRun struct {
	done   chan struct{}
	status map[string]string
	err    error
}

// End child probes before releasing the Windows installation lock. Finish
// any directory swap already in progress so a closed tab cannot strand it.
var setupContext, cancelEngines = context.WithCancel(context.Background())

func stopCheck() {
	cancelEngines()
	setupMu.Lock()
	c := running
	setupMu.Unlock()
	if c != nil {
		<-c.done
	}
}

var setupMu sync.Mutex
var running *checkRun
var groups = []string{"Workspace", "CAD and analysis", "PrusaSlicer", "Blender", "Quiddity and mesh2cad", "SurfaceCraft"}

func (c *checkRun) state(name, status string) {
	setupMu.Lock()
	defer setupMu.Unlock()
	c.status[name] = status
}
func (c *checkRun) verify() {
	var issues []error
	defer func() {
		setupMu.Lock()
		defer setupMu.Unlock()
		c.err = errors.Join(issues...)
		close(c.done)
	}()
	unlock, e := setupLock()
	if e != nil {
		issues = append(issues, e)
		return
	}
	defer unlock()
	for i, group := range groups {
		if setupContext.Err() != nil {
			return
		}
		c.state(group, "Checking")
		var err error
		switch i {
		case 0:
			for _, name := range []string{"occt.wasm.gz", "sections.wasm.gz"} {
				if _, e := readWasm(name); e != nil {
					err = e
					break
				}
			}
		case 1:
			if runtime.GOOS == "windows" {
				h, e := engineHome()
				err = e
				if e == nil && !intact(h, digest(engineLock)) {
					c.state(group, "Installing verified packages")
					err = provision()
				}
			}
			if runtime.GOOS == "linux" && autoLinux() {
				c.state(group, "Checking and repairing local engines")
				err = setupLinux()
			}
			if err == nil {
				var eng engines
				eng, err = installed()
				if err == nil {
					err = probeCAD(eng)
				}
			}
		case 4:
			err = recognitionSetup(c)
		case 5:
			err = checkSurface(c)
		case 2, 3:
			var path string
			if i == 2 {
				path, err = slicerPath(c)
			} else {
				path, err = blenderPath(c)
			}
			if err == nil {
				ctx, cancel := context.WithTimeout(setupContext, 90*time.Second)
				flag, expected := "--help", "PrusaSlicer"
				if i == 3 {
					flag, expected = "--version", "Blender"
				}
				cmd := exec.CommandContext(ctx, path, flag)
				cmd.Dir = filepath.Dir(path)
				out, e := cmd.CombinedOutput()
				cancel()
				if !strings.Contains(strings.ToLower(string(out)), strings.ToLower(expected)) || (e != nil && i == 3) {
					err = fmt.Errorf("startup check failed (%v)", e)
				}
			}
		}
		if err != nil {
			issues = append(issues, fmt.Errorf("%s: %w", group, err))
			c.state(group, "Needs repair")
		} else {
			c.state(group, "Ready")
		}
	}
}
func probeCAD(eng engines) error {
	ctx, cancel := context.WithTimeout(setupContext, 90*time.Second)
	defer cancel()
	for _, cmd := range []*exec.Cmd{exec.CommandContext(ctx, eng.python, "-B", "-c", "import cadquery as c, OCP, numpy, PIL.Image, shapely, skfem, scipy.sparse.linalg, fcl, ezdxf, cv2, skimage.metrics, skimage.feature; assert fcl.BVHModel; assert c.Workplane().box(1,1,1).val().isValid()"), exec.CommandContext(ctx, eng.parcad, "--version")} {
		if cmd.Path == eng.python {
			cmd.Args = append([]string{eng.python, "-I"}, cmd.Args[1:]...)
		}
		cmd.Dir = filepath.Dir(cmd.Path)
		if b, e := cmd.CombinedOutput(); e != nil {
			return fmt.Errorf("startup: %w %.350s", e, b)
		}
	}
	return nil
}
func startCheck(retry bool) *checkRun {
	setupMu.Lock()
	defer setupMu.Unlock()
	if running != nil {
		select {
		case <-running.done:
			if !retry {
				return running
			}
		default:
			return running
		}
	}
	running = &checkRun{done: make(chan struct{}), status: map[string]string{}}
	for _, name := range groups {
		running.status[name] = "Waiting"
	}
	go running.verify()
	return running
}
func setupCall(args M) (M, error) {
	c := startCheck(args["retry"] == true)
	if args["poll"] != true {
		select {
		case <-c.done:
		case <-time.After(12 * time.Second):
		}
	}
	setupMu.Lock()
	defer setupMu.Unlock()
	state := map[string]string{}
	for k, v := range c.status {
		state[k] = v
	}
	res := M{"ready": false, "checks": state, "next": "Checking all local dependencies. Call cad_setup again."}
	select {
	case <-c.done:
		if c.err != nil {
			if args["poll"] != true {
				return nil, c.err
			}
			res["failure"] = c.err.Error()
			res["next"] = "Use Retry to check the installation again."
		} else {
			res["ready"] = true
			delete(res, "next")
			res["engines"] = []string{"OCCT", "Manifold", "ParCAD", "CadQuery", "scikit-fem", "SciPy", "Shapely", "FCL", "OpenCV", "scikit-image", "PrusaSlicer", "Blender", "Quiddity", "mesh2cad", "SurfaceCraft"}
		}
	default:
	}
	return cadResult(res), nil
}

func slicerPath(check ...*checkRun) (string, error) {
	if runtime.GOOS != "windows" {
		return exec.LookPath(linuxPath("SLICER", "squashfs-root/AppRun"))
	}
	a := archive{URL: "https://github.com/prusa3d/PrusaSlicer/releases/download/version_2.8.1/PrusaSlicer-2.8.1%2Bwin64-202409181359.zip", Size: 83934503, SHA256: "c75b640aaf5e1fab0b2d06425b538ea6e9631a6e7c76dc8c481bf410f13d6983"}
	return portableEngine(a, "Slicing", "PrusaSlicer-2.8.1+win64-202409181359", "prusa-slicer-console.exe", check...)
}

func blenderPath(check ...*checkRun) (string, error) {
	if runtime.GOOS != "windows" {
		if path, err := exec.LookPath(linuxPath("BLENDER", "blender-4.5.18-linux-x64/blender")); err == nil {
			return path, nil
		}
		return exec.LookPath("blender")
	}
	a := archive{URL: "https://download.blender.org/release/Blender4.5/blender-4.5.18-windows-x64.zip", Size: 398359975, SHA256: "a30713554b8fe83e92114d7792a75cbc5204333b6edd886852c82195572a6c34"}
	return portableEngine(a, "Rendering", "blender-4.5.18-windows-x64", "blender.exe", check...)
}

func portableEngine(a archive, folder, distribution, program string, check ...*checkRun) (string, error) {
	h, e := engineHome()
	if e != nil {
		return "", e
	}
	cache := filepath.Join(filepath.Dir(h), folder)
	home := filepath.Join(cache, a.SHA256[:16])
	bin := filepath.Join(home, distribution, program)
	if info, e := os.Stat(bin); e == nil && info.Mode().IsRegular() && (len(check) == 0 || intact(home, a.SHA256)) {
		return bin, nil
	}
	if len(check) > 0 {
		group := "Blender"
		if folder == "Surfaces" {
			group = "SurfaceCraft"
		}
		if folder == "Slicing" {
			group = "PrusaSlicer"
		}
		check[0].state(group, "Installing verified package")
	}
	if e = os.MkdirAll(cache, 0700); e != nil {
		return "", e
	}
	if e = a.fetch(cache); e != nil {
		return "", fmt.Errorf("%s setup: %w", program, e)
	}
	stage, e := os.MkdirTemp(cache, "stage-")
	if e != nil {
		return "", e
	}
	defer os.RemoveAll(stage)
	file := filepath.Join(cache, a.SHA256)
	if !a.verify(file) {
		return "", errors.New("Engine package changed")
	}
	if e = extract(file, stage); e != nil {
		return "", e
	}
	if e = replaceEngine(stage, home, a.SHA256); e != nil {
		return "", e
	}
	return bin, nil
}

// The executable carries a recovery copy of both mesh readers. Use it when
// the host cache loses a loose file, without modifying installed plugin files.
//
//go:embed occt.wasm.gz
var recoveryOCCT []byte

//go:embed sections.wasm.gz
var recoverySections []byte

func readWasm(name string) ([]byte, error) {
	fallback := recoveryOCCT
	if name == "sections.wasm.gz" {
		fallback = recoverySections
	}
	if len(fallback) == 0 {
		return nil, invalid
	}
	exe, e := os.Executable()
	if e != nil {
		return nil, e
	}
	b, e := os.ReadFile(filepath.Join(filepath.Dir(exe), name))
	if e == nil && digest(b) == digest(fallback) {
		return b, nil
	}
	return fallback, nil
}

// Recognition modules are independently repairable. Do not invalidate the CAD
// interpreter or the existing project store when only these wheels change.
//
//go:embed recognition.json
var recognitionLock []byte

const surfaceFolder = "surfacecraft-0.4.0-windows-x64-portable"

var surfaceArchive = archive{
	URL:  "https://github.com/d0pawlus/SurfaceCraft/releases/download/v0.4.0/surfacecraft-0.4.0-windows-x64-portable.zip",
	Size: 56371918, SHA256: "434298fc9a3af3c1030fa86016a54d71ac729cf839e0f3841d80cacbce68f3d8",
}

func recognitionPaths() (string, string, error) {
	if runtime.GOOS != "windows" {
		return linuxPath("RECOGNITION", "recognition"), linuxPath("SURFACE", "surface"), nil
	}
	h, e := engineHome()
	if e != nil {
		return "", "", e
	}
	root := filepath.Dir(h)
	return filepath.Join(root, "Recognition", digest(recognitionLock)[:16]), filepath.Join(root, "Surfaces", surfaceArchive.SHA256[:16], surfaceFolder, "surfacecraft-cli.exe"), nil
}
func recognitionSetup(c *checkRun) error {
	lib, _, e := recognitionPaths()
	if e != nil {
		return e
	}
	pin := digest(recognitionLock)
	if runtime.GOOS == "windows" && !intact(lib, pin) {
		c.state(groups[4], "Installing verified packages")
		cache := filepath.Dir(lib)
		if e = os.MkdirAll(cache, 0700); e != nil {
			return e
		}
		stage, e := os.MkdirTemp(cache, "stage-")
		if e != nil {
			return e
		}
		defer os.RemoveAll(stage)
		var packages []archive
		if json.Unmarshal(recognitionLock, &packages) != nil || len(packages) != 4 {
			return invalid
		}
		for _, a := range packages {
			if e = a.fetch(cache); e != nil {
				return e
			}
			file := filepath.Join(cache, a.SHA256)
			if !a.verify(file) {
				return invalid
			}
			if e = extract(file, stage); e != nil {
				return e
			}
		}
		if e = replaceEngine(stage, lib, pin); e != nil {
			return e
		}
	}
	eng, e := installed()
	if e != nil {
		return e
	}
	ctx, cancel := context.WithTimeout(setupContext, 90*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, eng.python, "-I", "-B", "-c", "import sys; sys.path.insert(0,sys.argv[1]); import quiddity, mesh2cad.cli, trimesh, rtree; assert callable(quiddity.recognise) and callable(mesh2cad.cli.main)", lib)
	if b, err := cmd.CombinedOutput(); err != nil {
		return fmt.Errorf("recognition startup: %w %s", err, b)
	}
	return nil
}
func checkSurface(c *checkRun) error {
	_, path, err := recognitionPaths()
	if err != nil {
		return err
	}
	if runtime.GOOS == "windows" {
		path, err = portableEngine(surfaceArchive, "Surfaces", surfaceFolder, "surfacecraft-cli.exe", c)
		if err != nil {
			return err
		}
	}
	ctx, cancel := context.WithTimeout(setupContext, 60*time.Second)
	defer cancel()
	out, e := exec.CommandContext(ctx, path, "describe", "scan.to_solid").CombinedOutput()
	if e != nil || !strings.Contains(string(out), "scan.to_solid") {
		return fmt.Errorf("SurfaceCraft probe failed (%v)", e)
	}
	return nil
}

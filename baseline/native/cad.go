package main

import (
	"bytes"
	_ "embed"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"strings"
	"time"
)

//go:embed cad.py
var worker []byte

type cadData struct {
	Sketches []M `json:"sketches,omitempty"`

	Engine     string `json:"engine"`
	Program    string `json:"program"`
	Parameters dims   `json:"parameters"`
	Checks     []M    `json:"checks"`
	Report     M      `json:"report"`
	History    []M    `json:"history"`
}

func cadSchema() M {
	n := M{"type": "number"}
	s := M{"type": "string"}
	vector := func(k int) M { return M{"type": "array", "items": n, "minItems": k, "maxItems": k} }
	check := M{"type": "object", "additionalProperties": false, "required": []string{"metric", "target"}, "properties": M{
		"metric": M{"enum": []string{"width", "depth", "height", "volume", "bore", "empty", "stock"}, "type": "string"},
		"target": n, "tolerance": n, "adjust": s, "min": n, "max": n, "gain": n,
		"axis": M{"type": "string", "enum": []string{"x", "y", "z"}}, "center": vector(2), "wall": n, "span": vector(2), "corner": vector(3), "size": vector(3)}}
	sketch := M{"type": "object", "additionalProperties": false, "required": []string{"part", "plane", "kind", "op", "points", "offset", "depth"}, "properties": M{"part": s, "plane": s, "kind": s, "op": s, "points": M{"type": "array", "items": vector(2), "maxItems": 128}, "offset": n, "depth": n}}
	return M{"replaceBores": M{"type": "boolean", "description": "Only with user permission to remove or relocate a functional bore."}, "sketches": M{"type": "array", "maxItems": 24, "items": sketch}, "action": M{"type": "string", "enum": []string{"build", "preview", "correct", "inspect"}},
		"project": s, "base": M{"type": "integer"}, "title": s, "engine": M{"type": "string", "enum": []string{"cadquery", "parcad"}},
		"program":    M{"type": "string", "description": "One assignment per line, ending with part. Example: part = cq.Workplane('XY').box(w,30,6).faces('>Z').workplane().hole(d) or part = box(w,30,6).cut(cylinder(d/2,20))"},
		"parameters": M{"type": "object", "additionalProperties": n}, "checks": M{"type": "array", "minItems": 1, "maxItems": 24, "items": check}}
}
func cadResult(d M) M {
	b, _ := json.Marshal(d)
	return M{"structuredContent": d, "content": []M{{"type": "text", "text": string(b)}}}
}
func runCAD(eng engines, action string, c *cadData, source []byte) (M, []byte, error) {
	dir, e := os.MkdirTemp("", "xel-cad-")
	if e != nil {
		return nil, nil, e
	}
	defer os.RemoveAll(dir)
	step := filepath.Join(dir, "part.step")
	if source != nil {
		if e = os.WriteFile(step, source, 0600); e != nil {
			return nil, nil, e
		}
	}
	if e = os.WriteFile(filepath.Join(dir, "worker.py"), worker, 0600); e != nil {
		return nil, nil, e
	}
	payload, e := json.Marshal(M{"action": action, "engine": c.Engine, "program": c.Program, "parameters": c.Parameters, "checks": c.Checks, "sketches": c.Sketches})
	if e != nil || len(payload) > 32000 {
		return nil, nil, invalid
	}
	ctx, cancel := engineContext(90 * time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, eng.python, "-I", "worker.py", eng.parcad)
	cmd.Dir = dir
	cmd.Stdin = bytes.NewReader(payload)
	for _, key := range []string{"PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "HOME", "LANG", "LD_LIBRARY_PATH", "XEL_ENGINE_DIR", "XEL_PARCAD", "XEL_PYTHON"} {
		if v := os.Getenv(key); v != "" {
			cmd.Env = append(cmd.Env, key+"="+v)
		}
	}
	cmd.Env = append(cmd.Env, "OPENBLAS_NUM_THREADS=1", "OMP_NUM_THREADS=1")
	if e := prepareLive(cmd); e != nil {
		return nil, nil, e
	}
	out, e := cmd.Output()
	if ctx.Err() != nil {
		return nil, nil, errors.New("CAD timed out. Simplify the features and retry")
	}
	if e != nil {
		if x, ok := e.(*exec.ExitError); ok {
			b := x.Stderr
			return nil, nil, fmt.Errorf("CAD process failed: %s %s", e, b[max(0, len(b)-800):])
		}
		return nil, nil, e
	}
	var result M
	lines := bytes.Split(bytes.TrimSpace(out), []byte("\n"))
	if json.Unmarshal(lines[len(lines)-1], &result) != nil {
		return nil, nil, errors.New("No CAD inspection result")
	}
	if reason := arg(result, "error"); reason != "" {
		return nil, nil, errors.New(reason)
	}
	if result["passed"] != true || action == "inspect" || action == "preview" {
		return result, nil, nil
	}
	b, e := os.ReadFile(step)
	if e != nil || len(b) > maxFile || !bytes.HasPrefix(b, []byte("ISO-10303-21;")) {
		return nil, nil, invalid
	}
	return result, b, nil
}
func cadCall(a M) (M, error) {
	var q struct {
		Action, Project, Title, Engine, Program string
		ReplaceBores                            bool
		Base                                    int
		Sketches                                []M
		Parameters                              dims
		Checks                                  []M
	}
	if unpack(a, &q) != nil || !map[string]bool{"inspect": true, "build": true, "preview": true, "correct": true}[q.Action] {
		return nil, invalid
	}
	eng, e := installed()
	if e != nil {
		return nil, e
	}
	var c cadData
	var source []byte
	if q.Project != "" {
		r, e := designRoot()
		if e != nil {
			return nil, e
		}
		defer r.Close()
		m, head, e := latest(r, q.Project)
		if e != nil {
			return nil, e
		}
		if q.Base != head {
			return nil, stale
		}
		if m.CAD == nil {
			return nil, errors.New("Open a generated CAD part")
		}
		c = *m.CAD
		if q.Action == "inspect" {
			if q.Program != "" || q.Engine != "" || q.Parameters != nil || q.Title != "" || q.Sketches != nil {
				return nil, invalid
			}
			source, e = readAsset(r, m.Asset)
			if e != nil {
				return nil, e
			}
		} else if q.Action != "preview" && len(m.Protected) > 0 {
			return nil, errors.New("Review and unprotect the marked faces before replacing geometry")
		}
	} else if q.Action == "inspect" || q.Base != 0 {
		return nil, invalid
	}
	if q.Engine != "" {
		if q.Engine != c.Engine && q.Program == "" {
			return nil, invalid
		}
		c.Engine = q.Engine
	}
	if q.Program != "" {
		c.Program = q.Program
		c.Parameters = dims{}
	}
	if c.Parameters == nil {
		c.Parameters = dims{}
	}
	for k, v := range q.Parameters {
		c.Parameters[k] = v
	}
	if q.Sketches != nil {
		c.Sketches = q.Sketches
	}
	if len(c.Sketches) > 24 {
		return nil, invalid
	}
	if q.ReplaceBores && len(q.Checks) == 0 {
		return nil, invalid
	}
	if q.Checks != nil {
		// A shorter list for a new dimension must not erase unrelated bore
		// checks. A new target at the same axis and centre replaces that check.
		if !q.ReplaceBores && q.Project != "" && (q.Action == "build" || q.Action == "correct") {
			for _, old := range c.Checks {
				if old["metric"] != "bore" {
					continue
				}
				found := false
				for _, v := range q.Checks {
					if v["metric"] == "bore" && v["axis"] == old["axis"] && reflect.DeepEqual(v["center"], old["center"]) {
						found = true
						break
					}
				}
				if !found {
					q.Checks = append(q.Checks, old)
				}
			}
		}
		c.Checks = q.Checks
	}
	if len(c.Checks) < 1 || len(c.Checks) > 24 || len(c.Parameters) > 48 || strings.TrimSpace(c.Program) == "" {
		return nil, errors.New("Supply a CAD program, up to 48 parameters and 1 to 24 dimensional or functional checks")
	}
	result, b, e := runCAD(eng, q.Action, &c, source)
	if e != nil {
		return nil, e
	}
	result["saved"] = false
	result["engine"] = c.Engine
	if b == nil {
		return cadResult(result), nil
	}
	if unpack(result["parameters"], &c.Parameters) != nil || unpack(result["history"], &c.History) != nil {
		return nil, invalid
	}
	c.Report, _ = result["report"].(M)
	if _, e = assetCall(M{"blob": base64.StdEncoding.EncodeToString(b)}); e != nil {
		return nil, e
	}
	req := M{"action": "edit", "project": q.Project, "base": q.Base, "title": q.Title, "dimensions": c.Report["dimensions"]}
	if q.Project == "" {
		req["action"] = "create"
		req["kind"] = "solid"
		req["format"] = "step"
		req["asset"] = digest(b)
		if q.Title == "" {
			req["title"] = "CAD part"
		}
	}
	m, e := modelWithCAD(req, &c, digest(b), nil)
	if e != nil {
		return nil, e
	}
	data := m["structuredContent"].(M)
	data["saved"] = true
	data["passed"] = true
	result["saved"] = true
	result["project"] = data["project"]
	result["base"] = data["base"]
	m["content"] = cadResult(result)["content"]
	return m, nil
}

// Intermediate meshes stay in the app-only tool. No project or checked STEP changes.
func timeline(a M) (M, error) {
	var q struct {
		Timeline string
		Revision int
	}
	if unpack(a, &q) != nil || q.Revision < 1 {
		return nil, invalid
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	m, e := loadModel(r, q.Timeline, q.Revision)
	if e != nil {
		return nil, e
	}
	if m.CAD == nil {
		return nil, invalid
	}
	eng, e := installed()
	if e != nil {
		return nil, e
	}
	result, _, e := runCAD(eng, "timeline", m.CAD, nil)
	if e != nil {
		return nil, e
	}
	return M{"_meta": result, "content": []M{{"type": "text", "text": "Local geometry replay"}}}, nil
}

//go:embed recognition.py
var recognitionModel []byte

//go:embed section_model.py
var sectionModel []byte

// Local command for full-sized reference geometry. Never pass host paths over MCP.
func reconstructLocal(input, destination string) error {
	eng, e := installed()
	if e != nil {
		return e
	}
	src, e := filepath.Abs(input)
	if e != nil {
		return e
	}
	st, e := os.Stat(src)
	if e != nil {
		return e
	}
	if !st.Mode().IsRegular() || st.Size() > 256<<20 {
		return invalid
	}
	dest, e := filepath.Abs(destination)
	if e != nil {
		return e
	}
	if e = os.Mkdir(dest, 0700); e != nil {
		return e
	}
	dir, e := os.MkdirTemp("", "xel-sections-")
	if e != nil {
		return e
	}
	defer os.RemoveAll(dir)
	program := filepath.Join(dir, "sections.py")
	if e = os.WriteFile(filepath.Join(dir, "recognition.py"), recognitionModel, 0600); e != nil {
		return e
	}
	if e = os.WriteFile(program, sectionModel, 0600); e != nil {
		return e
	}
	ctx, cancel := engineContext(35 * time.Minute)
	defer cancel()
	cmd := exec.CommandContext(ctx, eng.python, "-I", "-B", program, eng.parcad, src)
	cmd.Dir = dest
	for _, key := range []string{"PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "HOME", "LANG", "LD_LIBRARY_PATH", "XEL_ENGINE_DIR", "XEL_PARCAD", "XEL_PYTHON"} {
		if v := os.Getenv(key); v != "" {
			cmd.Env = append(cmd.Env, key+"="+v)
		}
	}
	host, e := os.Executable()
	if e != nil {
		return e
	}
	lib, surface, err := recognitionPaths()
	if err != nil {
		return err
	}
	cmd.Env = append(cmd.Env, "XEL_RECOGNITION="+lib, "XEL_SURFACE="+surface, "XEL_GEOMETRY_HOST="+host)
	if os.Getenv("XEL_TEST_PARCAD") != "" {
		cmd.Env = append(cmd.Env, "XEL_TEST_PARCAD="+eng.parcad)
	}
	cmd.Env = append(cmd.Env, "OPENBLAS_NUM_THREADS=1", "OMP_NUM_THREADS=1", "VTK_SMP_MAX_THREADS=3")
	// Keep worker output off the MCP transport.
	cmd.Stdout = os.Stderr
	cmd.Stderr = os.Stderr
	return cmd.Run()
}

// Inspect a saved local asset only. Keep the original and derived STEP separate.
func recogniseProject(a M) (M, error) {
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	m, head, e := latest(r, arg(a, "project"))
	if e != nil {
		return nil, e
	}
	var base int
	if unpack(a["base"], &base) != nil || head != base {
		return nil, stale
	}
	if m.Format != "step" && m.Format != "stp" && m.Format != "stl" {
		return nil, invalid
	}
	b, e := readAsset(r, m.Asset)
	if e != nil {
		return nil, e
	}
	tmp, e := os.MkdirTemp("", "xel-recover-")
	if e != nil {
		return nil, e
	}
	defer os.RemoveAll(tmp)
	input := filepath.Join(tmp, "Input."+m.Format)
	if e = os.WriteFile(input, b, 0600); e != nil {
		return nil, e
	}
	if m.Format == "stl" {
		input = filepath.Join(tmp, "Fit.json")
		options := M{"format": "xel-recover-1"}
		if field := arg(a, "parameter"); field != "" {
			if len(field) > 100 {
				return nil, invalid
			}
			options["change"] = M{"name": field, "mm": a["measurement"]}
		}
		config, err := json.Marshal(options)
		if err != nil {
			return nil, err
		}
		if e = os.WriteFile(input, config, 0600); e != nil {
			return nil, e
		}
	}
	dest := filepath.Join(tmp, "study")
	if e = reconstructLocal(input, dest); e != nil {
		return nil, fmt.Errorf("Check engine setup and source geometry: %w", e)
	}
	raw, e := os.ReadFile(filepath.Join(dest, "Measurements.json"))
	if e != nil {
		return nil, e
	}
	var report M
	if json.Unmarshal(raw, &report) != nil {
		return nil, invalid
	}
	if bores, ok := report["bores"].([]any); ok && len(bores) > 64 {
		report["bores"] = bores[:64]
		report["totalBores"] = len(bores)
	}
	if arg(report, "selected") != "" {
		step, e := os.ReadFile(filepath.Join(dest, "Recovered.step"))
		if e != nil {
			return nil, e
		}
		if len(step) > maxFile {
			report["issue"] = "Result exceeds the workspace import limit. Use the local reconstruction command."
		} else {
			if _, e = assetCall(M{"blob": base64.StdEncoding.EncodeToString(step)}); e != nil {
				return nil, e
			}
			report["asset"] = digest(step)
		}
	}
	if _, n, e := latest(r, m.Project); e != nil || n != head {
		return nil, stale
	}
	return cadResult(report), nil
}

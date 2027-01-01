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
	"time"
)

//go:embed structure.py
var structuralWorker []byte

func structuralSchema() M {
	str := M{"type": "string"}
	choice := func(values ...string) M { return M{"type": "string", "enum": values} }
	side := choice("+X", "-X", "+Y", "-Y", "+Z", "-Z")
	num := M{"type": "number"}
	return M{"action": choice("solve", "status", "open"), "job": str, "project": str, "base": M{"type": "integer", "minimum": 1}, "study": str,
		"case": choice("jaw", "roof", "solid", "column", "beam", "panel", "joined"), "component": str,
		"newtons": num, "fixed": side, "loaded": side, "direction": side,
		"layers": choice("X", "Y", "Z"), "material": choice("PLA", "PETG", "ABS", "Custom"),
		"E": num, "nu": num, "ratio": num, "allowable": num, "layerLimit": num, "seamRatio": num}
}

var pendingStudy *assemblyTask

func structuralCall(a M) (M, error) {
	action := arg(a, "action")
	if action == "status" {
		if len(a) != 2 || pendingStudy == nil || arg(a, "job") != pendingStudy.id {
			return nil, invalid
		}
	} else {
		if action != "solve" && action != "open" {
			return nil, invalid
		}
		if pendingStudy != nil {
			return nil, fmt.Errorf("Request structural status with job %s", pendingStudy.id)
		}
		j := &assemblyTask{token(), make(chan assemblyAnswer, 1)}
		pendingStudy = j
		go func() { res, e := analyze(a); j.done <- assemblyAnswer{res, e} }()
	}
	select {
	case out := <-pendingStudy.done:
		pendingStudy = nil
		return out.result, out.err
	case <-time.After(8 * time.Second):
		return cadResult(M{"ready": false, "job": pendingStudy.id, "next": "Continue structural with action status and job"}), nil
	}
}

func showStudy(m model, report M) (M, error) {
	a, e := modelCall(M{"action": "open", "project": m.Project, "revision": m.Revision})
	if e != nil {
		return nil, e
	}
	d := a["structuredContent"].(M)
	d["structural"] = report
	d["studioMode"] = "studio"
	a["content"] = cadResult(report)["content"]
	return a, nil
}

func analyze(a M) (M, error) {
	schema := structuralSchema()
	for k := range a {
		if schema[k] == nil || k == "job" {
			return nil, invalid
		}
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	project := arg(a, "project")
	var m model
	if project != "" {
		var rev int
		if unpack(a["base"], &rev) != nil {
			return nil, invalid
		}
		m, e = loadModel(r, project, rev)
		if e != nil {
			return nil, e
		}
		if arg(a, "action") == "open" {
			id := arg(a, "study")
			if !assetID.MatchString(id) || len(a) != 4 {
				return nil, invalid
			}
			b, e := readBounded(r, "studies/"+id)
			var report M
			if e != nil || digest(b) != id || json.Unmarshal(b, &report) != nil || report["project"] != project || report["revision"] != float64(rev) || report["stepHash"] != m.Asset {
				return nil, invalid
			}
			if _, e = readAsset(r, arg(report, "field")); e != nil {
				return nil, e
			}
			report["id"] = id
			return showStudy(m, report)
		}
		_, h, err := latest(r, project)
		if err != nil || rev != h {
			return nil, stale
		}
		if m.CAD == nil && m.Mechanism == nil {
			return nil, errors.New("Select a checked CAD solid or assembly")
		}
	}
	if arg(a, "action") != "solve" || a["study"] != nil {
		return nil, invalid
	}
	kind := arg(a, "case")
	bench := kind == "beam" || kind == "column" || kind == "panel" || kind == "joined"
	if bench != (project == "") || bench && (a["base"] != nil || a["component"] != nil) {
		return nil, invalid
	}
	if kind != "joined" && a["seamRatio"] != nil {
		return nil, invalid
	}
	if kind != "solid" && (a["fixed"] != nil || a["loaded"] != nil || a["direction"] != nil) {
		return nil, errors.New("Use case solid for custom boundary conditions")
	}
	q := M{"fixed": "-X", "loaded": "+X", "direction": "-Z", "nu": .3, "ratio": 1.0}
	if a["newtons"] == nil || a["material"] == nil || a["layers"] == nil || a["E"] == nil || a["allowable"] == nil || a["layerLimit"] == nil {
		return nil, errors.New("Supply load, material, E, stress and layer limits, and layer normal")
	}
	if kind == "solid" && (a["fixed"] == nil || a["loaded"] == nil || a["direction"] == nil) {
		return nil, errors.New("Specify fixed, loaded and direction axes")
	}
	for k, v := range a {
		if k != "action" {
			q[k] = v
		}
	}
	if m.Split != nil {
		q["splitPresent"] = true
	}
	if m.Mechanism != nil {
		spec, _ := m.Mechanism["spec"].(M)
		target := arg(a, "component")
		if kind == "jaw" && spec["kind"] == "vise" {
			target = "RightJaw"
		} else if kind == "roof" && spec["kind"] == "car" {
			target = "Chassis"
			if spec["style"] == "speedster" {
				q["axleHeight"] = 15
			}
		} else if kind != "solid" {
			return nil, invalid
		}
		if a["component"] != nil && target != arg(a, "component") {
			return nil, invalid
		}
		var parts []map[string]any
		if unpack(m.Mechanism["components"], &parts) != nil {
			return nil, invalid
		}
		for _, part := range parts {
			if part["name"] == target {
				q["component"] = target
				q["center"] = part["center"]
				q["volume"] = part["volume"]
				q["assembly"] = true
			}
		}
		if q["center"] == nil {
			return nil, errors.New("Choose a named component from this assembly")
		}
	} else if !bench && (kind != "solid" || a["component"] != nil) {
		return nil, invalid
	}
	var step []byte
	if !bench {
		step, e = readAsset(r, m.Asset)
		if e != nil {
			return nil, e
		}
	}
	report, e := solveStudy(q, step)
	if e != nil {
		return nil, e
	}
	if report["status"] != "screening" || bench {
		return cadResult(report), nil
	}
	_, h, e := latest(r, project)
	if e != nil || m.Revision != h {
		return nil, stale
	}
	if e = persistStudy(r, m, report); e != nil {
		return nil, e
	}
	return showStudy(m, report)
}

func solveStudy(q M, b []byte) (M, error) {
	payload, e := json.Marshal(q)
	if e != nil || len(payload) > 4096 {
		return nil, invalid
	}
	eng, e := installed()
	if e != nil {
		return nil, e
	}
	dir, e := os.MkdirTemp("", "xel-analysis-")
	if e != nil {
		return nil, e
	}
	defer os.RemoveAll(dir)
	if b != nil {
		if e = os.WriteFile(filepath.Join(dir, "input.step"), b, 0600); e != nil {
			return nil, e
		}
	}
	if e = os.WriteFile(filepath.Join(dir, "structure.py"), structuralWorker, 0600); e != nil {
		return nil, e
	}
	ctx, cancel := engineContext(3 * time.Minute)
	defer cancel()
	cmd := exec.CommandContext(ctx, eng.python, "-I", "structure.py")
	cmd.Dir = dir
	cmd.Stdin = bytes.NewReader(payload)
	for _, key := range []string{"PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "USERPROFILE", "HOME", "LANG", "LD_LIBRARY_PATH"} {
		if v, ok := os.LookupEnv(key); ok {
			cmd.Env = append(cmd.Env, key+"="+v)
		}
	}
	cmd.Env = append(cmd.Env, "OPENBLAS_NUM_THREADS=1", "OMP_NUM_THREADS=1", "MKL_NUM_THREADS=1")
	if e := prepareLive(cmd); e != nil {
		return nil, e
	}
	out, e := cmd.Output()
	if ctx.Err() != nil {
		return nil, errors.New("Analysis timed out. No result saved")
	}
	if e != nil {
		return nil, fmt.Errorf("Structural worker failed: %w", e)
	}
	lines := bytes.Split(bytes.TrimSpace(out), []byte("\n"))
	var report M
	if json.Unmarshal(lines[len(lines)-1], &report) != nil {
		return nil, errors.New("Invalid analysis output")
	}
	if report["status"] != "screening" || b == nil {
		return report, nil
	}
	field, e := os.ReadFile(filepath.Join(dir, "field.json"))
	if e != nil || len(field) > maxFile || !json.Valid(field) {
		return nil, invalid
	}
	report["raw"] = field
	return report, nil
}

func persistStudy(r *os.Root, m model, report M) error {
	if e := liveSeal(); e != nil {
		return e
	}
	field := report["raw"].([]byte)
	delete(report, "raw")
	project := m.Project
	var e error
	if _, e = assetCall(M{"blob": base64.StdEncoding.EncodeToString(field)}); e != nil {
		return e
	}
	report["field"] = digest(field)
	report["project"] = project
	report["revision"] = m.Revision
	report["stepHash"] = m.Asset
	b, e := json.Marshal(report)
	if e != nil {
		return e
	}
	id := digest(b)
	path := "studies/" + id
	if e = r.MkdirAll("studies", 0700); e != nil {
		return e
	}
	if prior, e := readBounded(r, path); e != nil || digest(prior) != id {
		tmp := "studies/." + token()
		defer r.Remove(tmp)
		if e = durable(r, tmp, b); e != nil {
			return e
		}
		if e = r.Rename(tmp, path); e != nil {
			return e
		}
	}
	report["id"] = id
	return nil
}

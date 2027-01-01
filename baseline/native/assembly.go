package main

import (
	"archive/zip"
	"bytes"
	"embed"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

//go:embed invent.py explore.py sculpt.py intent.py reconstruct.py artfit.py print_project.py direction.py surfaces.py outside.py atelier.py atelier_worker.py fidelity.py fins.py creative.py artwork.py assembly.py spatial.py camdrive.py bevel.py architect.py motion.py synthesis.py cad.py connectors.py mechanics.py vise.py manufacture.py car.py dfam.py transmission.py gears.py linkage.py iris.py
var assemblyFiles embed.FS

func assemblySchema() M {
	str := M{"type": "string"}
	num := M{"type": "number"}
	vec := func(n int) M { return M{"type": "array", "minItems": n, "maxItems": n, "items": num} }
	props := M{"name": str, "project": str, "revision": M{"type": "integer", "minimum": 1}, "offset": vec(3), "rotation": vec(4), "insert": M{"type": "string", "enum": []string{"+X", "-X", "+Y", "-Y", "+Z", "-Z"}}}
	preference := M{"type": "string", "enum": []string{"auto", "ask", "solid", "snap"}}
	site := M{"type": "object", "additionalProperties": false, "required": []string{"base", "member", "origin", "axis", "grip", "travel"}, "properties": M{
		"base": str, "member": str, "origin": vec(3), "axis": props["insert"], "grip": vec(3), "travel": num,
		"bearing": M{"type": "string", "enum": []string{"auto", "direct", "sleeve"}}, "preference": preference, "shear": num, "pull": num, "torque": num, "diameter": num, "maxDiameter": num}}
	return M{
		"goal": M{"type": "object", "additionalProperties": false, "required": []string{"input", "envelope", "error"}, "properties": M{
			"paths":    M{"type": "array", "minItems": 1, "maxItems": 2, "items": M{"type": "array", "minItems": 3, "maxItems": 25, "items": vec(4)}},
			"maxGears": M{"type": "integer", "minimum": 2, "maximum": 4},
			"axis":     vec(3), "input": M{"type": "array", "minItems": 2, "maxItems": 3, "items": num}, "envelope": vec(3), "error": num, "path": M{"type": "array", "minItems": 3, "maxItems": 25, "items": vec(3)},
			"maxBars": M{"type": "integer", "minimum": 1, "maximum": 7}, "seed": M{"type": "integer", "minimum": 0, "maximum": 2147483647}, "gap": num}},
		"synthesis": M{"type": "object", "additionalProperties": false, "required": []string{"control", "tolerance"}, "properties": M{
			"variables": M{"type": "array", "minItems": 2, "maxItems": 4, "items": M{"type": "object", "additionalProperties": false, "required": []string{"parameter", "bounds", "precision"}, "properties": M{"parameter": str, "bounds": vec(2), "precision": num}}},
			"control":   M{"type": "integer", "minimum": 0, "maximum": 4}, "parameter": str, "bounds": vec(2), "precision": num, "tolerance": num,
			"concurrent": M{"type": "array", "minItems": 4, "maxItems": 4, "items": str},
			"targets":    M{"type": "array", "minItems": 3, "maxItems": 64, "items": vec(2)}}},
		"kinematics": M{"type": "object", "additionalProperties": false, "required": []string{"controls"}, "properties": M{
			"up": M{"type": "object", "additionalProperties": props["insert"]}, "colors": M{"type": "object", "additionalProperties": M{"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"}},
			"controls": M{"type": "array", "minItems": 1, "maxItems": 5, "items": M{"type": "object", "additionalProperties": false, "required": []string{"type", "label", "parts", "range"}, "properties": M{
				"type": M{"type": "string", "enum": []string{"fourbar", "hinge", "slide"}}, "label": str, "parts": M{"type": "array", "items": str, "minItems": 2, "maxItems": 4}, "axis": vec(3), "range": vec(2), "required": vec(2), "margin": num}}}}},
		"connections": M{"type": "object", "additionalProperties": false, "properties": M{
			"preference": preference, "material": M{"type": "string", "enum": []string{"PLA", "PETG", "ABS", "PA", "ASA"}},
			"nozzle": num, "layer": num, "modulus": num, "limit": num, "strain": num,
			"shear": num, "pull": num, "torque": num, "coupon": M{"type": "boolean"},
			"sites": M{"type": "array", "minItems": 1, "maxItems": 8, "items": site}}},
		"action":   M{"type": "string", "enum": []string{"build", "correct", "test", "prepare", "status", "open", "review", "study", "judge", "taste", "invent", "explore", "refine", "adopt", "recall"}},
		"brief":    M{"type": "string", "maxLength": 1600, "description": "Invent takes a functional target like move a pointer 24 mm right in 34 degrees, deflect a tab 3 mm under 2 N, grip 22 mm with 3 N per side, or hold 300 mL with a 58 mm opening. Explore takes 2 to 12 interfaces. Example: hold 2 tools 12 mm 16 mm deep; pass 1 strap 14 x 3 mm 6 mm through. Also drain (deep) or locate (high). Optional on 30 mm centers."},
		"proposal": str, "image": str, "critique": M{"type": "string", "maxLength": 600},
		"change":         M{"type": "string", "enum": []string{"lighter", "softer", "stronger"}},
		"kind":           M{"type": "string", "enum": []string{"vise", "custom", "car", "transmission", "iris", "invent", "form"}},
		"preferenceNote": M{"type": "string", "maxLength": 500, "description": "Only in taste. Omit to inspect, set after opt-in, empty to forget."}, "judgment": M{"type": "string", "maxLength": 8192, "description": "Render-bound scores and explained feature checks for judge."},
		"outside":      M{"type": "string", "maxLength": 32768, "description": "Exterior study JSON. Optional sculpt transaction edits named regions with local profiles, surface changes, Boolean tools and measured probes. Review geometry.image on the fitted STEP. Set direction.design.brief to interpret language with bounded controls, optional feature locks, freedom and Invent, Reinterpret or Replicate mode. For automatic surface reconstruction include direction.design.reconstruct with editable forms and optional locks. Supply only to action study before designing mechanics."},
		"envelope":     M{"type": "string", "description": "Locked exterior asset from study. Supply with decision."},
		"decision":     M{"type": "string", "maxLength": 360, "description": "Explain chosen exterior and intended mechanical layout."},
		"studioRender": M{"type": "boolean", "description": "Local Blender studio image of checked geometry. Required for petal or field features. Downloads verified portable Blender on first use."},
		"appraisal":    M{"type": "string", "maxLength": 8192, "description": "Render-bound creative critique and bounded revision JSON"},
		"art":          M{"type": "string", "maxLength": 65536, "description": "Run 23 JSON design brief, fidelity requires an attached reference and feature list. Optional breakaway support profile, optional creative study settings, with features, protected regions, visual targets, concepts and material palettes."}, "pick": M{"type": "integer", "minimum": 0, "maximum": 4}, "reference": str,
		"project": str, "base": M{"type": "integer", "minimum": 1}, "title": str, "job": str,
		"ratio": num, "terminal": M{"type": "string", "enum": []string{"drum", "flange"}}, "direct": M{"type": "boolean"}, "backstop": M{"type": "boolean"}, "pull": num, "radius": num, "modulus": num, "allowable": num, "efficiency": num, "diameter": num, "backlash": num, "aperture": num, "blades": M{"type": "integer", "enum": []int{6, 8, 10}},
		"components": M{"type": "array", "minItems": 2, "maxItems": 12, "items": M{"type": "object", "properties": props, "additionalProperties": false, "required": []string{"name", "project", "revision"}}},
		"sequence":   M{"type": "array", "maxItems": 12, "items": str}, "bed": vec(3), "tolerance": num,
		"adapt": M{"type": "boolean"}, "overhang": num, "layer": num, "bridgeLimit": num, "foot": num, "segment": M{"type": "boolean"},
		"hole":     M{"type": "string", "enum": []string{"round", "teardrop", "diamond"}},
		"loadAxis": str, "finish": str,
		"lead": num, "clearance": num, "maximum": num, "indexError": num, "relief": num,
	}
}

// One bounded local worker. Only the stdio loop touches the pending pointer.
// Results are published through a channel and revisions use the existing stale-edit guard.
type assemblyTask struct {
	id   string
	done chan assemblyAnswer
}
type assemblyAnswer struct {
	result M
	err    error
}

var pendingAssembly *assemblyTask

func assemblyCall(args M) (M, error) {
	action := arg(args, "action")
	if action == "taste" {
		r, e := designRoot()
		if e != nil {
			return nil, e
		}
		defer r.Close()
		const file = "design-preferences.txt"
		if v, set := args["preferenceNote"]; set {
			note, ok := v.(string)
			if !ok || len(args) != 2 || len(note) > 500 {
				return nil, invalid
			}
			if strings.TrimSpace(note) == "" {
				e = r.Remove(file)
			} else {
				e = liveWrite(r, file, []byte(note))
			}
			if e != nil && !errors.Is(e, os.ErrNotExist) {
				return nil, e
			}
		} else if len(args) != 1 {
			return nil, invalid
		}
		raw, e := readBounded(r, file)
		if e != nil && !errors.Is(e, os.ErrNotExist) {
			return nil, e
		}
		return cadResult(M{"enabled": len(raw) > 0, "preferenceNote": string(raw)}), nil
	}
	if args["preferenceNote"] != nil {
		return nil, invalid
	}
	if action == "judge" {
		return judgeDesign(args)
	}
	if args["judgment"] != nil {
		return nil, invalid
	}
	if action == "review" {
		r, e := designRoot()
		if e != nil {
			return nil, e
		}
		defer r.Close()
		var n int
		if len(args) != 3 || unpack(args["base"], &n) != nil {
			return nil, invalid
		}
		m, e := loadModel(r, arg(args, "project"), n)
		if e != nil {
			return nil, e
		}
		if m.Mechanism["outside"] == nil && m.Mechanism["artwork"] == nil && m.Mechanism["render"] == nil {
			return nil, invalid
		}
		return designImages(r, cadResult(M{"project": m.Project, "revision": n, "outside": m.Mechanism["outside"], "render": m.Mechanism["render"], "artwork": m.Mechanism["artwork"]}), m.Mechanism)
	}
	if action == "open" {
		if len(args) != 2 {
			return nil, invalid
		}
		return call(M{"name": "open_studio", "arguments": M{"project": args["project"]}})
	}
	if action == "status" {
		if len(args) != 2 || pendingAssembly == nil || pendingAssembly.id != arg(args, "job") {
			return nil, invalid
		}
	} else {
		if action != "study" && action != "build" && action != "correct" && action != "test" && action != "prepare" && !exploration(action) {
			return nil, invalid
		}
		if pendingAssembly != nil {
			return nil, fmt.Errorf("Finish assembly first. Request status with job %s", pendingAssembly.id)
		}
		j := &assemblyTask{token(), make(chan assemblyAnswer, 1)}
		pendingAssembly = j
		go func() { res, e := assemble(args); j.done <- assemblyAnswer{res, e} }()
	}
	select {
	case out := <-pendingAssembly.done:
		pendingAssembly = nil
		return out.result, out.err
	case <-time.After(9 * time.Second):
		return cadResult(M{"ready": false, "job": pendingAssembly.id, "next": "Continue assembly with action status and the same job"}), nil
	}
}

func assemble(args M) (M, error) {
	if exploration(arg(args, "action")) {
		return exploreProduct(args)
	}
	return assembleVariant(args, nil)
}
func assembleVariant(args M, trial *variant) (M, error) {
	eng, e := installed()
	if e != nil {
		return nil, e
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	title := arg(args, "title")
	project := arg(args, "project")
	action := arg(args, "action")
	var base int
	prepare := action == "prepare"
	var source model
	single := false
	if prepare && project == "" {
		return nil, errors.New("Select a saved assembly or CAD solid")
	}
	for k := range args {
		special := k == "adapt" || k == "overhang" || k == "layer" || k == "foot" || k == "bridgeLimit" || k == "hole" || k == "loadAxis" || k == "finish" || k == "segment"
		if prepare && !special && k != "project" && k != "base" && k != "action" || !prepare && special {
			return nil, invalid
		}
	}
	var spec = M{"kind": "vise", "bed": []int{220, 220, 250}, "tolerance": .1, "lead": 6, "clearance": .48, "relief": 0, "indexError": 0, "maximum": 56, "sequence": []string{"thread", "slide", "stops", "index", "pads", "wheel"}}
	if action != "correct" {
		spec["relief"] = 4.5
	}
	if project != "" {
		m, h, er := latest(r, project)
		if er != nil {
			return nil, er
		}
		if unpack(args["base"], &base) != nil || base != h || m.Revision != base {
			return nil, stale
		}
		source = m
		single = prepare && m.CAD != nil
		if !single && (m.Mechanism == nil || m.Mechanism["stepHash"] != m.Asset) {
			return nil, invalid
		}
		if len(m.Protected) > 0 && action != "test" {
			return nil, errors.New("Unprotect marked faces before replacing an assembly")
		}
		var ok bool
		if single {
			spec = M{"kind": "part"}
			ok = true
		} else {
			spec, ok = m.Mechanism["spec"].(M)
		}
		if spec["kind"] == "iris" || spec["kind"] == "transmission" {
			if prepare {
				return nil, errors.New("Plates are already sliced. Rebuild with correct and your saved revision.")
			}
			if len(m.Pins) > 0 || m.Split != nil {
				return nil, errors.New("Rebuild an unmarked revision")
			}
		}
		if prepare || spec["process"] != nil {
			if len(m.Pins) > 0 || m.Split != nil || len(m.Protected) > 0 {
				return nil, errors.New("Use a full unmarked revision. Existing pins, cuts and protected regions are kept.")
			}
			pr := standard()
			if m.Printer != nil {
				pr = *m.Printer
			}
			if pr.Shape != "rectangle" || pr.Margin > 5 || pr.Spacing > 5 || len(pr.Exclude) > 0 || pr.Brim+pr.Raft+pr.Support > 0 || len(pr.Pieces) > 0 {
				return nil, errors.New("Use a rectangular profile with up to 5 mm margin and spacing, no exclusions, individual overrides or extra print allowances")
			}
			if (spec["kind"] == "iris" || spec["kind"] == "transmission") && m.Printer != nil {
				spec["process"].(M)["nozzle"] = pr.Nozzle
				if pr.BridgeLimit != nil {
					spec["process"].(M)["bridgeLimit"] = *pr.BridgeLimit
				}
				if pr.Overhang != nil {
					spec["process"].(M)["overhang"] = *pr.Overhang
				}
			}
			if prepare {
				opts := M{"nozzle": pr.Nozzle, "layer": .2, "foot": .15, "overhang": 45, "bridgeLimit": 30, "hole": "round", "adapt": false, "finish": "none", "loadAxis": "none", "segment": false}
				if pr.BridgeLimit != nil {
					opts["bridgeLimit"] = *pr.BridgeLimit
				}
				if pr.Overhang != nil {
					opts["overhang"] = *pr.Overhang
				}
				for k, v := range args {
					if _, exists := opts[k]; exists {
						opts[k] = v
					}
				}
				if _, ok := opts["adapt"].(bool); !ok {
					return nil, invalid
				}
				if opts["hole"] != "round" && spec["kind"] != "car" {
					return nil, errors.New("Only decorative wheel openings allow relief")
				}
				// Carry the actual dimensions of an already adapted model across re-slices.
				if prior, ok := spec["process"].(M); ok && !opts["adapt"].(bool) {
					if spec["kind"] == "car" && (prior["adapt"] != false || prior["bodySpan"] != nil) {
						opts["bodySpan"] = m.Mechanism["bridge"]
					}
					if spec["kind"] == "vise" && spec["flankDepth"] != nil {
						opts["threadDepth"] = spec["flankDepth"]
					}
				}
				spec["process"] = opts
			}
			spec["bed"] = []float64{pr.X, pr.Y, pr.Z}
		}
		if !ok {
			return nil, invalid
		}
		if title == "" {
			title = m.Title
		}
		if k := arg(args, "kind"); k != "" && k != spec["kind"] {
			return nil, invalid
		}
	} else if args["base"] != nil {
		return nil, invalid
	}
	if action == "study" {
		for k := range args {
			if k != "action" && k != "outside" && k != "reference" && k != "studioRender" {
				return nil, invalid
			}
		}
		if n := len(arg(args, "outside")); n == 0 || n > 32768 {
			return nil, invalid
		}
		spec = M{"kind": "form"}
	} else if args["outside"] != nil {
		return nil, invalid
	}
	if spec["envelope"] != nil {
		for _, k := range []string{"envelope", "decision", "reference"} {
			if v, ok := args[k]; ok && v != spec[k] {
				if k == "envelope" && action == "correct" && project != "" {
					raw, err := readAsset(r, arg(args, k))
					var study struct {
						Parent    string
						Direction struct {
							Design struct{ Brief struct{ Mode string } }
						}
					}
					if err == nil && json.Unmarshal(raw, &study) == nil && study.Parent == arg(spec, k) && study.Direction.Design.Brief.Mode != "" {
						continue
					}
				}
				return nil, errors.New("Exterior is locked. Start a new study to change it")
			}
		}
	}
	allowed := assemblySchema()
	for k, v := range args {
		if allowed[k] == nil || k == "job" {
			return nil, invalid
		}
		switch k {
		case "action", "title", "base", "project":
			continue
		}
		if !prepare {
			spec[k] = v
		}
	}
	if spec["kind"] != "invent" && args["goal"] != nil {
		return nil, invalid
	}
	dir, e := os.MkdirTemp("", "xel-assembly-")
	if e != nil {
		return nil, e
	}
	defer os.RemoveAll(dir)
	if spec["envelope"] != nil || spec["decision"] != nil {
		b, err := readAsset(r, arg(spec, "envelope"))
		if err != nil || len(b) > 262144 || len(arg(spec, "decision")) < 10 || len(arg(spec, "decision")) > 360 {
			return nil, invalid
		}
		if err = os.WriteFile(filepath.Join(dir, "Envelope.json"), b, 0600); err != nil {
			return nil, err
		}
	}
	if action == "study" || spec["envelope"] != nil {
		data := []byte(arg(args, "outside"))
		if action != "study" {
			data, e = os.ReadFile(filepath.Join(dir, "Envelope.json"))
			if e != nil {
				return nil, e
			}
		}
		var plan struct {
			Parent    string
			Sculpt    M
			Direction *struct {
				Views  []struct{ Asset string }
				Design struct{ Brief struct{ Mode string } }
			}
			Selection struct{ Choices string }
		}
		if json.Unmarshal(data, &plan) != nil {
			return nil, invalid
		}
		if action == "correct" && plan.Sculpt != nil {
			if critique, ok := plan.Sculpt["critique"].(M); ok && plan.Parent != "" && args["envelope"] != nil {
				prev, _ := source.Mechanism["outside"].(M)
				dir, _ := prev["direction"].(M)
				geo, _ := dir["geometry"].(M)
				if project == "" || plan.Parent != arg(prev, "envelope") || arg(critique, "step") != source.Asset || arg(critique, "image") != arg(geo, "image") {
					return nil, errors.New("Reopen the parent STEP and inspection sheet before applying this critique")
				}
			}
		}
		if plan.Direction != nil {
			if len(plan.Direction.Views) > 4 || (len(plan.Direction.Views) == 0 && plan.Direction.Design.Brief.Mode != "Invent") {
				return nil, invalid
			}
			transfer := func(id, name string) error {
				b, err := readAsset(r, id)
				if err != nil || digest(b) != id {
					return invalid
				}
				return os.WriteFile(filepath.Join(dir, name), b, 0600)
			}
			if action == "study" && plan.Parent != "" && plan.Sculpt != nil {
				if err := transfer(plan.Parent, "Parent.json"); err != nil {
					return nil, err
				}
			}
			for i, v := range plan.Direction.Views {
				if err := transfer(v.Asset, fmt.Sprintf("target%d.png", i)); err != nil {
					return nil, err
				}
			}
			if action != "study" {
				if err := transfer(plan.Selection.Choices, "Choices.png"); err != nil {
					return nil, err
				}
			}
		}
		if id := arg(spec, "reference"); id != "" {
			b, err := readAsset(r, id)
			if err != nil {
				return nil, err
			}
			if err = os.WriteFile(filepath.Join(dir, "reference.png"), b, 0600); err != nil {
				return nil, err
			}
		}
	}
	prevFit, _ := source.Mechanism["outside"].(M)
	if prevFit["direction"] != nil && args["appraisal"] != nil {
		return nil, errors.New("Use judge on the reviewed render")
	}
	gallery, _ := source.Mechanism["artwork"].(M)
	studio, _ := gallery["studio"].(M)
	if prior, ok := gallery["fidelity"].(M); ok {
		for k := range args {
			switch k {
			case "base", "action", "project", "title", "appraisal", "art", "pick", "studioRender":
			default:
				return nil, invalid
			}
		}
		var a M
		if json.Unmarshal([]byte(arg(spec, "art")), &a) != nil || a["fidelity"] == nil {
			return nil, invalid
		}
		data, err := json.Marshal(prior)
		if err != nil || os.WriteFile(filepath.Join(dir, "fidelity.json"), data, 0600) != nil {
			return nil, invalid
		}
	} else if studio != nil {
		for k := range args {
			switch k {
			case "project", "base", "action", "appraisal", "title":
			default:
				return nil, errors.New("Continue from the current renders with an appraisal")
			}
		}
		if arg(args, "appraisal") == "" || len(arg(args, "appraisal")) > 8192 {
			return nil, invalid
		}
		prior, err := json.Marshal(gallery)
		if err != nil || os.WriteFile(filepath.Join(dir, "prior.json"), prior, 0600) != nil {
			return nil, invalid
		}
		restore := func(file, id string) error {
			b, err := readAsset(r, id)
			if err != nil {
				return err
			}
			return os.WriteFile(filepath.Join(dir, file), b, 0600)
		}
		if err := restore("Studies.png", arg(studio, "sheet")); err != nil {
			return nil, err
		}
		cards, _ := gallery["concepts"].([]any)
		for i, v := range cards {
			c, _ := v.(M)
			if err := restore(fmt.Sprintf("concept%d.png", i+1), arg(c, "image")); err != nil {
				return nil, err
			}
		}
	} else if args["appraisal"] != nil {
		return nil, invalid
	}
	if spec["art"] != nil {
		if prepare || trial != nil || len(source.Pins) > 0 || source.Split != nil || len(arg(spec, "art")) > 65536 {
			return nil, invalid
		}
		if id := arg(spec, "reference"); id != "" {
			b, e := readAsset(r, id)
			if e != nil {
				return nil, e
			}
			if e = os.WriteFile(filepath.Join(dir, "reference.png"), b, 0600); e != nil {
				return nil, e
			}
		}
	}
	if spec["kind"] == "form" {
		for _, k := range []string{"lead", "clearance", "maximum", "indexError", "sequence", "relief"} {
			delete(spec, k)
		}
		if title == "" {
			title = "Form study"
		}
	} else if spec["kind"] == "transmission" || spec["kind"] == "iris" {
		if project == "" {
			for _, k := range []string{"lead", "clearance", "maximum", "indexError", "sequence", "relief"} {
				delete(spec, k)
			}
			spec["process"] = M{"nozzle": .4, "layer": .2, "foot": .15, "overhang": 45, "bridgeLimit": 30, "hole": "round", "adapt": false, "finish": "none", "loadAxis": "none", "segment": false}
		}
		if title == "" {
			title = "Planetary transmission"
			if spec["kind"] == "iris" {
				title = "Mechanical iris"
			} else if spec["terminal"] == "drum" {
				title = "Planetary winch"
			}
		}
	} else if spec["kind"] == "invent" {
		if prepare {
			return nil, errors.New("An invented design already includes plates. Rebuild with correct to change its goal.")
		}
		for _, k := range []string{"lead", "maximum", "indexError", "sequence", "relief", "clearance"} {
			if args[k] != nil {
				return nil, invalid
			}
			delete(spec, k)
		}
		if title == "" {
			title = "Path study"
		}
	} else if spec["kind"] == "custom" {
		var items []map[string]any
		if unpack(spec["components"], &items) != nil || len(items) < 2 || len(items) > 12 {
			return nil, invalid
		}
		order := []string{}
		for i, item := range items {
			var n int
			if unpack(item["revision"], &n) != nil {
				return nil, invalid
			}
			m, er := loadModel(r, arg(item, "project"), n)
			if er != nil {
				return nil, er
			}
			if m.CAD == nil {
				return nil, errors.New("Select a checked cad_part revision for each instance")
			}
			b, er := readAsset(r, m.Asset)
			if er != nil {
				return nil, er
			}
			if er = os.WriteFile(filepath.Join(dir, fmt.Sprintf("input%d.step", i)), b, 0600); er != nil {
				return nil, er
			}
			if spec["synthesis"] != nil || spec["art"] != nil {
				recipe, err := json.Marshal(M{"program": m.CAD.Program, "parameters": m.CAD.Parameters, "checks": m.CAD.Checks, "engine": m.CAD.Engine, "sketches": m.CAD.Sketches})
				if err != nil {
					return nil, err
				}
				if err = os.WriteFile(filepath.Join(dir, fmt.Sprintf("source%d.json", i)), recipe, 0600); err != nil {
					return nil, err
				}
			}
			order = append(order, arg(item, "name"))
		}
		if args["sequence"] == nil && (project == "" || args["components"] != nil) {
			spec["sequence"] = order
		}
		for _, k := range []string{"lead", "clearance", "maximum", "indexError", "relief"} {
			if args[k] != nil {
				return nil, invalid
			}
			delete(spec, k)
		}
		if title == "" {
			title = "Assembly"
		}
	} else if spec["kind"] == "car" {
		for _, k := range []string{"lead", "maximum", "indexError", "sequence", "relief", "components"} {
			if args[k] != nil {
				return nil, invalid
			}
			delete(spec, k)
		}
		if project == "" {
			spec["style"] = "speedster"
		}
		if project == "" && args["clearance"] == nil {
			spec["clearance"] = .7
		}
		if title == "" {
			title = "Pip · toy speedster"
		}
	} else if title == "" {
		title = "Self-centering vise"
	}
	if !titleOK(title) {
		return nil, invalid
	}
	if trial != nil {
		spec["reinforcement"] = trial.value
	}
	slicer := ""
	var art M
	if json.Unmarshal([]byte(arg(spec, "art")), &art) == nil && art["breakaway"] != nil && spec["process"] == nil {
		slicer, e = slicerPath()
		if e != nil {
			return nil, e
		}
	}
	if spec["process"] != nil {
		if spec["kind"] == "custom" {
			return nil, errors.New("Prepare each checked CAD solid separately")
		}
		if single {
			b, err := readAsset(r, source.Asset)
			if err != nil {
				return nil, err
			}
			if err = os.WriteFile(filepath.Join(dir, "input.step"), b, 0600); err != nil {
				return nil, err
			}
		} else if spec["kind"] != "iris" && spec["kind"] != "transmission" {
			var ids []string
			if unpack(source.Mechanism["archive"], &ids) != nil {
				return nil, invalid
			}
			var data []byte
			for _, id := range ids {
				b, err := readAsset(r, id)
				if err != nil {
					return nil, err
				}
				data = append(data, b...)
			}
			if digest(data) != source.Mechanism["archiveHash"] {
				return nil, invalid
			}
			if err := os.WriteFile(filepath.Join(dir, "previous.zip"), data, 0600); err != nil {
				return nil, err
			}
		}
		slicer, e = slicerPath()
		if e != nil {
			return nil, e
		}
	}
	payload, e := json.Marshal(M{"spec": spec, "correct": action == "correct"})
	if e != nil || len(payload) > 98304 {
		return nil, invalid
	}
	modules, _ := assemblyFiles.ReadDir(".")
	for _, file := range modules {
		b, er := assemblyFiles.ReadFile(file.Name())
		if er != nil {
			return nil, er
		}
		if er = os.WriteFile(filepath.Join(dir, file.Name()), b, 0600); er != nil {
			return nil, er
		}
	}
	limit := 10 * time.Minute
	if spec["art"] != nil || spec["studioRender"] == true {
		limit = 30 * time.Minute
	}
	ctx, cancel := engineContext(limit)
	defer cancel()
	cmd := exec.CommandContext(ctx, eng.python, "-I", "assembly.py", eng.parcad, slicer)
	cmd.Dir = dir
	cmd.Stdin = bytes.NewReader(payload)
	for _, key := range []string{"PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "HOME", "LANG", "LD_LIBRARY_PATH"} {
		if v, ok := os.LookupEnv(key); ok {
			cmd.Env = append(cmd.Env, key+"="+v)
		}
	}
	if spec["studioRender"] == true {
		if spec["kind"] == "part" {
			return nil, errors.New("Use studioRender on an assembly or form")
		}
		engine, err := blenderPath()
		if err != nil {
			return nil, err
		}
		cmd.Env = append(cmd.Env, "XEL_BLENDER="+engine)
	}
	cmd.Env = append(cmd.Env, "OPENBLAS_NUM_THREADS=1", "OMP_NUM_THREADS=1")
	if e := prepareLive(cmd); e != nil {
		return nil, e
	}
	out, e := cmd.Output()
	if ctx.Err() != nil {
		return nil, errors.New("Assembly worker timed out. No revision saved")
	}
	if e != nil {
		return nil, fmt.Errorf("Local assembly failed: %w", e)
	}
	var report M
	lines := bytes.Split(bytes.TrimSpace(out), []byte("\n"))
	if json.Unmarshal(lines[len(lines)-1], &report) != nil {
		return nil, errors.New("Missing assembly result")
	}
	saveFile := func(file, id string) error {
		b, err := os.ReadFile(filepath.Join(dir, file))
		if err != nil || digest(b) != id {
			return invalid
		}
		_, err = assetCall(M{"blob": base64.StdEncoding.EncodeToString(b)})
		return err
	}
	if action == "study" {
		if report["passed"] != true {
			return cadResult(report), nil
		}
		if sel, ok := report["selection"].(M); ok {
			if err := saveFile("Choices.png", arg(sel, "choices")); err != nil {
				return nil, err
			}
		}
		for file, k := range map[string]string{"Study.png": "study", "Concept.png": "concept", "Envelope.json": "envelope"} {
			if err := saveFile(file, arg(report, k)); err != nil {
				return nil, err
			}
		}
		return designImages(r, cadResult(report), report)
	}
	if fit, ok := report["outside"].(M); ok {
		if fit["step"] != report["stepHash"] || fit["envelope"] != spec["envelope"] {
			return nil, invalid
		}
		if d, ok := fit["direction"].(M); ok {
			if g, ok := d["geometry"].(M); ok {
				if g["step"] != report["stepHash"] {
					return nil, invalid
				}
				if err := saveFile("Geometry.png", arg(g, "image")); err != nil {
					return nil, err
				}
			}
			if id := arg(d, "overlay"); id != "" {
				if err := saveFile("Overlay.png", id); err != nil {
					return nil, err
				}
			}
			if err := saveFile("Visual.png", arg(d, "visual")); err != nil {
				return nil, err
			}
		}
		if err := saveFile("Fit.png", arg(fit, "image")); err != nil {
			return nil, err
		}
	}
	if render, ok := report["render"].(M); ok {
		b, err := os.ReadFile(filepath.Join(dir, "Studio.png"))
		if err != nil || digest(b) != arg(render, "image") || arg(render, "step") != arg(report, "stepHash") {
			return nil, invalid
		}
		if _, err = assetCall(M{"blob": base64.StdEncoding.EncodeToString(b)}); err != nil {
			return nil, err
		}
	}
	if gallery, ok := report["artwork"].(M); ok {
		if review, ok := gallery["studio"].(M); ok {
			b, err := os.ReadFile(filepath.Join(dir, "Studies.png"))
			if err != nil || digest(b) != arg(review, "sheet") {
				return nil, invalid
			}
			if _, err := assetCall(M{"blob": base64.StdEncoding.EncodeToString(b)}); err != nil {
				return nil, err
			}
		}
		cards, ok := gallery["concepts"].([]any)
		if !ok {
			return nil, invalid
		}
		for i, v := range cards {
			card := v.(M)
			if card["image"] == nil {
				continue
			}
			b, err := os.ReadFile(filepath.Join(dir, fmt.Sprintf("concept%d.png", i+1)))
			if err != nil || digest(b) != arg(card, "image") {
				return nil, invalid
			}
			if _, err = assetCall(M{"blob": base64.StdEncoding.EncodeToString(b)}); err != nil {
				return nil, err
			}
		}
	}
	report["saved"] = false
	if action == "test" || report["passed"] != true {
		return designImages(r, cadResult(report), report)
	}
	filename := "Assembly.step"
	if single {
		filename = "input.step"
	}
	step, e := os.ReadFile(filepath.Join(dir, filename))
	if e != nil || digest(step) != report["stepHash"] || len(step) > maxFile {
		return nil, errors.New("Invalid assembly STEP")
	}
	archive, e := os.ReadFile(filepath.Join(dir, "Print.zip"))
	if e != nil || len(archive) > 64<<20 || len(archive) == 0 {
		return nil, errors.New("Manufacturing bundle exceeds 64 MiB")
	}
	if trial != nil {
		trial.step = step
		trial.archive = archive
		trial.mechanism = report
		return nil, nil
	}
	if single {
		if _, now, err := latest(r, project); err != nil || now != base || source.Asset != digest(step) {
			return nil, stale
		}
	}
	if e = storeAssembly(report, step, archive); e != nil {
		return nil, e
	}
	if single {
		report["saved"] = false
		report["project"] = project
		report["revision"] = base
		return designImages(r, cadResult(report), report)
	}
	req := M{"action": "create", "kind": "solid", "format": "step", "asset": digest(step), "title": title, "dimensions": report["dimensions"]}
	if project != "" {
		req = M{"action": "edit", "project": project, "base": base, "title": title, "dimensions": report["dimensions"]}
	}
	result, e := modelWithCAD(req, nil, digest(step), report)
	if e != nil {
		return nil, e
	}
	data := result["structuredContent"].(M)
	data["studioMode"] = "studio"
	data["saved"] = true
	data["passed"] = true
	result["content"] = cadResult(M{"project": data["project"], "revision": data["revision"], "report": report})["content"]
	return designImages(r, result, report)
}

func designImages(r *os.Root, result, report M) (M, error) {
	fit, _ := report["outside"].(M)
	sel, _ := report["selection"].(M)
	dir, _ := fit["direction"].(M)
	if dir != nil {
		sel, _ = dir["selection"].(M)
	}
	geometry, _ := dir["geometry"].(M)
	for _, id := range []string{arg(geometry, "image"), arg(sel, "choices"), arg(dir, "visual"), arg(dir, "overlay"), arg(report, "concept"), arg(report, "study"), arg(fit, "image")} {
		if id != "" {
			b, e := readAsset(r, id)
			if e != nil {
				return nil, e
			}
			result["content"] = append(result["content"].([]M), M{"type": "image", "mimeType": "image/png", "data": base64.StdEncoding.EncodeToString(b)})
		}
	}
	if render, ok := report["render"].(M); ok {
		b, e := readAsset(r, arg(render, "image"))
		if e != nil {
			return nil, e
		}
		result["content"] = append(result["content"].([]M), M{"type": "image", "mimeType": "image/png", "data": base64.StdEncoding.EncodeToString(b)})
	}
	gallery, ok := report["artwork"].(M)
	if !ok {
		return result, nil
	}
	cards, ok := gallery["concepts"].([]any)
	if !ok {
		return nil, invalid
	}
	content := result["content"].([]M)
	if review, ok := gallery["studio"].(M); ok {
		b, e := readAsset(r, arg(review, "sheet"))
		if e != nil {
			return nil, e
		}
		content = append(content, M{"type": "text", "text": "Construction studies. Copper shows cutting tools. Outlined studies advanced to checked CAD."}, M{"type": "image", "mimeType": "image/png", "data": base64.StdEncoding.EncodeToString(b)})
	}
	for _, v := range cards {
		card, ok := v.(M)
		if !ok {
			return nil, invalid
		}
		if card["image"] == nil {
			continue
		}
		b, e := readAsset(r, arg(card, "image"))
		if e != nil {
			return nil, e
		}
		content = append(content, M{"type": "text", "text": fmt.Sprintf("Concept %v. %s. CAD axonometric, front and top.", card["index"], arg(card, "name"))}, M{"type": "image", "mimeType": "image/png", "data": base64.StdEncoding.EncodeToString(b)})
	}
	result["content"] = content
	return result, nil
}
func storeAssembly(report M, step, archive []byte) error {
	var e error
	store := func(b []byte) error { _, err := assetCall(M{"blob": base64.StdEncoding.EncodeToString(b)}); return err }
	if e = store(step); e != nil {
		return e
	}
	report["archiveHash"] = digest(archive)
	var chunks []string
	for len(archive) > 0 {
		i := min(maxFile, len(archive))
		if e = store(archive[:i]); e != nil {
			return e
		}
		chunks = append(chunks, digest(archive[:i]))
		archive = archive[i:]
	}
	report["archive"] = chunks
	report["saved"] = true
	return nil
}

// Attach an explicit visual critique to the exact saved pose and its report.
// This operation never regenerates the model or invents subjective scores.
func judgeDesign(args M) (M, error) {
	var base int
	var vote struct {
		Render, Visual, Study string
		Scores                map[string]int
		Checks                []struct {
			Match *bool
			Why   string
		}
	}
	raw := arg(args, "judgment")
	if len(args) != 4 || len(raw) > 8192 || unpack(args["base"], &base) != nil || json.Unmarshal([]byte(raw), &vote) != nil {
		return nil, invalid
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	m, h, e := latest(r, arg(args, "project"))
	if e != nil || h != base || m.Revision != base {
		return nil, stale
	}
	report := m.Mechanism
	fit, _ := report["outside"].(M)
	dir, _ := fit["direction"].(M)
	render, _ := report["render"].(M)
	var cues []string
	if m.Asset != arg(report, "stepHash") || m.Asset != arg(render, "step") || vote.Render != arg(render, "image") || vote.Visual != arg(dir, "visual") || vote.Visual == "" || unpack(dir["cues"], &cues) != nil || len(cues) != len(vote.Checks) {
		return nil, errors.New("Review the current render and every required feature")
	}
	weights := map[string]int{"silhouette": 15, "proportions": 15, "continuity": 20, "identity": 20, "negativeSpace": 10, "detail": 10, "material": 5, "coherence": 5}
	threshold := 850
	var measured map[string]float64
	evaluation, _ := dir["evaluation"].(M)
	brief, _ := evaluation["brief"].(M)
	free := arg(brief, "mode") == "Reinterpret" || arg(brief, "mode") == "Invent"
	if arg(dir, "overlay") != "" && !free {
		threshold = 900
		weights["continuity"] = 15
		weights["identity"] = 15
		weights["judgment"] = 10
		if unpack(dir["quality"], &measured) != nil || len(measured) < 7 {
			return nil, invalid
		}
	}
	if len(vote.Scores) != len(weights) {
		return nil, invalid
	}
	score := 0
	for name, w := range weights {
		v, ok := vote.Scores[name]
		if !ok || v < 0 || v > 10 {
			return nil, invalid
		}
		points := v * w
		if q, ok := measured[name]; ok && (name == "silhouette" || name == "proportions" || name == "detail" || name == "negativeSpace" || name == "coherence") {
			points = min(points, int(q*10*float64(w)+0.5))
		}
		score += points
	}
	checks := []M{}
	ok := score >= threshold && report["passed"] == true
	if dir["loadRequired"] == true || vote.Study != "" {
		if !assetID.MatchString(vote.Study) {
			return nil, errors.New("Supply a structural screen for this revision")
		}
		data, err := readBounded(r, "studies/"+vote.Study)
		var evidence struct {
			Project, StepHash, Status string
			Revision                  int
			StressThresholdMultiplier float64
			Fine                      struct{ Factor *float64 }
			RelativeChange            map[string]*float64
		}
		if err != nil || digest(data) != vote.Study || json.Unmarshal(data, &evidence) != nil || evidence.Project != m.Project || evidence.StepHash != m.Asset || evidence.Revision != base || evidence.Status != "screening" {
			return nil, errors.New("Recheck loads after modifying a design")
		}
		clear := evidence.StressThresholdMultiplier > 1 && evidence.Fine.Factor != nil && *evidence.Fine.Factor > 1 && len(evidence.RelativeChange) > 0
		for _, delta := range evidence.RelativeChange {
			clear = clear && delta != nil && *delta <= 0.15
		}
		dir["screen"] = M{"id": vote.Study, "withinThresholds": clear, "strength": "inconclusive"}
		ok = ok && clear
	}
	var views []M
	if unpack(dir["views"], &views) != nil || (len(views) == 0 && arg(brief, "mode") != "Invent") {
		return nil, invalid
	}
	if free {
		ok = ok && evaluation["targetsMet"] == true
		evaluation["review"] = "recorded"
	} else {
		for _, v := range views {
			ok = ok && v["passed"] == true
		}
	}
	for i, c := range vote.Checks {
		if c.Match == nil || len(strings.TrimSpace(c.Why)) < 10 || len(c.Why) > 240 {
			return nil, invalid
		}
		ok = ok && *c.Match
		checks = append(checks, M{"name": cues[i], "match": *c.Match, "why": c.Why})
	}
	art, _ := report["artwork"].(M)
	f, _ := art["fidelity"].(M)
	if f != nil {
		ok = ok && f["outline"] == true
	}
	dir["state"] = "Rebuild"
	if ok {
		dir["state"] = "Accepted"
	}
	dir["critique"] = M{"scores": vote.Scores, "score": float64(score) / 10, "checks": checks, "base": base, "render": vote.Render, "visual": vote.Visual}
	if f != nil {
		f["visual"] = ok
		f["state"] = dir["state"]
	}
	report["accepted"] = ok
	var keys []string
	if unpack(report["archive"], &keys) != nil {
		return nil, invalid
	}
	var source, updated bytes.Buffer
	for _, key := range keys {
		b, err := readAsset(r, key)
		if err != nil {
			return nil, err
		}
		source.Write(b)
	}
	if digest(source.Bytes()) != arg(report, "archiveHash") {
		return nil, invalid
	}
	z, err := zip.NewReader(bytes.NewReader(source.Bytes()), int64(source.Len()))
	if err != nil {
		return nil, err
	}
	out := zip.NewWriter(&updated)
	for _, file := range z.File {
		if file.Name != "Report.json" {
			if err = out.Copy(file); err != nil {
				return nil, err
			}
		}
	}
	clean := M{}
	for k, v := range report {
		if k != "archive" && k != "archiveHash" && k != "saved" {
			clean[k] = v
		}
	}
	writer, err := out.Create("Report.json")
	if err != nil {
		return nil, err
	}
	if err = json.NewEncoder(writer).Encode(clean); err != nil {
		return nil, err
	}
	if err = out.Close(); err != nil {
		return nil, err
	}
	step, err := readAsset(r, m.Asset)
	if err != nil || digest(step) != m.Asset || updated.Len() > 64<<20 {
		return nil, invalid
	}
	if err = storeAssembly(report, step, updated.Bytes()); err != nil {
		return nil, err
	}
	res, err := modelWithCAD(M{"action": "edit", "project": m.Project, "base": base}, nil, m.Asset, report)
	if err != nil {
		return nil, err
	}
	data := res["structuredContent"].(M)
	data["saved"] = true
	data["passed"] = true
	data["studioMode"] = "studio"
	res["content"] = cadResult(M{"project": m.Project, "revision": data["revision"], "direction": dir})["content"]
	return designImages(r, res, report)
}

// Exploration records are local and content-addressed. A design_asset upload
// cannot stand in for a checked candidate. Only adopt creates a new project.
func exploration(action string) bool {
	return action == "invent" || action == "explore" || action == "refine" || action == "adopt" || action == "recall"
}

func exploreProduct(args M) (M, error) {
	action := arg(args, "action")
	allowed := map[string]string{
		"explore": " action brief bed ",
		"invent":  " action brief bed title ",
		"refine":  " action proposal image pick change critique ",
		"adopt":   " action proposal image pick title ",
		"recall":  " action proposal ",
	}
	for k := range args {
		if k == "" || strings.Contains(k, " ") || !strings.Contains(allowed[action], " "+k+" ") {
			return nil, invalid
		}
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	payload := M{}
	if action == "explore" || action == "invent" {
		if _, ok := args["title"]; ok && !titleOK(arg(args, "title")) {
			return nil, invalid
		}
		brief := arg(args, "brief")
		if len(brief) == 0 || len(brief) > 1600 {
			return nil, invalid
		}
		payload["brief"] = brief
		if val, ok := args["bed"]; ok {
			var bed []float64
			if unpack(val, &bed) != nil || len(bed) != 3 {
				return nil, invalid
			}
			payload["bed"] = bed
		}
	} else {
		id := arg(args, "proposal")
		if !assetID.MatchString(id) {
			return nil, invalid
		}
		b, e := r.ReadFile("explore-" + id + ".json")
		var saved M
		if e != nil || digest(b) != id || json.Unmarshal(b, &saved) != nil || saved["passed"] != true {
			return nil, invalid
		}
		if action == "recall" {
			saved["proposal"] = id
			return designImages(r, cadResult(saved), saved)
		}
		options, ok := saved["candidates"].([]any)
		var pick int
		if !ok || args["pick"] == nil || unpack(args["pick"], &pick) != nil || pick < 0 || pick >= len(options) || arg(args, "image") != arg(saved, "concept") {
			return nil, invalid
		}
		choice, ok := options[pick].(M)
		if !ok {
			return nil, invalid
		}
		if action == "adopt" {
			title := arg(args, "title")
			if title == "" {
				title = "Product study"
			}
			return modelCall(M{"action": "create", "kind": "solid", "format": "step", "asset": choice["stepHash"], "dimensions": choice["dimensions"], "title": title})
		}
		if saved["objective"] != nil {
			return nil, errors.New("Re-run invent with the revised functional goal. The previous study is unchanged.")
		}
		text, change := strings.TrimSpace(arg(args, "critique")), arg(args, "change")
		if len(text) < 8 || len(text) > 600 || (change != "lighter" && change != "softer" && change != "stronger") {
			return nil, invalid
		}
		payload = M{"brief": saved["brief"], "bed": saved["bed"], "prior": choice, "change": change}
	}
	eng, e := installed()
	if e != nil {
		return nil, e
	}
	slicer, e := slicerPath()
	if e != nil {
		return nil, e
	}
	dir, e := os.MkdirTemp("", "xel-explore-")
	if e != nil {
		return nil, e
	}
	defer os.RemoveAll(dir)
	worker := "explore.py"
	modules := []string{"explore.py", "mechanics.py", "manufacture.py", "dfam.py"}
	if action == "invent" {
		worker = "invent.py"
		modules = append(modules, worker, "architect.py", "motion.py")
	}
	for _, file := range modules {
		b, err := assemblyFiles.ReadFile(file)
		if err != nil {
			return nil, err
		}
		if err = os.WriteFile(filepath.Join(dir, file), b, 0600); err != nil {
			return nil, err
		}
	}
	data, e := json.Marshal(payload)
	if e != nil {
		return nil, e
	}
	ctx, cancel := engineContext(10 * time.Minute)
	defer cancel()
	cmd := exec.CommandContext(ctx, eng.python, "-I", worker, eng.parcad, slicer)
	cmd.Dir = dir
	cmd.Stdin = bytes.NewReader(data)
	for _, key := range []string{"PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "HOME", "LANG", "LD_LIBRARY_PATH"} {
		if v, ok := os.LookupEnv(key); ok {
			cmd.Env = append(cmd.Env, key+"="+v)
		}
	}
	if e = os.WriteFile(filepath.Join(dir, "live.py"), livePython, 0600); e != nil {
		return nil, e
	}
	out, e := cmd.Output()
	if e != nil {
		return nil, fmt.Errorf("Local product study failed, no project changed: %w", e)
	}
	var report M
	lines := bytes.Split(bytes.TrimSpace(out), []byte("\n"))
	if json.Unmarshal(lines[len(lines)-1], &report) != nil {
		return nil, invalid
	}
	if report["passed"] != true {
		return cadResult(report), nil
	}
	options, ok := report["candidates"].([]any)
	if !ok || len(options) < 1 || len(options) > 3 || (action == "refine" && len(options) != 1) || (action == "explore" && len(options) != 3) {
		return nil, invalid
	}
	for i, raw := range options {
		item, ok := raw.(M)
		if !ok {
			return nil, invalid
		}
		path := filepath.Join(dir, fmt.Sprint(i))
		step, e := os.ReadFile(path + ".step")
		if e != nil || digest(step) != item["stepHash"] {
			return nil, invalid
		}
		archive, e := os.ReadFile(path + ".zip")
		if e != nil {
			return nil, e
		}
		if e = storeAssembly(item, step, archive); e != nil {
			return nil, e
		}
	}
	pic, e := os.ReadFile(filepath.Join(dir, "Review.png"))
	if e != nil {
		return nil, e
	}
	if _, e = assetCall(M{"blob": base64.StdEncoding.EncodeToString(pic)}); e != nil {
		return nil, e
	}
	report["concept"] = digest(pic)
	if action == "invent" {
		var index int
		if unpack(report["preferred"], &index) != nil || index < 0 || index >= len(options) {
			return nil, invalid
		}
		best := options[index].(M)
		title := arg(args, "title")
		if title == "" {
			title = "Invention " + digest(pic)[:8]
		}
		result, err := modelCall(M{"action": "create", "kind": "solid", "format": "step", "asset": best["stepHash"], "dimensions": best["dimensions"], "title": title})
		if err != nil {
			return nil, err
		}
		saved := result["structuredContent"].(M)
		report["project"] = saved["project"]
		report["revision"] = saved["revision"]
	}
	if action == "refine" {
		report["revisionOf"] = args
	}
	record, e := json.Marshal(report)
	if e != nil {
		return nil, e
	}
	id := digest(record)
	if e = liveWrite(r, "explore-"+id+".json", record); e != nil {
		return nil, e
	}
	report["proposal"] = id
	return designImages(r, cadResult(report), report)
}

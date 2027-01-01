package main

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"math"
	"os"
	"sort"
	"time"
)

// A candidate owns the STEP, print archive and field that were actually tested.
// Nothing reaches the revision store until the search has a feasible winner.
type variant struct {
	value                  float64
	step, archive          []byte
	mechanism, report, row M
	cad                    *cadData
}

func improvementSchema() M {
	str := M{"type": "string"}
	num := M{"type": "number"}
	return M{"action": M{"type": "string", "enum": []string{"search", "apply", "status", "feedback", "history"}}, "project": str, "base": M{"type": "integer", "minimum": 1}, "study": str, "job": str,
		"priority":        M{"type": "string", "enum": []string{"stiffness", "stress", "material", "buckling"}},
		"maxAddedPercent": num, "minGainPercent": num, "maxDeflection": num, "parameter": str, "note": str, "image": str, "deviation": num,
		"values": M{"type": "array", "items": num, "minItems": 1, "maxItems": 5}}
}

type searchJob struct {
	*assemblyTask
	updates chan string
	phase   string
}

var optimization *searchJob

func improvementCall(a M) (M, error) {
	if a["action"] == "feedback" || a["action"] == "history" {
		return printFeedback(a)
	}
	if arg(a, "action") == "status" {
		if len(a) != 2 || optimization == nil || arg(a, "job") != optimization.id {
			return nil, invalid
		}
	} else {
		if optimization != nil {
			return nil, fmt.Errorf("Finish improve with status and job %s", optimization.id)
		}
		if a["action"] != "search" && a["action"] != "apply" {
			return nil, invalid
		}
		j := &searchJob{&assemblyTask{token(), make(chan assemblyAnswer, 1)}, make(chan string, 16), "Checking original study"}
		optimization = j
		go func() { res, e := optimize(a, j.updates); j.done <- assemblyAnswer{res, e} }()
	}
	j := optimization
	timer := time.NewTimer(7 * time.Second)
	defer timer.Stop()
	for {
		select {
		case msg := <-j.updates:
			j.phase = msg
		case out := <-j.done:
			optimization = nil
			return out.result, out.err
		case <-timer.C:
			return cadResult(M{"ready": false, "job": j.id, "progress": j.phase, "next": "Continue improve with action status and job"}), nil
		}
	}
}

type searchOptions struct {
	Action, Project, Study, Priority, Parameter    string
	Base                                           int
	MaxAddedPercent, MinGainPercent, MaxDeflection float64
	Values                                         []float64
}

func numberOf(m M, k string) float64 {
	v, _ := m[k].(float64)
	return v
}

func makeVariant(m model, baseStudy M, opt searchOptions, v *variant) error {
	q := M{}
	if unpack(baseStudy["assumptions"], &q) != nil {
		return invalid
	}
	q["base"] = opt.Base + 1
	if q["case"] == "roof" || q["case"] == "jaw" {
		q["fixed"] = "-X"
		q["loaded"] = "+X"
	}
	var volume, oldVolume float64
	if m.Mechanism != nil {
		result, e := assembleVariant(M{"action": "build", "project": opt.Project, "base": opt.Base}, v)
		if e != nil {
			return e
		}
		if v.mechanism == nil {
			why := "Assembly verification failed"
			if d, ok := result["structuredContent"].(M); ok && arg(d, "reason") != "" {
				why = arg(d, "reason")
			}
			return errors.New(why)
		}
		var parts []M
		if unpack(v.mechanism["components"], &parts) != nil {
			return invalid
		}
		for _, c := range parts {
			if c["name"] == q["component"] {
				volume = numberOf(c, "volume")
				oldVolume = numberOf(q, "volume")
				q["volume"] = volume
				q["center"] = c["center"]
			}
		}
		var oldPlates, newPlates []any
		if unpack(m.Mechanism["plates"], &oldPlates) != nil || unpack(v.mechanism["plates"], &newPlates) != nil || len(newPlates) > len(oldPlates) {
			return errors.New("Would add print plates")
		}
		v.row["plates"] = len(newPlates)
	} else {
		c := &cadData{}
		if unpack(m.CAD, c) != nil {
			return invalid
		}
		c.Parameters[opt.Parameter] = v.value
		eng, e := installed()
		if e != nil {
			return e
		}
		out, step, e := runCAD(eng, "build", c, nil)
		if e != nil {
			return e
		}
		if len(step) == 0 {
			return errors.New("A saved dimension or functional check failed")
		}
		if unpack(out["history"], &c.History) != nil {
			return invalid
		}
		c.Report, _ = out["report"].(M)
		var d dims
		if unpack(c.Report["dimensions"], &d) != nil {
			return invalid
		}
		for k, x := range m.Dimensions {
			if math.Abs(d[k]-x) > .0001 {
				return errors.New("Would change the outside dimensions")
			}
		}
		pr := standard()
		if m.Printer != nil {
			pr = *m.Printer
		}
		fit := pr.fit(envelope(m))
		if fit["fits"] != true {
			return errors.New("No permitted print orientation fits")
		}
		v.row["orientation"] = fit["options"].([]M)[fit["selected"].(int)]["orientation"]
		volume = numberOf(c.Report, "volume")
		oldVolume = numberOf(m.CAD.Report, "volume")
		v.step = step
		v.cad = c
	}
	if volume <= 0 || oldVolume <= 0 {
		return invalid
	}
	added := 100 * (volume/oldVolume - 1)
	v.row["volume"] = volume
	v.row["addedPercent"] = added
	if added > opt.MaxAddedPercent+1e-6 {
		return errors.New("Exceeds added volume limit")
	}
	report, e := solveStudy(q, v.step)
	if e != nil {
		return e
	}
	if report["status"] != "screening" {
		return errors.New("Mesh rejected: " + arg(report, "reason"))
	}
	v.report = report
	v.row["stepHash"] = digest(v.step)
	v.row["warnings"] = report["limits"]
	v.row["relativeChange"] = report["relativeChange"]
	a := baseStudy["fine"].(M)
	b := report["fine"].(M)
	for _, k := range []string{"peak", "p95", "layerTension", "factor", "displacement"} {
		v.row[k] = b[k]
	}
	for _, k := range []string{"fixedCenter", "loadCenter"} {
		var before, after []float64
		if unpack(a[k], &before) != nil || unpack(b[k], &after) != nil || len(before) != 3 || len(after) != 3 {
			return invalid
		}
		for i, x := range before {
			if math.Abs(x-after[i]) > .001 {
				return errors.New("Boundary location changed")
			}
		}
	}
	for _, k := range []string{"fixedArea", "loadArea"} {
		if math.Abs(numberOf(a, k)-numberOf(b, k)) > .001 {
			return errors.New("Support or load area changed")
		}
	}
	if numberOf(b, "peak") > numberOf(q, "allowable") || numberOf(b, "layerTension") > numberOf(q, "layerLimit") {
		return errors.New("Stress or layer threshold exceeded")
	}
	if limits, ok := report["limits"].([]any); ok {
		for _, w := range limits {
			if w == "Large deflection. Linear results may be invalid." {
				return errors.New("Large deflection outside linear screening range")
			}
		}
	}
	if numberOf(b, "displacement") > opt.MaxDeflection {
		return errors.New("Exceeds displacement limit")
	}
	if numberOf(b, "factor") > 0 && numberOf(b, "factor") <= 1 || numberOf(a, "factor") > 0 && (numberOf(b, "factor") <= 1 || numberOf(b, "factor") < numberOf(a, "factor")*.98) {
		return errors.New("Unresolved or worse stability")
	}
	if numberOf(b, "peak") > numberOf(a, "peak")*1.02 || numberOf(b, "displacement") > numberOf(a, "displacement") || numberOf(b, "p95") > numberOf(a, "p95")*1.02 {
		return errors.New("Worse stress or deflection")
	}
	metric := map[string]string{"stiffness": "displacement", "material": "displacement", "stress": "peak", "buckling": "factor"}[opt.Priority]
	gain := func(x, y M) float64 {
		if numberOf(x, metric) <= 0 || numberOf(y, metric) <= 0 {
			return -1
		}
		g := 100 * (1 - numberOf(y, metric)/numberOf(x, metric))
		if metric == "factor" {
			g = -g
		}
		return g
	}
	g := gain(a, b)
	coarse := gain(baseStudy["coarse"].(M), report["coarse"].(M))
	v.row["gainPercent"] = g
	v.row["coarseGainPercent"] = coarse
	if g < opt.MinGainPercent || g <= 0 || coarse <= 0 {
		return errors.New("Gain target missed or improvement not repeated on both meshes")
	}
	if numberOf(b, "layerTension") > numberOf(a, "layerTension")*1.01 {
		v.row["tradeoff"] = "Higher layer tension. Check the layer limit."
	}
	return nil
}

func optimize(a M, updates chan string) (M, error) {
	o := searchOptions{MaxAddedPercent: 10, MinGainPercent: 3, MaxDeflection: 1e6, Priority: "stiffness"}
	if unpack(a, &o) != nil || o.MaxAddedPercent < 0 || o.MaxAddedPercent > 500 || o.MinGainPercent < 0 || o.MaxDeflection <= 0 || !map[string]bool{"material": true, "stress": true, "stiffness": true, "buckling": true}[o.Priority] {
		return nil, invalid
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	m, h, e := latest(r, o.Project)
	if e != nil || m.Revision != o.Base || h != o.Base {
		return nil, stale
	}
	if len(m.Protected) > 0 || m.Split != nil || len(m.Pins) > 0 {
		return nil, errors.New("Existing marks, pins or section plan cannot be guaranteed. Original kept")
	}
	opened, e := analyze(M{"action": "open", "project": m.Project, "base": h, "study": o.Study})
	if e != nil {
		return nil, e
	}
	source := opened["structuredContent"].(M)["structural"].(M)
	before := source["fine"].(M)
	q := source["assumptions"].(M)
	var reprint []string
	var reason string
	var original float64
	if m.Mechanism != nil {
		if o.Parameter != "" || len(o.Values) > 0 {
			return nil, invalid
		}
		spec := m.Mechanism["spec"].(M)
		original = numberOf(spec, "reinforcement")
		if m.Printer != nil {
			pr := m.Printer
			var bed []float64
			if unpack(spec["bed"], &bed) != nil || len(bed) != 3 || bed[0] != pr.X || bed[1] != pr.Y || bed[2] != pr.Z || pr.Shape != "rectangle" || pr.Margin > 5 || pr.Spacing > 5 || pr.Brim+pr.Raft+pr.Support > 0 || len(pr.Exclude) > 0 {
				return nil, errors.New("The saved assembly plates cannot guarantee this printer setup. Original kept")
			}
		}
		switch q["case"] {
		case "jaw":
			o.Parameter = "Jaw web depth"
			o.Values = []float64{2.5, 4.4}
			reprint = []string{"RightJaw", "LeftJaw"}
			reason = "Both mirrored jaws receive the same webs. Pads, screw and bed are unchanged."
		case "roof":
			o.Parameter = "Roof haunch depth"
			o.Values = []float64{1.6, 2.8}
			reprint = []string{"Chassis", "FrontAxle", "RearAxle"}
			reason = "The roof changes. Both captive axles share its indivisible print group."
		default:
			return nil, errors.New("Use the jaw or roof study for a supported assembly")
		}
	} else if m.CAD != nil {
		var exists bool
		original, exists = m.CAD.Parameters[o.Parameter]
		if !exists || len(o.Values) < 1 || len(o.Values) > 5 {
			return nil, errors.New("Select one editable CAD parameter and one to five permitted values")
		}
		reprint = []string{m.Title}
		reason = "The checked solid changes."
	} else {
		return nil, invalid
	}
	if o.MaxAddedPercent == 0 && m.Mechanism != nil {
		return cadResult(M{"saved": false, "reason": "No additive reinforcement can satisfy zero added volume"}), nil
	}
	rows := []M{}
	var best *variant
	seen := map[float64]bool{}
	for i, x := range o.Values {
		if seen[x] || x == original || m.Mechanism != nil && x < original {
			continue
		}
		seen[x] = true
		updates <- fmt.Sprintf("Checking %s %g mm (%d of %d)", o.Parameter, x, i+1, len(o.Values))
		v := &variant{value: x, row: M{"value": x, "feasible": false}}
		rows = append(rows, v.row)
		if e := makeVariant(m, source, o, v); e != nil {
			v.row["reason"] = e.Error()
			continue
		}
		v.row["feasible"] = true
		if best == nil || better(v.row, best.row, o.Priority) {
			best = v
		}
	}
	sort.SliceStable(rows, func(i, j int) bool { return better(rows[i], rows[j], o.Priority) })
	summary := M{"sourceRevision": h, "sourceHash": m.Asset, "sourceStudy": o.Study, "parameter": o.Parameter, "original": original, "priority": o.Priority, "before": before, "candidates": rows, "minGainPercent": o.MinGainPercent, "maxAddedPercent": o.MaxAddedPercent, "maxDeflection": o.MaxDeflection, "strength": "inconclusive"}
	if _, now, err := latest(r, m.Project); err != nil || now != h {
		return nil, stale
	}
	if best == nil {
		return cadResult(M{"saved": false, "improvement": summary, "reason": "No permitted candidate improves both meshes within the limits. Original kept."}), nil
	}
	summary["winner"] = best.row
	summary["reprint"] = reprint
	summary["reason"] = reason
	if o.Action == "search" {
		return cadResult(M{"saved": false, "improvement": summary}), nil
	}
	if best.mechanism != nil {
		e = storeAssembly(best.mechanism, best.step, best.archive)
	} else {
		_, e = assetCall(M{"blob": base64.StdEncoding.EncodeToString(best.step)})
	}
	if e != nil {
		return nil, e
	}
	next := m
	next.Revision++
	next.Asset = digest(best.step)
	if e = persistStudy(r, next, best.report); e != nil {
		return nil, e
	}
	summary["study"] = best.report["id"]
	req := M{"action": "edit", "project": m.Project, "base": h, "dimensions": m.Dimensions}
	if best.mechanism != nil {
		req["dimensions"] = best.mechanism["dimensions"]
	}
	out, e := modelWithCAD(req, best.cad, next.Asset, best.mechanism, summary)
	if e != nil {
		return nil, e
	}
	d := out["structuredContent"].(M)
	d["structural"] = best.report
	d["studioMode"] = "studio"
	d["saved"] = true
	out["content"] = cadResult(M{"project": m.Project, "revision": h + 1, "improvement": summary, "limits": best.report["limits"]})["content"]
	return out, nil
}

func better(a, b M, priority string) bool {
	if a["feasible"] != b["feasible"] {
		return a["feasible"] == true
	}
	if a["feasible"] != true {
		return false
	}
	if priority != "material" && numberOf(a, "gainPercent") != numberOf(b, "gainPercent") {
		return numberOf(a, "gainPercent") > numberOf(b, "gainPercent")
	}
	return numberOf(a, "addedPercent") < numberOf(b, "addedPercent")
}

// Print observations reference the printed revision even after a later rebuild.
func printFeedback(a M) (M, error) {
	var q struct {
		Action, Project, Note, Image string
		Base                         int
		Deviation                    *float64
	}
	if unpack(a, &q) != nil || q.Base < 1 {
		return nil, invalid
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	m, e := loadModel(r, q.Project, q.Base)
	if e != nil {
		return nil, e
	}
	folder := fmt.Sprintf("feedback/%s/%08d", m.Project, m.Revision)
	if q.Action == "feedback" {
		if !titleOK(q.Note) || q.Deviation == nil || math.Abs(*q.Deviation) > 10000 {
			return nil, invalid
		}
		if q.Image != "" {
			blob, err := readAsset(r, q.Image)
			if err != nil || !bytes.HasPrefix(blob, []byte("\x89PNG\r\n\x1a\n")) {
				return nil, invalid
			}
		}
		record := M{"project": m.Project, "revision": m.Revision, "stepHash": m.Asset, "note": q.Note, "deviation": *q.Deviation, "image": q.Image, "created": time.Now().UTC().Format(time.RFC3339Nano)}
		b, err := json.Marshal(record)
		if err != nil {
			return nil, err
		}
		if e = r.MkdirAll(folder, 0700); e != nil {
			return nil, e
		}
		if e = durable(r, folder+"/"+digest(b), b); e != nil {
			return nil, e
		}
		return cadResult(record), nil
	}
	if len(a) != 3 {
		return nil, invalid
	}
	records := []M{}
	entries, e := fs.ReadDir(r.FS(), folder)
	if e != nil && !os.IsNotExist(e) {
		return nil, e
	}
	for _, entry := range entries {
		b, err := readBounded(r, folder+"/"+entry.Name())
		var row M
		if err != nil || digest(b) != entry.Name() || json.Unmarshal(b, &row) != nil || row["revision"] != float64(m.Revision) || row["project"] != m.Project || row["stepHash"] != m.Asset {
			return nil, invalid
		}
		records = append(records, row)
	}
	sort.Slice(records, func(i, j int) bool { return arg(records[i], "created") > arg(records[j], "created") })
	return cadResult(M{"records": records}), nil
}

package main

import (
	"bytes"
	_ "embed"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"time"
)

//go:embed bundle.gen.js
var editorJS string

//go:embed design.html
var editorHTML string

type dims map[string]float64
type reference struct {
	Image   string   `json:"image"`
	Caption string   `json:"caption"`
	Field   string   `json:"field,omitempty"`
	Value   *float64 `json:"value,omitempty"`
}
type annotation struct {
	Part   string    `json:"part"`
	Point  []float64 `json:"point"`
	Normal []float64 `json:"normal"`
	Radius float64   `json:"radiusMm"`
	Text   string    `json:"text"`
}
type model struct {
	Improvement M            `json:"improvement,omitempty"`
	Mechanism   M            `json:"mechanism,omitempty"`
	Pins        []annotation `json:"pins,omitempty"`

	CAD         *cadData        `json:"cad,omitempty"`
	Split       *recipe         `json:"split,omitempty"`
	Printer     *setup          `json:"printer,omitempty"`
	Invalidated bool            `json:"invalidated,omitempty"`
	Project     string          `json:"project"`
	Title       string          `json:"title"`
	Revision    int             `json:"revision"`
	Source      int             `json:"source"`
	Kind        string          `json:"kind"`
	Dimensions  dims            `json:"dimensions"`
	Protected   []string        `json:"protected"`
	Commands    map[string]dims `json:"commands"`
	Views       []reference     `json:"views"`
	Asset       string          `json:"asset,omitempty"`
	Format      string          `json:"format,omitempty"`
	Outline     [][2]float64    `json:"outline,omitempty"`
}

var defaults = map[string]dims{
	"camera":  {"width": 60, "depth": 35, "height": 46, "wall": 4, "clearance": 0.5, "hole": 6, "pivot": 24},
	"panel":   {"width": 600, "depth": 400, "height": 8, "inset": 20, "hole": 8},
	"box":     {"width": 80, "depth": 40, "height": 12},
	"profile": {"width": 80, "depth": 40, "height": 5},
}
var assetID = regexp.MustCompile("^[0-9a-f]{64}$")
var selection = regexp.MustCompile(`^(edge-(left|right|front|back)|hole-[1-4]|face-[0-9]{1,6}-[0-9]{1,7})$`)

func designSchema() M {
	fields := M{}
	for _, k := range []string{"width", "depth", "height", "hole", "wall", "pivot", "clearance", "inset"} {
		fields[k] = M{"type": "number", "minimum": 0, "maximum": 10000}
	}
	str := M{"type": "string"}
	vec := M{"type": "array", "items": M{"type": "number"}, "minItems": 3, "maxItems": 3}
	return M{"pins": M{"type": "array", "maxItems": 64, "items": M{"type": "object", "properties": M{"point": vec, "normal": vec, "text": str, "part": str, "radiusMm": M{"type": "number"}}, "required": []string{"part", "point", "normal", "radiusMm", "text"}, "additionalProperties": false}}, "action": M{"type": "string", "enum": []string{"create", "open", "edit", "preview", "restore", "list", "setups", "fit", "recognise"}},
		"kind":  M{"type": "string", "enum": []string{"camera", "panel", "box", "profile", "solid", "mesh", "drawing", "surface"}},
		"split": splitSchema(), "printer": setupSchema(), "setupId": str, "sizes": M{"type": "array", "items": M{"type": "array", "items": M{"type": "number"}, "minItems": 3, "maxItems": 3}},
		"parameter": str, "title": str, "project": str, "view": M{"type": "integer", "minimum": 1}, "measurement": M{"type": "number"}, "base": M{"type": "integer"}, "revision": M{"type": "integer"},
		"dimensions": M{"type": "object", "properties": fields, "additionalProperties": false},
		"protected":  M{"type": "array", "items": str}, "remember": str, "apply": str,
		"asset": str, "format": str, "outline": M{"type": "array", "items": M{"type": "array", "items": M{"type": "number"}, "minItems": 2, "maxItems": 2}},
		"views": M{"type": "array", "items": M{"type": "object", "properties": M{"image": str, "caption": str, "field": str, "value": M{"type": "number"}}, "required": []string{"image", "caption"}, "additionalProperties": false}}}
}

var invalid = errors.New("Invalid design request. Check the dimensions, file, feature IDs and revision.")

func unpack(x any, v any) error {
	b, e := json.Marshal(x)
	if e != nil {
		return e
	}
	d := json.NewDecoder(bytes.NewReader(b))
	d.DisallowUnknownFields()
	return d.Decode(v)
}
func (m model) validate(r *os.Root) error {
	if len(m.Pins) > 64 {
		return invalid
	}
	for _, p := range m.Pins {
		if len(p.Point) != 3 || len(p.Normal) != 3 || len(p.Part) > 10 || !strings.HasPrefix(p.Part, "P") || strings.Trim(p.Part[1:], "0123456789") != "" || len(p.Part) < 2 || len(p.Text) > 3200 || strings.TrimSpace(p.Text) == "" || p.Radius < 0 || p.Radius > 10000 {
			return invalid
		}
		for i, x := range p.Point {
			if x < -1000000 || x > 1000000 || p.Normal[i] < -1 || p.Normal[i] > 1 {
				return invalid
			}
		}
	}
	if m.Mechanism != nil {
		var d dims
		if m.CAD != nil || m.Kind != "solid" || m.Format != "step" || m.Mechanism["stepHash"] != m.Asset || m.Mechanism["passed"] != true || unpack(m.Mechanism["dimensions"], &d) != nil || len(d) != 3 {
			return invalid
		}
		for k, v := range d {
			if m.Dimensions[k] != v {
				return errors.New("Rebuild the assembly instead of scaling a checked mechanism")
			}
		}
	}
	if m.CAD != nil {
		var actual dims
		if m.Kind != "solid" || m.Format != "step" || unpack(m.CAD.Report["dimensions"], &actual) != nil || len(actual) != 3 {
			return invalid
		}
		for k, v := range actual {
			if m.Dimensions[k] != v {
				return errors.New("Edit CAD parameters and rebuild instead of scaling a checked part")
			}
		}
	}
	if m.Split != nil && m.Split.validate(envelope(m)) != nil {
		return invalid
	}
	if m.Printer != nil && m.Printer.validate() != nil {
		return invalid
	}
	if !identifier.MatchString(m.Project) || !titleOK(m.Title) || m.Revision < 1 || m.Revision > 99999999 || len(m.Views) > 20 || len(m.Protected) > 256 || len(m.Commands) > 50 {
		return invalid
	}
	keys := defaults[m.Kind]
	if keys == nil {
		ok := map[string]string{"mesh": " stl obj 3mf ", "surface": " step stp ", "solid": " step stp ", "drawing": " svg dxf "}[m.Kind]
		if m.Format == "" || strings.Contains(m.Format, " ") || !strings.Contains(ok, " "+m.Format+" ") || !assetID.MatchString(m.Asset) {
			return invalid
		}
		if _, e := readAsset(r, m.Asset); e != nil {
			return e
		}
		keys = defaults["box"]
	} else if m.Asset != "" || m.Format != "" {
		return invalid
	}
	if m.Kind == "profile" {
		if len(m.Outline) < 3 || len(m.Outline) > 512 {
			return invalid
		}
		var area float64
		for i, p := range m.Outline {
			if p[0] < -10000 || p[0] > 10000 || p[1] < -10000 || p[1] > 10000 {
				return invalid
			}
			q := m.Outline[(i+1)%len(m.Outline)]
			area += p[0]*q[1] - p[1]*q[0]
		}
		if area == 0 {
			return invalid
		}
	} else if len(m.Outline) > 0 {
		return invalid
	}
	for _, v := range m.Views {
		if v.Field != "" {
			if _, ok := keys[v.Field]; !ok {
				return invalid
			}
		}
		if v.Value != nil && (v.Field == "" || *v.Value < 0 || *v.Value > 10000) {
			return invalid
		}
		if !titleOK(v.Caption) || !assetID.MatchString(v.Image) {
			return invalid
		}
		b, e := readAsset(r, v.Image)
		if e != nil || !bytes.HasPrefix(b, []byte("\x89PNG\r\n\x1a\n")) {
			return invalid
		}
	}
	for _, p := range m.Protected {
		if !selection.MatchString(p) || !strings.HasPrefix(p, "face-") && m.Kind != "panel" {
			return invalid
		}
	}
	check := func(d dims) error {
		if len(d) != len(keys) {
			return invalid
		}
		for k := range keys {
			v, ok := d[k]
			if !ok || v > 10000 || v < 0 || (v < 0.01 && k != "clearance") {
				return fmt.Errorf("Check %s in mm", k)
			}
		}
		w, y, z, h := d["width"], d["depth"], d["height"], d["hole"]
		if m.Kind == "panel" && (d["inset"] <= h/2 || 2*d["inset"]+h >= min(w, y)) {
			return errors.New("Move the holes clear of the edges and one another")
		}
		if m.Kind == "camera" && (h >= min(y, w) || d["pivot"] <= h/2 || d["pivot"]+h/2 >= z || w+2*(d["wall"]+d["clearance"]) > 10000) {
			return errors.New("The mounting or pivot holes would break through an edge. Check the dimensions.")
		}
		return nil
	}
	for name, d := range m.Commands {
		if !titleOK(name) || check(d) != nil {
			return invalid
		}
	}
	return check(m.Dimensions)
}
func designRoot() (*os.Root, error) {
	r, e := store()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	if e = r.MkdirAll("Designs/assets", 0700); e != nil {
		return nil, e
	}
	return r.OpenRoot("Designs")
}

const maxFile = 8 << 20

func readAsset(r *os.Root, id string) ([]byte, error) {
	if !assetID.MatchString(id) {
		return nil, invalid
	}
	f, e := r.Open("assets/" + id)
	if e != nil {
		return nil, errors.New("Missing local source")
	}
	defer f.Close()
	b, e := io.ReadAll(io.LimitReader(f, maxFile+1))
	if e != nil || len(b) > maxFile || digest(b) != id {
		return nil, errors.New("Damaged local source")
	}
	return b, nil
}
func durable(r *os.Root, path string, b []byte) error {
	f, e := r.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if e != nil {
		return e
	}
	if _, e = f.Write(b); e == nil {
		e = f.Sync()
	}
	c := f.Close()
	if e != nil {
		return e
	}
	return c
}

// Binary transfers are restricted to the panel. Never include bytes in chat context.
func assetCall(a M) (M, error) {
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	if _, ok := a["plan"]; ok {
		return plateJob(r, a)
	}
	id := arg(a, "asset")
	meta := M{}
	if s := arg(a, "blob"); s != "" {
		b, e := base64.StdEncoding.DecodeString(s)
		if e != nil || len(b) > maxFile || len(b) == 0 {
			return nil, invalid
		}
		id = digest(b)
		path := "assets/" + id
		if _, e = readAsset(r, id); e != nil {
			tmp := "assets/.new-" + token()
			defer r.Remove(tmp)
			if e = durable(r, tmp, b); e != nil {
				return nil, e
			}
			if e = r.Rename(tmp, path); e != nil {
				return nil, e
			}
		}
	} else {
		var b []byte
		if id == "step-reader" || id == "split-reader" {
			file := "occt.wasm.gz"
			if id == "split-reader" {
				file = "sections.wasm.gz"
			}
			b, e = readWasm(file)
		} else {
			b, e = readAsset(r, id)
		}
		if e != nil {
			return nil, e
		}
		var start int
		if v, ok := a["offset"]; ok && unpack(v, &start) != nil {
			return nil, invalid
		}
		if start < 0 || start >= len(b) {
			return nil, invalid
		}
		meta["blob"] = base64.StdEncoding.EncodeToString(b[start:min(start+196608, len(b))])
		meta["size"] = len(b)
	}
	meta["asset"] = id
	return M{"content": []M{{"type": "text", "text": "Local file transfer"}}, "_meta": meta}, nil
}
func loadModel(r *os.Root, id string, n int) (model, error) {
	var m model
	if !identifier.MatchString(id) || n < 1 {
		return m, invalid
	}
	b, e := readBounded(r, filepath.Join(revisionDir(id, n), "model.json"))
	if e != nil || len(b) < 65 || digest(b[64:]) != string(b[:64]) || json.Unmarshal(b[64:], &m) != nil || m.Project != id || m.Revision != n {
		return m, errors.New("Design revision missing or damaged")
	}
	return m, m.validate(r)
}
func latest(r *os.Root, id string) (model, int, error) {
	ns, e := entries(r, id)
	if e == nil {
		for _, n := range ns {
			if m, e := loadModel(r, id, n); e == nil {
				return m, ns[0], nil
			}
		}
	}
	return model{}, 0, errors.New("No intact design found")
}
func modelCall(a M) (M, error) { return modelWithCAD(a, nil, "", nil) }
func modelWithCAD(a M, cad *cadData, asset string, mechanism M, improvements ...M) (M, error) {
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	var q struct {
		Pins                                                         []annotation
		Split                                                        M
		Printer                                                      M
		SetupId                                                      string
		Sizes                                                        [][]float64
		Action, Kind, Title, Project, Remember, Apply, Asset, Format string
		View                                                         int
		Measurement                                                  *float64
		Base, Revision                                               int
		Dimensions                                                   dims
		Protected                                                    []string
		Views                                                        []reference
		Outline                                                      [][2]float64
	}
	if unpack(a, &q) != nil {
		return nil, invalid
	}
	if q.Action == "setups" {
		return setups(r, q.Title, q.Printer)
	}
	if q.Action == "fit" {
		s := standard()
		if e := s.patch(q.Printer); e != nil {
			return nil, e
		}
		rows := []M{}
		for _, size := range q.Sizes {
			if len(size) != 3 || min(size[0], size[1], size[2]) <= 0 {
				return nil, invalid
			}
			rows = append(rows, s.fit(size))
		}
		return M{"structuredContent": M{"fits": rows}, "content": []M{{"type": "text", "text": "Envelope checks complete"}}}, nil
	}
	if q.Action == "list" {
		files, e := os.ReadDir(r.Name())
		if e != nil {
			return nil, e
		}
		rows := []M{}
		for _, f := range files {
			if !identifier.MatchString(f.Name()) {
				continue
			}
			if m, head, e := latest(r, f.Name()); e == nil {
				var stamp int64
				for _, path := range []string{filepath.Join(revisionDir(m.Project, m.Revision), "model.json"), filepath.Join(m.Project, "last-view")} {
					if stat, err := r.Stat(path); err == nil {
						stamp = max(stamp, stat.ModTime().UnixMilli())
					}
				}
				rows = append(rows, M{"project": m.Project, "title": m.Title, "revision": m.Revision, "base": head, "kind": m.Kind, "recent": stamp})
			}
		}
		sort.SliceStable(rows, func(i, j int) bool { return rows[i]["recent"].(int64) > rows[j]["recent"].(int64) })
		return M{"structuredContent": M{"designs": rows}, "content": []M{{"type": "text", "text": fmt.Sprintf("%d local designs", len(rows))}}}, nil
	}
	var m model
	head := 0
	if q.Action == "create" {
		if q.Project != "" || q.Base != 0 || q.Revision != 0 {
			return nil, invalid
		}
		if q.Title == "" {
			q.Title = q.Kind
		}
		m = model{Project: token(), Kind: q.Kind, Dimensions: dims{}, Commands: map[string]dims{}, Views: []reference{}, Protected: []string{}, Asset: q.Asset, Format: q.Format, Outline: q.Outline}
		for k, v := range defaults[q.Kind] {
			m.Dimensions[k] = v
		}
	} else {
		if q.Action != "open" && q.Action != "edit" && q.Action != "preview" && q.Action != "restore" || q.Kind != "" || q.Asset != "" || q.Format != "" || q.Outline != nil {
			return nil, invalid
		}
		m, head, e = latest(r, q.Project)
		if e != nil {
			return nil, e
		}
		if q.Action != "open" && q.Base != head {
			return nil, stale
		}
		if q.Action == "restore" && q.Revision == 0 || q.Action == "edit" && q.Revision != 0 {
			return nil, invalid
		}
		if q.Revision != 0 {
			m, e = loadModel(r, q.Project, q.Revision)
			if e != nil {
				return nil, e
			}
		}
	}
	if q.Action != "open" {
		if q.Action != "restore" {
			m.Improvement = nil
		}
		if len(improvements) == 1 {
			m.Improvement = improvements[0]
		}
		oldDims, _ := json.Marshal(m.Dimensions)
		original, _ := json.Marshal([]any{m.Dimensions, m.Protected})
		if mechanism != nil && m.Asset == asset && mechanism["outside"] != nil && len(a) == 3 && q.Action == "edit" {
			m.Mechanism = mechanism
		} else if mechanism != nil {
			m.Asset = asset
			m.Mechanism = mechanism
			m.Split = nil
			m.Pins = nil
			m.Invalidated = m.Revision > 0
			var bed []float64
			spec := mechanism["spec"].(M)
			if unpack(spec["bed"], &bed) != nil || len(bed) != 3 {
				return nil, invalid
			}
			s := standard()
			s.X, s.Y, s.Z = bed[0], bed[1], bed[2]
			if profile, ok := mechanism["connectorProfile"].(M); ok {
				s.Material = arg(profile, "material")
				if unpack(profile["nozzle"], &s.Nozzle) != nil || s.validate() != nil {
					return nil, invalid
				}
			}
			if (len(improvements) == 0 && spec["process"] == nil) || m.Printer == nil {
				m.Printer = &s
			}
		}
		if cad != nil {
			if m.Revision > 0 {
				m.Invalidated = true
				m.Split = nil
			}
			m.Asset = asset
			m.CAD = cad
		}
		if q.Title != "" {
			m.Title = q.Title
		}
		if q.Apply != "" {
			d, ok := m.Commands[q.Apply]
			if !ok {
				return nil, invalid
			}
			m.Dimensions = dims{}
			for k, v := range d {
				m.Dimensions[k] = v
			}
		}
		for k, v := range q.Dimensions {
			m.Dimensions[k] = v
		}
		if q.Remember != "" {
			m.Commands[q.Remember] = m.Dimensions
		}
		if q.Protected != nil {
			m.Protected = q.Protected
		}
		if q.Views != nil {
			m.Views = q.Views
		}
		if q.View != 0 || q.Measurement != nil {
			if q.Action != "edit" || q.View < 1 || q.View > len(m.Views) || q.Measurement == nil {
				return nil, invalid
			}
			ref := &m.Views[q.View-1]
			if ref.Field == "" {
				return nil, invalid
			}
			ref.Value = q.Measurement
			m.Dimensions[ref.Field] = *q.Measurement
		}
		if q.Printer != nil || q.SetupId != "" {
			s := standard()
			if m.Printer != nil {
				s = *m.Printer
			}
			before := m.studyKey(s)
			if q.SetupId != "" {
				s, e = setupFile(r, q.SetupId)
				if e != nil {
					return nil, e
				}
			}
			if e = s.patch(q.Printer); e != nil {
				return nil, e
			}
			if m.Revision > 0 && before != m.studyKey(s) {
				m.Invalidated = true
			}
			m.Printer = &s
		}
		newDims, _ := json.Marshal(m.Dimensions)
		if cad != nil || !bytes.Equal(oldDims, newDims) {
			m.Pins = nil
		}
		if q.Pins != nil {
			if q.Action != "edit" || !bytes.Equal(oldDims, newDims) {
				return nil, invalid
			}
			m.Pins = q.Pins
		}
		after, _ := json.Marshal([]any{m.Dimensions, m.Protected})
		if e = m.setSplit(q.Split, !bytes.Equal(original, after)); e != nil {
			return nil, e
		}
		m.Source = m.Revision
		m.Revision = head + 1
		if e = m.validate(r); e != nil {
			return nil, e
		}
		if q.Action == "preview" {
			data := M{}
			m.printReport(data)
			return M{"structuredContent": data, "content": []M{{"type": "text", "text": "Dimensions valid"}}}, nil
		}
		b, e := json.Marshal(m)
		if e != nil || len(b) > 130000 {
			return nil, invalid
		}
		if e = liveSeal(); e != nil {
			return nil, e
		}
		if head == 0 {
			if e = r.Mkdir(m.Project, 0700); e != nil {
				return nil, e
			}
		}
		stage := m.Project + "/.pending-" + token()
		if e = r.Mkdir(stage, 0700); e != nil {
			return nil, e
		}
		defer r.RemoveAll(stage)
		if e = durable(r, stage+"/model.json", append([]byte(digest(b)), b...)); e != nil {
			return nil, e
		}
		if e = r.Rename(stage, revisionDir(m.Project, m.Revision)); e != nil {
			return nil, stale
		}
		head = m.Revision
	}
	var data M
	unpack(m, &data)
	data["base"] = head
	m.printReport(data)
	return M{"structuredContent": data, "content": []M{{"type": "text", "text": fmt.Sprintf("%s · %s · R%d · %v mm · project %s", m.Title, m.Kind, m.Revision, m.Dimensions, m.Project)}}}, nil
}

// Desktop can route panel and model calls through different local processes.
// A random panel token, supplied in this conversation's context, addresses
// one short-lived inbox. Never broadcast the last result to every open tab.
func workspaceEvent(name string, a M) (M, error) {
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	now := time.Now()
	id := arg(a, "workspace")
	op := arg(a, "action")
	if name == "present_design" {
		op = "present"
	} else if op == "present" {
		return nil, invalid
	}
	if op == "connect" {
		entries, _ := os.ReadDir(r.Name())
		for _, f := range entries {
			if strings.HasPrefix(f.Name(), "panel-") && identifier.MatchString(strings.TrimPrefix(f.Name(), "panel-")) {
				if st, err := f.Info(); err == nil && now.Sub(st.ModTime()) > time.Minute {
					r.Remove(f.Name())
					r.Remove("feed-" + strings.TrimPrefix(f.Name(), "panel-"))
					r.Remove("next-" + strings.TrimPrefix(f.Name(), "panel-"))
				}
			}
		}
		id = token()
		if e = durable(r, "panel-"+id, []byte("active")); e != nil {
			return nil, e
		}
		return cadResult(M{"workspace": id}), nil
	}
	if op == "seen" {
		project := arg(a, "project")
		if !identifier.MatchString(project) {
			return nil, invalid
		}
		if _, _, e = latest(r, project); e != nil {
			return nil, e
		}
		// Recency metadata is independent of every immutable revision.
		tmp := project + "/" + token()
		if e = durable(r, tmp, []byte("view")); e != nil {
			return nil, e
		}
		if e = r.Rename(tmp, project+"/last-view"); e != nil {
			r.Remove(tmp)
			return nil, e
		}
		return cadResult(M{"ok": true}), nil
	}
	if !identifier.MatchString(id) {
		return nil, invalid
	}
	panel, next := "panel-"+id, "next-"+id
	switch op {
	case "present":
		st, err := r.Stat(panel)
		if err != nil || now.Sub(st.ModTime()) > time.Minute {
			return cadResult(M{"queued": false}), nil
		}
		q := M{"action": "open", "project": a["project"]}
		if rev, ok := a["revision"]; ok {
			q["revision"] = rev
		}
		mode := arg(a, "mode")
		if mode == "" {
			mode = "studio"
		}
		if mode != "studio" && mode != "timeline" && mode != "design" {
			return nil, invalid
		}
		result, e := modelCall(q)
		if e != nil {
			return nil, e
		}
		q["revision"] = result["structuredContent"].(M)["revision"]
		if a["study"] != nil {
			if mode != "studio" {
				return nil, invalid
			}
			if _, e = analyze(M{"action": "open", "project": q["project"], "base": q["revision"], "study": a["study"]}); e != nil {
				return nil, e
			}
		}
		b, _ := json.Marshal(M{"request": q, "mode": mode, "study": a["study"]})
		tmp := "pending-" + token()
		defer r.Remove(tmp)
		if e = durable(r, tmp, b); e != nil {
			return nil, e
		}
		if e = r.Rename(tmp, next); e != nil {
			return nil, e
		}
		return cadResult(M{"queued": true}), nil
	case "frame":
		return liveFrame(r, id, a)
	case "close":
		r.Remove("feed-" + id)
		r.Remove(panel)
		r.Remove(next)
	case "receive":
		st, err := r.Stat(panel)
		if err != nil || now.Sub(st.ModTime()) > time.Minute {
			r.Remove(next)
			return cadResult(M{"expired": true}), nil
		}
		if now.Sub(st.ModTime()) > 15*time.Second {
			if e = r.Chtimes(panel, now, now); e != nil {
				return nil, e
			}
		}
		if _, err = r.Stat(next); err == nil {
			tmp := "receive-" + token()
			if e = r.Rename(next, tmp); e != nil {
				return nil, e
			}
			defer r.Remove(tmp)
			data, e := readBounded(r, tmp)
			var msg M
			if e != nil || json.Unmarshal(data, &msg) != nil {
				return nil, invalid
			}
			return cadResult(msg), nil
		}
		if b, err := readBounded(r, "feed-"+id); err == nil {
			if string(b) == arg(a, "received") {
				return cadResult(M{"ok": true}), nil
			}
			if d, err := liveRoot(r, string(b)); err == nil {
				defer d.Close()
				return liveSnapshot(d, false)
			}
		}
	default:
		return nil, invalid
	}
	return cadResult(M{"ok": true}), nil
}

package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"sort"
	"strings"
)

type setup struct {
	Shape       string            `json:"shape"`
	X           float64           `json:"x"`
	Y           float64           `json:"y"`
	Z           float64           `json:"z"`
	Margin      float64           `json:"margin"`
	Nozzle      float64           `json:"nozzle"`
	Spacing     float64           `json:"spacing"`
	Brim        float64           `json:"brim"`
	Support     float64           `json:"support"`
	Raft        float64           `json:"raft"`
	Orientation string            `json:"orientation"`
	Exclude     [][]float64       `json:"exclude"`
	Material    string            `json:"material"`
	Grade       string            `json:"grade"`
	Density     *float64          `json:"density"`
	Shrink      *float64          `json:"shrink"`
	BridgeLimit *float64          `json:"bridgeLimit"`
	Overhang    *float64          `json:"overhang"`
	Pieces      map[string]string `json:"pieces"`
}

func standard() setup {
	return setup{Shape: "rectangle", X: 220, Y: 220, Z: 250, Margin: 5, Nozzle: .4, Spacing: 5, Orientation: "fixed", Material: "Unknown", Pieces: map[string]string{}, Exclude: [][]float64{}}
}
func setupSchema() M {
	fields := M{}
	for _, k := range strings.Fields("x y z margin nozzle spacing brim support raft") {
		fields[k] = M{"type": "number", "minimum": 0}
	}
	for _, k := range strings.Fields("density shrink overhang bridgeLimit") {
		fields[k] = M{"type": []string{"number", "null"}}
	}
	for _, k := range strings.Fields("material grade") {
		fields[k] = M{"type": "string"}
	}
	fields["pieces"] = M{"type": "object", "additionalProperties": M{"type": "string"}}
	fields["exclude"] = M{"type": "array", "items": M{"type": "array", "items": M{"type": "number"}, "minItems": 4, "maxItems": 4}}
	fields["shape"] = M{"type": "string", "enum": []string{"circle", "rectangle"}}
	fields["orientation"] = M{"type": "string", "enum": []string{"fixed", "flat", "any"}}
	return M{"type": "object", "properties": fields, "additionalProperties": false}
}
func (s setup) validate() error {
	bad := errors.New("Check usable bed dimensions, margins, exclusions, nozzle and material properties")
	if s.Shape != "circle" && s.Shape != "rectangle" || s.Orientation != "fixed" && s.Orientation != "flat" && s.Orientation != "any" {
		return bad
	}
	if s.X <= 2*s.Margin || s.Y <= 2*s.Margin || s.Z <= 0 || s.Nozzle <= 0 || s.Nozzle > 10 || len(s.Exclude) > 32 {
		return bad
	}
	for _, v := range []float64{s.X, s.Y, s.Z, s.Margin, s.Spacing, s.Brim, s.Support, s.Raft} {
		if v < 0 || v > 100000 {
			return bad
		}
	}
	for _, b := range s.Exclude {
		if len(b) != 4 || b[0] < 0 || b[1] < 0 || b[2] <= 0 || b[3] <= 0 || b[0]+b[2] > s.X || b[1]+b[3] > s.Y {
			return bad
		}
	}
	if s.BridgeLimit != nil && (*s.BridgeLimit < 3 || *s.BridgeLimit > 80) {
		return bad
	}
	if !titleOK(s.Material) || s.Grade != "" && !titleOK(s.Grade) || s.Density != nil && (*s.Density <= 0 || *s.Density > 100) || s.Shrink != nil && (*s.Shrink < 0 || *s.Shrink >= 100) || s.Overhang != nil && (*s.Overhang < 0 || *s.Overhang > 90) {
		return bad
	}
	for key, label := range s.Pieces {
		if !titleOK(key) || !titleOK(label) {
			return bad
		}
	}
	return nil
}
func (s *setup) patch(p M) error {
	old, grade := s.Material, s.Grade
	// A material change must not inherit another grade's measurements.
	if v, ok := p["material"]; ok && v != old || p["grade"] != nil && p["grade"] != grade {
		s.Density = nil
		s.Shrink = nil
		s.Overhang = nil
		s.BridgeLimit = nil
		if p["grade"] == nil {
			s.Grade = ""
		}
	}
	if _, ok := p["pieces"]; ok {
		s.Pieces = map[string]string{}
	}
	if unpack(p, s) != nil {
		return invalid
	}
	if s.Shape == "circle" {
		s.Y = s.X
	}
	return s.validate()
}
func setupFile(r *os.Root, id string) (setup, error) {
	var s setup
	if !identifier.MatchString(id) {
		return s, invalid
	}
	b, e := readBounded(r, "setups/"+id)
	if e != nil {
		return s, invalid
	}
	var v struct {
		Label string
		Setup setup
	}
	if json.Unmarshal(b, &v) != nil || v.Setup.validate() != nil {
		return s, invalid
	}
	return v.Setup, nil
}
func setups(r *os.Root, label string, p M) (M, error) {
	if e := r.MkdirAll("setups", 0700); e != nil {
		return nil, e
	}
	id := ""
	if p != nil {
		s := standard()
		if !titleOK(label) || s.patch(p) != nil {
			return nil, invalid
		}
		id = token()
		b, _ := json.Marshal(M{"label": label, "setup": s})
		if len(b) > 100000 {
			return nil, invalid
		}
		temp := "setups/.pending-" + id
		defer r.Remove(temp)
		if e := durable(r, temp, b); e != nil {
			return nil, e
		}
		if e := r.Rename(temp, "setups/"+id); e != nil {
			return nil, e
		}
	}
	f, e := r.Open("setups")
	if e != nil {
		return nil, e
	}
	defer f.Close()
	names, e := f.Readdirnames(-1)
	if e != nil {
		return nil, e
	}
	sort.Strings(names)
	rows := []M{}
	for _, key := range names {
		if !identifier.MatchString(key) {
			continue
		}
		b, e := readBounded(r, "setups/"+key)
		var row M
		if e == nil && json.Unmarshal(b, &row) == nil && row != nil {
			row["id"] = key
			rows = append(rows, row)
		}
	}
	return M{"structuredContent": M{"setups": rows, "saved": id}, "content": []M{{"type": "text", "text": fmt.Sprintf("%d local printer setups", len(rows))}}}, nil
}
func envelope(m model) []float64 {
	d := m.Dimensions
	w, y, z := d["width"], d["depth"], d["height"]
	if m.Kind == "camera" {
		w += 2 * (d["wall"] + d["clearance"])
		z += d["wall"]
	}
	return []float64{w, y, z}
}
func (s setup) placement(w, h float64) ([]float64, string) {
	xs, ys := []float64{(s.X - w) / 2}, []float64{(s.Y - h) / 2}
	for _, b := range s.Exclude {
		xs = append(xs, b[0]-w, b[0]+b[2])
		ys = append(ys, b[1]-h, b[1]+b[3])
	}
	for _, x := range xs {
		for _, y := range ys {
			if x < s.Margin-1e-7 || x+w > s.X-s.Margin+1e-7 || y < s.Margin-1e-7 || y+h > s.Y-s.Margin+1e-7 {
				continue
			}
			if s.Shape == "circle" && math.Hypot(math.Abs(x+w/2-s.X/2)+w/2, math.Abs(y+h/2-s.Y/2)+h/2) > s.X/2-s.Margin+1e-7 {
				continue
			}
			ok := true
			for _, b := range s.Exclude {
				if x < b[0]+b[2]-1e-7 && x+w > b[0]+1e-7 && y < b[1]+b[3]-1e-7 && y+h > b[1]+1e-7 {
					ok = false
					break
				}
			}
			if ok {
				return []float64{x, y}, ""
			}
		}
	}
	return nil, "Excluded regions block the footprint"
}
func (s setup) fit(size []float64) M {
	orders := []string{"XYZ", "YXZ", "XZY", "ZXY", "YZX", "ZYX"}
	if s.Orientation == "fixed" {
		orders = orders[:1]
	} else if s.Orientation == "flat" {
		orders = orders[:2]
	}
	limit := []float64{s.X - 2*s.Margin, s.Y - 2*s.Margin, s.Z}
	all := []M{}
	best := -1
	for i, o := range orders {
		a := []float64{0, 0, 0}
		for k, v := range o {
			a[k] = size[v-'X']
			if k < 2 {
				a[k] += 2 * (s.Brim + s.Support)
			} else {
				a[k] += s.Raft
			}
		}
		reasons := []string{}
		for k, v := range a {
			if excess := v - limit[k]; excess > 1e-7 {
				reasons = append(reasons, fmt.Sprintf("%c exceeds by %.5g mm", "XYZ"[k], excess))
			}
		}
		if s.Shape == "circle" && math.Hypot(a[0], a[1]) > limit[0]+1e-7 {
			reasons = append(reasons, fmt.Sprintf("Corner outside circle by %.5g mm", (math.Hypot(a[0], a[1])-limit[0])/2))
		}
		var pos []float64
		if len(reasons) == 0 {
			var reason string
			pos, reason = s.placement(a[0], a[1])
			if reason != "" {
				reasons = append(reasons, reason)
			}
		}
		if len(reasons) == 0 && best < 0 {
			best = i
		}
		all = append(all, M{"orientation": o, "required": a, "origin": pos, "reasons": reasons})
	}
	return M{"fits": best >= 0, "selected": best, "options": all, "usable": limit, "size": size}
}
func (m model) printReport(data M) {
	s := standard()
	if m.Printer != nil {
		s = *m.Printer
	}
	data["printer"] = s
	data["fit"] = s.fit(envelope(m))
	data["studyKey"] = m.studyKey(s)
	if m.Invalidated {
		data["materialStudies"] = "Outdated. Recalculate for the current material."
	} else {
		data["materialStudies"] = "No current material study"
	}
}
func (m model) studyKey(s setup) string {
	b, _ := json.Marshal([]any{m.Project, m.Dimensions, m.Asset, m.Outline, m.Protected, m.Split, s})
	return digest(b)
}

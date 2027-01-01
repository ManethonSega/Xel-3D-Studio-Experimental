package main

import (
	"errors"
	"strings"
)

type plane struct {
	Axis   string  `json:"axis"`
	At     float64 `json:"at"`
	Name   string  `json:"name"`
	Locked bool    `json:"locked"`
}
type reserve struct {
	Kind   string    `json:"kind"`
	Bounds []float64 `json:"bounds"`
}
type recipe struct {
	Mode    string    `json:"mode"`
	Grid    []int     `json:"grid"`
	Target  int       `json:"target"`
	Cuts    []plane   `json:"cuts"`
	Regions []reserve `json:"regions"`
	Style   string    `json:"style"`
	Seam    string    `json:"seam"`
	Length  float64   `json:"length"`
	Width   float64   `json:"width"`
	Gap     float64   `json:"gap"`
	Wall    float64   `json:"wall"`
	Reverse bool      `json:"reverse"`
	Late    bool      `json:"late"`
}

func splitSchema() M {
	str := M{"type": "string"}
	number := M{"type": "number"}
	flag := M{"type": "boolean"}
	return M{"type": "object", "additionalProperties": false, "properties": M{
		"mode": M{"type": "string", "enum": []string{"auto", "grid", "target", "manual", "clear"}},
		"grid": M{"type": "array", "items": M{"type": "integer"}, "minItems": 3, "maxItems": 3}, "target": M{"type": "integer"},
		"cuts":    M{"type": "array", "items": M{"type": "object", "properties": M{"axis": str, "at": number, "name": str, "locked": flag}, "additionalProperties": false}},
		"regions": M{"type": "array", "items": M{"type": "object", "properties": M{"kind": str, "bounds": M{"type": "array", "items": number, "minItems": 6, "maxItems": 6}}, "additionalProperties": false}},
		"style":   M{"type": "string", "enum": []string{"straight", "keyed", "pin", "loose", "bolt"}}, "seam": str, "length": number, "width": number, "gap": number, "wall": number, "reverse": flag, "late": flag}}
}
func (p recipe) validate(size []float64) error {
	bad := errors.New("Check section counts, named planes, protected bounds, seam or joint dimensions")
	if len(p.Grid) != 3 || p.Length <= 0 || p.Width <= 0 || p.Gap < 0 || p.Wall <= 0 || p.Length > 10000 || p.Width > 10000 || p.Wall > 10000 || p.Gap > 10000 || p.Target < 1 {
		return bad
	}
	for _, n := range p.Grid {
		if n < 1 {
			return bad
		}
	}
	switch p.Mode {
	case "auto", "grid", "target", "manual":
	default:
		return bad
	}
	switch p.Style {
	case "straight", "keyed", "pin", "loose", "bolt":
	default:
		return bad
	}
	if p.Seam != "" && !titleOK(p.Seam) {
		return bad
	}
	names := map[string]bool{}
	for _, c := range p.Cuts {
		axis := strings.Index("XYZ", c.Axis)
		if len(c.Axis) != 1 || axis < 0 || !titleOK(c.Name) || names[c.Name] || c.At <= 0 || c.At >= size[axis] {
			return bad
		}
		names[c.Name] = true
	}
	for _, r := range p.Regions {
		if !titleOK(r.Kind) || len(r.Bounds) != 6 {
			return bad
		}
		for k := range 3 {
			if r.Bounds[k] < 0 || r.Bounds[k] >= r.Bounds[k+3] || r.Bounds[k+3] > size[k]+1e-5 {
				return bad
			}
		}
	}
	return nil
}
func (m *model) setSplit(change M, changed bool) error {
	if changed && m.Split != nil && change == nil && m.Split.validate(envelope(*m)) != nil {
		return errors.New("The edit puts a saved cut or protected region outside the model. Revise or remove the saved plan first.")
	}
	if change == nil {
		return nil
	}
	if change["mode"] == "clear" {
		m.Split = nil
		return nil
	}
	p := recipe{Mode: "auto", Grid: []int{3, 2, 1}, Target: 6, Style: "straight", Length: 6, Width: 3, Gap: .2, Wall: 1, Cuts: []plane{}, Regions: []reserve{}}
	if m.Split != nil {
		p = *m.Split
	}
	if e := unpack(change, &p); e != nil {
		return invalid
	}
	if e := p.validate(envelope(*m)); e != nil {
		return e
	}
	m.Split = &p
	return nil
}

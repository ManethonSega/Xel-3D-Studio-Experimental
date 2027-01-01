package main

import (
	"bytes"
	"context"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"
)

// Templates contain only STEP topology, never executable instructions.
//
//go:embed pair.step.in
var pairTemplate string

//go:embed half.step.in
var halfTemplate string

type design struct {
	Diameter float64 `json:"diameter"`
	Layout   string  `json:"layout"`
	Load     string  `json:"load"`
	Material string  `json:"material"`
}

func (d design) validate() error {
	n, e := diameter(d.Diameter)
	if e != nil || n != d.Diameter {
		return errors.New("Invalid hole diameter")
	}
	switch d.Material {
	case "Unspecified", "PLA", "PETG", "ABS", "ASA", "TPU":
	default:
		return errors.New("Unknown material assignment")
	}
	switch d.Layout {
	case "single":
		if d.Load != "center" {
			return errors.New("Select the center hole")
		}
	case "pair":
		if d.Diameter > 32 {
			return errors.New("Use 2 to 32 mm for two holes")
		}
		if d.Load != "left" && d.Load != "right" {
			return errors.New("Two holes match. Choose left or right for the load region.")
		}
	default:
		return errors.New("Choose one or two holes")
	}
	return nil
}
func designOf(j M) design {
	return design{j["diameter"].(float64), j["layout"].(string), j["load"].(string), j["material"].(string)}
}
func (d design) apply(j M) {
	j["diameter"], j["layout"], j["load"], j["material"] = d.Diameter, d.Layout, d.Load, d.Material
}
func pairStep(src string, d float64) string {
	r := d / 2
	v := r * math.Sqrt(3)
	for k, n := range map[string]float64{"r": r, "neg": -20 - r, "a": 20 - r, "b": 20 + r/2, "c": 20 + 2*r, "d": 60 - r, "e": 60 + r/2, "f": 60 + 2*r, "up": 25 + v, "upper": 25 + v/2, "lower": 25 - v/2, "down": 25 - v} {
		val := num(n)
		if !strings.Contains(val, ".") {
			val += ".0"
		}
		src = strings.ReplaceAll(src, "{"+k+"}", val)
	}
	return src
}

type geometry struct{ Part, Half string }

func generate(d design) geometry {
	if d.Layout == "pair" {
		return geometry{pairStep(pairTemplate, d.Diameter), pairStep(halfTemplate, d.Diameter)}
	}
	return geometry{Part: makeStep(d.Diameter)}
}

// Read the actual cylinder placements from the exchanged B-rep. A load is
// attached to the named wall at its measured coordinate, never to face order.
var boreLocation = regexp.MustCompile(`CYLINDRICAL_SURFACE\('',#([0-9]+),`)

func checkSolid(s string, width int, xs []int, d float64) error {
	bad := errors.New("STEP size, topology or bore mismatch")
	if !strings.HasPrefix(s, "ISO-10303-21;") || !strings.HasSuffix(strings.TrimSpace(s), "END-ISO-10303-21;") || strings.Count(s, "MANIFOLD_SOLID_BREP(") != 1 || strings.Count(s, "ADVANCED_FACE(") != 6+len(xs) {
		return bad
	}
	for _, x := range []int{-width / 2, width / 2} {
		for _, y := range []int{-25, 25} {
			for _, z := range []int{-3, 3} {
				if !strings.Contains(s, fmt.Sprintf("CARTESIAN_POINT('',(%d.,%d.,%d.));", x, y, z)) {
					return bad
				}
			}
		}
	}
	rims := wall.FindAllStringSubmatch(s, -1)
	if len(rims) != 3*len(xs) {
		return bad
	}
	for _, m := range rims {
		r, e := strconv.ParseFloat(m[1], 64)
		if e != nil || math.Abs(2*r-d) > 1e-6 {
			return bad
		}
	}
	axes := boreLocation.FindAllStringSubmatch(s, -1)
	if len(axes) != len(xs) {
		return bad
	}
	found := map[int]bool{}
	for _, a := range axes {
		point := regexp.MustCompile("(?m)^#" + a[1] + ` = AXIS2_PLACEMENT_3D\('',#([0-9]+),`).FindStringSubmatch(s)
		if len(point) != 2 {
			return bad
		}
		for _, x := range xs {
			if strings.Contains(s, fmt.Sprintf("\n#%s = CARTESIAN_POINT('',(%d.,0.,3.));", point[1], x)) {
				found[x] = true
			}
		}
	}
	if len(found) != len(xs) {
		return bad
	}
	return nil
}
func measure(g geometry, d design) (M, error) {
	if e := d.validate(); e != nil {
		return nil, e
	}
	xs := []int{0}
	if d.Layout == "pair" {
		xs = []int{-20, 20}
		if e := checkSolid(g.Half, 40, []int{0}, d.Diameter); e != nil {
			return nil, e
		}
	} else if g.Half != "" {
		return nil, errors.New("Unexpected extra section")
	}
	if e := checkSolid(g.Part, 80, xs, d.Diameter); e != nil {
		return nil, e
	}
	if g != generate(d) {
		return nil, errors.New("Unexpected STEP data")
	}
	x := map[string]int{"center": 0, "left": -20, "right": 20}[d.Load]
	vol := (4000 - float64(len(xs))*math.Pi*d.Diameter*d.Diameter/4) * 6
	return M{"solids": 1, "hole": d.Diameter, "size": size, "centersX": xs, "volume": math.Round(vol*1e5) / 1e5,
		"loadRegion": M{"surface": "bore-wall", "holeId": d.Load, "centerMM": []int{x, 0, 0}, "areaMM2": math.Round(math.Pi*d.Diameter*6e5) / 1e5}}, nil
}

type exchange struct {
	Request string
	Design  design
	Solid   geometry
	Result  M
}

func work(role string) error {
	var q exchange
	dec := json.NewDecoder(os.Stdin)
	dec.DisallowUnknownFields()
	if e := dec.Decode(&q); e != nil {
		return e
	}
	if e := q.Design.validate(); e != nil {
		return e
	}
	switch role {
	case "build":
		q.Solid = generate(q.Design)
	case "measure":
		r, e := measure(q.Solid, q.Design)
		if e != nil {
			return e
		}
		q.Result = r
		q.Solid = geometry{}
	default:
		return errors.New("Unknown worker")
	}
	return json.NewEncoder(os.Stdout).Encode(q)
}
func isolated(role string, j M, g geometry) (exchange, error) {
	// Both roles are compiled into this exact executable. No shell, plugin
	// search, project file path or caller-supplied program is accepted.
	var out exchange
	exe, e := os.Executable()
	if e != nil {
		return out, e
	}
	dir, e := os.MkdirTemp("", "xel-job-")
	if e != nil {
		return out, e
	}
	defer os.RemoveAll(dir)
	q := exchange{Request: j["id"].(string), Design: designOf(j), Solid: g}
	data, e := json.Marshal(q)
	if e != nil {
		return out, e
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, filepath.Clean(exe), "--worker", role)
	cmd.Dir = dir
	cmd.Env = []string{"TEMP=" + dir, "TMP=" + dir, "TMPDIR=" + dir, "SystemRoot=" + os.Getenv("SystemRoot")}
	cmd.Stdin = bytes.NewReader(data)
	b, e := cmd.Output()
	if e != nil {
		return out, fmt.Errorf("%s worker could not finish: %w", role, e)
	}
	if json.Unmarshal(b, &out) != nil || out.Request != q.Request || out.Design != q.Design || role == "measure" && out.Result == nil {
		return exchange{}, errors.New("Discarded a mismatched worker response")
	}
	return out, nil
}

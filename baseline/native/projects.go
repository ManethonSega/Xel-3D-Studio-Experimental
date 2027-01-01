package main

import (
	"bytes"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"time"
	"unicode"
)

const format = 1

var identifier = regexp.MustCompile("^[0-9a-f]{32}$")
var revisionName = regexp.MustCompile("^r[0-9]{8}$")
var stale = errors.New("A newer revision exists. Reopen the project before saving. Your draft was not published.")

func token() string            { var b [16]byte; rand.Read(b[:]); return hex.EncodeToString(b[:]) }
func digest(b []byte) string   { return fmt.Sprintf("%x", sha256.Sum256(b)) }
func arg(m M, k string) string { s, _ := m[k].(string); return s }
func store() (*os.Root, error) {
	base := os.Getenv("LOCALAPPDATA")
	if base == "" {
		var e error
		base, e = os.UserConfigDir()
		if e != nil {
			return nil, e
		}
	}
	if !filepath.IsAbs(base) {
		return nil, errors.New("Local project directory unavailable")
	}
	path := filepath.Join(base, "Xel 3D Studio", "Projects")
	if e := os.MkdirAll(path, 0700); e != nil {
		return nil, e
	}
	return os.OpenRoot(path)
}

type snapshot struct {
	Format   int    `json:"format"`
	Project  string `json:"project"`
	Title    string `json:"title"`
	Revision int    `json:"revision"`
	Parent   int    `json:"parent"`
	Source   int    `json:"source"`
	Created  string `json:"created"`
	Design   design `json:"design"`
	Manifest M      `json:"manifest"`
}

func titleOK(s string) bool {
	return len([]rune(s)) <= 72 && strings.TrimSpace(s) != "" && strings.IndexFunc(s, unicode.IsControl) < 0
}

// IDs are stable within the project namespace. Translations are millimetres,
// rotations are degrees from the component's local axes.
func manifest(s snapshot, g geometry, result M) M {
	part := s.Project + "/plate"
	sections, plates, joints, holes := []M{}, []M{}, []M{}, []M{}
	pose := func(x, y, z int) M { return M{"translationMM": []int{x, y, z}, "rotationDeg": []int{0, 0, 0}} }
	names := []string{"whole"}
	if s.Design.Layout == "pair" {
		names = []string{"left", "right"}
		joints = append(joints, M{"id": part + "/seam-1", "type": "straight", "planeXMM": 0, "sections": []string{part + "/left", part + "/right"}})
	}
	for i, name := range names {
		sid := part + "/" + name
		x, width := 0, 80
		hole := "center"
		asset := "part.step"
		data := g.Part
		if len(names) == 2 {
			x = i*40 - 20
			width = 40
			hole = name
			asset = name + ".step"
			data = g.Half
		}
		holes = append(holes, M{"id": part + "/bore-" + hole, "xMM": x, "diameterMM": s.Design.Diameter, "section": sid})
		sections = append(sections, M{"id": sid, "part": part, "material": s.Design.Material, "sizeMM": []int{width, 50, 6}, "assembly": pose(x, 0, 0), "file": asset, "sha256": digest([]byte(data))})
		plates = append(plates, M{"id": part + "/bed-" + name, "revision": s.Revision, "placements": []M{{"section": sid, "print": pose(width/2, 25, 3)}}})
	}
	return M{"partId": part, "sizeMM": size, "units": "mm", "file": "part.step", "sha256": digest([]byte(g.Part)), "holes": holes,
		"sections": sections, "joints": joints, "plates": plates, "result": M{"revision": s.Revision, "loadSurface": part + "/bore-" + s.Design.Load + "/wall", "measurement": result}}
}
func summary(s snapshot) M {
	return M{"project": s.Project, "title": s.Title, "revision": s.Revision, "created": s.Created, "design": s.Design, "source": s.Source}
}
func revisionDir(id string, n int) string { return filepath.Join(id, fmt.Sprintf("r%08d", n)) }
func readBounded(r *os.Root, path string) ([]byte, error) {
	f, e := r.Open(path)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	info, e := f.Stat()
	if e != nil || !info.Mode().IsRegular() || info.Size() > 131072 {
		return nil, errors.New("Invalid project file")
	}
	return io.ReadAll(io.LimitReader(f, 131073))
}
func readRevision(r *os.Root, id string, n int) (snapshot, geometry, error) {
	var s snapshot
	var g geometry
	bad := errors.New("Revision is incomplete or damaged")
	if !identifier.MatchString(id) || n < 1 {
		return s, g, bad
	}
	dir := revisionDir(id, n)
	get := func(name string) []byte { b, _ := readBounded(r, filepath.Join(dir, name)); return b }
	raw := get("manifest.json")
	if digest(raw) != string(get("commit.sha256")) {
		return s, g, bad
	}
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.DisallowUnknownFields()
	if dec.Decode(&s) != nil || s.Format != format || s.Project != id || s.Revision != n || !titleOK(s.Title) || s.Design.validate() != nil {
		return s, g, bad
	}
	g.Part = string(get("part.step"))
	if s.Design.Layout == "pair" {
		g.Half = string(get("left.step"))
		if string(get("right.step")) != g.Half {
			return s, g, bad
		}
	}
	result, e := measure(g, s.Design)
	if e != nil {
		return s, g, bad
	}
	s.Manifest = manifest(s, g, result)
	canonical, _ := json.Marshal(s)
	if !bytes.Equal(raw, canonical) {
		return s, g, bad
	}
	return s, g, nil
}
func entries(r *os.Root, id string) ([]int, error) {
	if !identifier.MatchString(id) {
		return nil, errors.New("Invalid project ID")
	}
	f, e := r.Open(id)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	list, e := f.ReadDir(-1)
	if e != nil {
		return nil, e
	}
	var nums []int
	for _, d := range list {
		if d.IsDir() && revisionName.MatchString(d.Name()) {
			n, _ := strconv.Atoi(d.Name()[1:])
			nums = append(nums, n)
		}
	}
	sort.Sort(sort.Reverse(sort.IntSlice(nums)))
	return nums, nil
}

func history(r *os.Root, id string) (M, error) {
	ids := []string{id}
	if id == "" {
		ids = nil
		dir, e := r.Open(".")
		if e != nil {
			return nil, e
		}
		defer dir.Close()
		ds, e := dir.ReadDir(-1)
		if e != nil {
			return nil, e
		}
		for _, d := range ds {
			if d.IsDir() && identifier.MatchString(d.Name()) {
				ids = append(ids, d.Name())
			}
		}
	}
	rows := []M{}
	skipped := 0
	for _, key := range ids {
		ns, e := entries(r, key)
		if e != nil {
			return nil, e
		}
		for _, n := range ns {
			s, _, e := readRevision(r, key, n)
			if e != nil {
				skipped++
				continue
			}
			rows = append(rows, summary(s))
			if id == "" {
				break
			}
		}
	}
	if id == "" {
		sort.Slice(rows, func(i, j int) bool { return arg(rows[i], "created") > arg(rows[j], "created") })
	}
	return M{"items": rows, "skipped": skipped}, nil
}

func publish(r *os.Root, j M, title string) (snapshot, error) {
	var s snapshot
	if j["state"] != "complete" {
		return s, errors.New("Finish the build before saving")
	}
	title = strings.TrimSpace(title)
	if !titleOK(title) {
		return s, errors.New("Enter a project name of 1 to 72 characters")
	}
	id := arg(j, "project")
	if !identifier.MatchString(id) {
		return s, errors.New("Invalid project")
	}
	if e := r.Mkdir(id, 0700); e != nil && !os.IsExist(e) {
		return s, e
	}
	ns, e := entries(r, id)
	if e != nil {
		return s, e
	}
	last := 0
	if len(ns) > 0 {
		last = ns[0]
	}
	if last != j["base"].(int) {
		return s, stale
	}
	if last >= 99999999 {
		return s, errors.New("Revision range exhausted")
	}
	source := j["source"].(int)
	if source != 0 {
		if _, _, e = readRevision(r, id, source); e != nil {
			return s, e
		}
	}
	g := files[arg(j, "id")]
	d := designOf(j)
	result, e := measure(g, d)
	if e != nil {
		return s, e
	}
	if j["sha256"] != digest([]byte(g.Part)) {
		return s, errors.New("Stale geometry")
	}
	s = snapshot{Format: format, Project: id, Revision: last + 1, Parent: j["parent"].(int), Source: source, Title: title, Created: time.Now().UTC().Format(time.RFC3339Nano), Design: d}
	s.Manifest = manifest(s, g, result)
	data, e := json.Marshal(s)
	if e != nil {
		return s, e
	}
	stage := filepath.Join(id, ".pending-"+token())
	if e = r.Mkdir(stage, 0700); e != nil {
		return s, e
	}
	defer r.RemoveAll(stage)
	write := func(name string, b []byte) error {
		f, e := r.OpenFile(filepath.Join(stage, name), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			return e
		}
		if _, e = f.Write(b); e == nil {
			e = f.Sync()
		}
		closeErr := f.Close()
		if e != nil {
			return e
		}
		return closeErr
	}
	if e = write("part.step", []byte(g.Part)); e != nil {
		return s, e
	}
	if g.Half != "" {
		for _, side := range []string{"left.step", "right.step"} {
			if e = write(side, []byte(g.Half)); e != nil {
				return s, e
			}
		}
	}
	if e = write("manifest.json", data); e != nil {
		return s, e
	}
	if e = write("commit.sha256", []byte(digest(data))); e != nil {
		return s, e
	}
	// An existing non-empty revision directory can never be replaced by Rename.
	final := revisionDir(id, s.Revision)
	if e = r.Rename(stage, final); e != nil {
		if _, present := r.Stat(final); present == nil {
			return s, stale
		}
		return s, e
	}
	j["base"], j["parent"], j["source"], j["title"] = s.Revision, s.Revision, s.Revision, title
	return s, nil
}

func openRevision(r *os.Root, id string, n int) (M, error) {
	ns, e := entries(r, id)
	if e != nil {
		return nil, e
	}
	var head int
	for _, v := range ns {
		s, g, err := readRevision(r, id, v)
		if err != nil {
			if n == v {
				return nil, err
			}
			continue
		}
		if head == 0 {
			head = v
		}
		if n != 0 && n != v {
			continue
		}
		j, e := start(s.Design.Diameter)
		if e != nil {
			return nil, e
		}
		s.Design.apply(j)
		files[arg(j, "id")] = g
		j["project"], j["title"], j["base"], j["parent"], j["source"] = id, s.Title, ns[0], head, v
		j["recovered"] = head != ns[0]
		j["readback"], _ = measure(g, s.Design)
		j["sha256"], j["state"], j["percent"], j["stage"] = digest([]byte(g.Part)), "complete", 100, "Revision opened"
		j["manifest"] = s.Manifest
		return j, nil
	}
	return nil, errors.New("No valid revision found")
}

func projectCall(name string, a M) (M, error) {
	r, e := store()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	id := arg(a, "project")
	var data M
	var info string
	switch name {
	case "project_list":
		data, e = history(r, id)
		info = "Local Xel projects and revisions"
	case "open_revision":
		n := 0
		if raw, ok := a["revision"]; ok {
			f, valid := raw.(float64)
			if !valid || f < 1 || f > 99999999 || float64(int(f)) != f {
				return nil, errors.New("Invalid revision number")
			}
			n = int(f)
		}
		data, e = openRevision(r, id, n)
		if e == nil {
			info = fmt.Sprintf("Opened %s, revision %d", data["title"], data["source"])
		}
	case "save_revision":
		j := jobs[arg(a, "job_id")]
		if j == nil {
			return nil, errors.New("Build expired")
		}
		var s snapshot
		s, e = publish(r, j, arg(a, "title"))
		if e == nil {
			data = summary(s)
			data["manifest"] = s.Manifest
			info = fmt.Sprintf("Saved %s, revision %d", s.Title, s.Revision)
		}
	}
	if e != nil {
		return nil, e
	}
	return M{"content": []M{{"type": "text", "text": info}}, "structuredContent": data}, nil
}

// Xel 3D Studio. Desktop stdio host with optional standalone and MCP HTTP modes.
package main

import (
	"bufio"
	"bytes"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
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
)

type M = map[string]any

const uri = "ui://xel-3d-studio/workspace-v193.html"
const mime = "text/html;profile=mcp-app"
const version = "0.40.0"

var template, view string
var size = []int{80, 50, 6}
var jobs = map[string]M{}
var files = map[string]geometry{}
var order []string
var wall = regexp.MustCompile(`(?:CYLINDRICAL_SURFACE|CIRCLE)\('',#\d+,([0-9.]+)\);`)
var corners = regexp.MustCompile(`CARTESIAN_POINT\('',\((-?40\.),(-?25\.),(-?3\.)\)\);`)

func num(d float64) string { return strconv.FormatFloat(d, 'f', -1, 64) }
func diameter(d float64) (float64, error) {
	if math.IsNaN(d) || d < 2 || d > 40 {
		return 0, errors.New("Use a diameter between 2 and 40 mm")
	}
	return math.Round(d*1000) / 1000, nil
}
func makeStep(d float64) string {
	r := d / 2
	v := r * math.Sqrt(3)
	s := template
	for k, n := range map[string]float64{"r": r, "left": 40 - r, "up": 25 + v, "half": 40 + r/2, "upper": 25 + v/2, "right": 40 + 2*r, "lower": 25 - v/2, "down": 25 - v} {
		val := num(n)
		if !strings.Contains(val, ".") {
			val += ".0"
		}
		s = strings.ReplaceAll(s, "{"+k+"}", val)
	}
	return s
}
func inspect(s string, d float64) (M, error) {
	bad := errors.New("Unexpected plate geometry")
	if !strings.HasPrefix(s, "ISO-10303-21;") || !strings.HasSuffix(strings.TrimSpace(s), "END-ISO-10303-21;") || strings.Count(s, "MANIFOLD_SOLID_BREP(") != 1 || strings.Count(s, "ADVANCED_FACE(") != 7 {
		return nil, bad
	}
	surfaces := wall.FindAllStringSubmatch(s, -1)
	if len(surfaces) != 3 {
		return nil, bad
	}
	for _, a := range surfaces {
		r, e := strconv.ParseFloat(a[1], 64)
		if e != nil || math.Abs(r*2-d) > 1e-6 {
			return nil, bad
		}
	}
	seen := map[string]bool{}
	for _, p := range corners.FindAllString(s, -1) {
		seen[p] = true
	}
	if len(seen) != 8 {
		return nil, bad
	}
	return M{"solids": 1, "hole": d, "size": size, "volume": math.Round((4000-math.Pi*d*d/4)*6e5) / 1e5}, nil
}
func tools() []M {
	id := M{"type": "string", "pattern": "^[a-f0-9]{32}$"}
	tool := func(name, title, description string, props M, required []string, meta M, read bool) M {
		if liveActions[name] != "" {
			props["run"] = id
			description = "For a live build supply run once, then use live_build status. " + description
		}
		// Keep app RPC access on older clients without requesting a rendered surface.
		if name != "open_studio" {
			meta["openai/widgetAccessible"] = true
		}
		return M{"name": name, "title": title, "description": description, "inputSchema": M{"type": "object", "properties": props, "required": required, "additionalProperties": false}, "_meta": meta, "annotations": M{"readOnlyHint": read, "destructiveHint": false, "openWorldHint": false}}
	}
	app := M{"ui": M{"visibility": []string{"app"}}}
	display := M{"ui": M{"resourceUri": uri}, "openai/outputTemplate": uri, "openai/widgetAccessible": true, "openai/ui": M{"entrypoints": []M{{"type": "global"}, {"type": "thread"}}}}
	setup := tool("cad_setup", "Check all Xel engines", "Verify and repair the Windows or Linux runtime, readers, analysis, PrusaSlicer, Blender, SurfaceCraft, Quiddity and mesh2cad. Windows first use downloads about 899 MB. Linux auto-installs per user on first use. Poll until ready before designing. No design data sent.", M{"poll": M{"type": "boolean"}, "retry": M{"type": "boolean"}}, []string{}, M{}, false)
	setup["annotations"].(M)["openWorldHint"] = true
	return []M{
		setup,
		tool("open_studio", "Xel 3D Studio", "Only display tool. For a design request open ONCE immediately with mode live and brief, then use the returned run. If a workspace is already in this conversation use live_build start instead. Omit arguments to resume. Calibration only by explicit request.", M{"brief": M{"type": "string", "maxLength": 160}, "study": M{"type": "string"}, "project": id, "revision": M{"type": "integer", "minimum": 1}, "mode": M{"type": "string", "enum": []string{"studio", "timeline", "design", "home", "live"}}, "job_id": id}, []string{}, display, true),
		tool("present_design", "Update existing Xel view", "Queue a final saved result in the current workspace using only its supplied context token. Never poll with this tool. If unavailable, open_studio once.", M{"study": M{"type": "string"}, "workspace": id, "project": id, "revision": M{"type": "integer", "minimum": 1}, "mode": M{"type": "string", "enum": []string{"studio", "timeline", "design"}}}, []string{"workspace", "project"}, M{}, false),
		tool("live_build", "Live build", "Start the next operation silently in this conversation's existing workspace. Pass run to one design tool. Poll status with run until ready. Pause, resume or cancel by run.", M{"action": M{"type": "string", "enum": []string{"start", "status", "pause", "resume", "cancel"}}, "workspace": id, "run": id, "brief": M{"type": "string", "maxLength": 160}}, []string{"action"}, M{}, false),
		tool("export_file", "Save export", "App-only desktop Save As and verified export progress.", M{"action": M{"type": "string", "enum": []string{"begin", "chunk", "save", "status", "folder", "abandon"}}, "id": id, "name": M{"type": "string"}, "size": M{"type": "integer"}, "hash": M{"type": "string"}, "offset": M{"type": "integer"}, "blob": M{"type": "string"}}, []string{"action"}, app, false),
		tool("workspace_event", "Workspace state", "Local view registration, recency and delivery.", M{"received": id, "run": id, "frame": id, "offset": M{"type": "integer", "minimum": 0}, "workspace": id, "project": id, "action": M{"type": "string", "enum": []string{"connect", "receive", "seen", "close", "frame"}}}, []string{"action"}, app, false),
		tool("improve", "Reinforce and compare designs", "Run after a structural study. Use project, base and study id. Keep loads and protected geometry fixed. Action search compares options without saving, apply automatically saves the best feasible revision. Supply parameter and allowed values for a CAD solid. For car and vise uses safe built-in ranges. Poll status with job until ready. Use history for observations or feedback with a note, signed deviation in mm and optional PNG asset id for a printed revision.", improvementSchema(), []string{"action"}, M{}, false),
		tool("structural", "Stress, deformation and buckling", "After cad_setup solve on a checked project and base revision. Choose jaw for vise, roof for car or solid with fixed and loaded signed extreme planes and direction. Include component for assembly solids. Supply newtons, material, E and allowable and layerLimit in MPa, layers normal and ratio of normal to in-plane E. Beam, column, panel and joined are benchmarks without a project. No capacity certification. Poll status with job until complete. Open a saved study with project, base and study ID.", structuralSchema(), []string{"action"}, M{}, false),
		tool("assembly", "Assemble, test and correct mechanisms", "Run cad_setup first. For automatic design from travel, elastic load or capacity, use action invent with a complete brief. It saves the selected checked STEP in a new project and returns a study ID. For unfamiliar rigid products use explore with functional brief, inspect actual concept image, refine with proposal, image, zero-based pick, change and critique, then adopt. For other new products use direction in outside, compare variants and score actual CAD using judge. For outside-in design call study with outside JSON, inspect returned concept, then correct with envelope, decision and mechanical inputs. For a supplied or approved concept always attach its reference asset and use art.fidelity with visible features and a matching eye. Inspect the returned CAD and submit an image-bound appraisal. Rebuild a rejected construction. For open-ended product design use art (JSON string) with creative study settings, optional reference and kind form, custom or iris. Review actual CAD images with project and base. Use appraisal for pair comparisons and two checked revisions. See Run 22. For automatic architecture search use kind invent with goal.input, envelope, error and paths with XYZ input and horizontal unit axis for bevel, face cam and spatial linkage search (Run 20), paths with XY input for spatial geared sliders and links (Run 19) or path for planar pivots (Run 18). On custom assemblies use kinematics.controls with measured fourbar, hinge and slide drives to check combined motion. Use synthesis to fit a CAD parameter to a target curve or concurrent axes. See Runs 16 and 17 in the skill. For a planetary transmission set kind transmission, ratio (3 to 7), terminal drum or flange, direct and backstop booleans. Optional pull N, radius mm, diameter mm, modulus and allowable MPa, efficiency, backlash mm. For an outer ring iris set kind iris, aperture in mm, blades 6, 8 or 10. Use correct to synthesize, rebuild, test and slice. Use kind car for a print-in-place rover, or action correct and kind vise for a self-centering parallel-jaw vise with opposed threads, automatic clearance repair and motion tests. For DfAM use action prepare with project and base on a saved car, vise or CAD part. Optionally set bridgeLimit, layer, foot (mm), overhang in degrees from vertical, hole (round default, relief only on decorative wheel openings), adapt (true only with explicit permission for body or thread changes), loadAxis, finish or segment (CAD only). Slices via local PrusaSlicer. Saves mechanism revision or returns CAD archive. No part programs needed. Use kind custom with named checked component project revisions and XYZ offsets. Prefer connections with snap-first preference auto, or ask for alternatives. For each new through joint supply sites with fixed base, member, outer entry origin XYZ, inward axis, grip [member depth, axial gap, base depth] mm, relative travel degrees (zero fixed), shear and pull N, torque N mm. Existing drives, pivots and vise use connections without sites. See Xel instructions. Insert directions describe motion towards the seat. Test is a dry run. Continue ready false with status and job. Use project and base to revise.", assemblySchema(), []string{"action"}, M{}, false),
		tool("cad_part", "Design and inspect functional parts", "Use cad_setup first. Build or correct a single solid. Always use round cylinders and bore checks for shafts, fasteners and bearings. Never reshape a functional hole to reduce supports. Both engines read the exported STEP. Preview and inspect never save. Use project and base for updates. Checks are independent targets. For a bore provide axis, center in remaining XYZ order, optional radial wall and axial span. For correction add adjust (parameter), min, max and optional gain. Only passing designs save.", cadSchema(), []string{"action"}, M{}, false),
		tool("design_model", "Full-size design", "Use recognise with project and current base to inspect original STEP features or fit an imported STL. Save an accepted recovered STEP as a separate design. Set printer with edit, list or save named setups with setups, check envelopes with fit. Set split on edit to request sections and joints in the interactive panel. Dimensions are mm. Open before editing. Edit or restore with project and current base. Remember and apply named dimension sets. Panel protection IDs are hole-1 to hole-4 and edge-left/right/front/back. Use the panel picker for imports.", designSchema(), []string{"action"}, M{}, false),
		tool("design_asset", "Design files", "Transfer local model and reference bytes to the design panel.", M{"timeline": id, "asset": M{"type": "string"}, "blob": M{"type": "string"}, "offset": M{"type": "integer"}, "plan": M{"type": "string"}, "revision": M{"type": "integer"}, "generation": M{"type": "integer"}, "checkpoint": M{"type": "string"}}, []string{}, app, false),
		tool("show_plate", "Xel 3D Studio", "Start a calibration job only when explicitly requested. Return the id to open_studio as job_id. A pair requires a left or right load region and a diameter up to 32 mm. Pass previous to retain the project when editing.", M{
			"diameter": M{"type": "number", "minimum": 2, "maximum": 40, "default": 8},
			"layout":   M{"type": "string", "enum": []string{"single", "pair"}},
			"load":     M{"type": "string", "enum": []string{"left", "right", "center"}},
			"material": M{"type": "string", "enum": []string{"Unspecified", "PLA", "PETG", "ABS", "ASA", "TPU"}},
			"previous": id}, []string{}, M{}, false),
		tool("project_list", "Local projects", "List local Xel projects, or revisions of one project.", M{"project": id}, []string{}, M{}, true),
		tool("open_revision", "Open Xel revision", "Load a saved calibration job for open_studio job_id. Default is newest valid revision.", M{"project": id, "revision": M{"type": "integer", "minimum": 1}}, []string{"project"}, M{}, true),
		tool("save_revision", "Save Xel revision", "Save a completed build or restore an older revision as a new version. Never overwrite a revision.", M{"job_id": id, "title": M{"type": "string", "minLength": 1, "maxLength": 72}}, []string{"job_id", "title"}, M{}, false),
		tool("plate_job", "Plate progress", "Inspect or change the current build state.", M{"job_id": id, "action": M{"type": "string", "enum": []string{"advance", "pause", "resume", "cancel", "status"}}}, []string{"job_id", "action"}, M{}, false),
		tool("plate_file", "Download STEP", "Return the finished STEP to the embedded view.", M{"job_id": id, "piece": M{"type": "string", "enum": []string{"part", "left", "right"}}}, []string{"job_id"}, app, true),
		tool("reopen_plate", "Reopen STEP", "Check a saved STEP against its build.", M{"job_id": id, "blob": M{"type": "string", "maxLength": 65536}}, []string{"job_id", "blob"}, app, true),
	}
}
func start(d float64) (M, error) {
	if len(order) >= 32 {
		for i, key := range order {
			state := jobs[key]["state"]
			if state == "complete" || state == "cancelled" {
				delete(jobs, key)
				delete(files, key)
				order = append(order[:i], order[i+1:]...)
				break
			}
		}
		if len(order) >= 32 {
			return nil, errors.New("Finish or cancel another plate first")
		}
	}
	var seed [16]byte
	rand.Read(seed[:])
	id := fmt.Sprintf("%x", seed)
	job := M{"id": id, "diameter": d, "size": size, "percent": 0, "state": "running", "stage": "Ready to build"}
	order = append(order, id)
	job["project"], job["title"], job["base"], job["parent"], job["source"] = token(), "", 0, 0, 0
	jobs[id] = job
	return job, nil
}
func action(j M, a string) error {
	id := j["id"].(string)
	d := j["diameter"].(float64)
	if a == "status" {
		return nil
	}
	if j["state"] == "complete" || j["state"] == "cancelled" {
		return errors.New("Build has ended")
	}
	switch a {
	case "pause":
		j["state"] = "paused"
	case "resume":
		j["state"] = "running"
	case "cancel":
		j["state"] = "cancelled"
		delete(files, id)
	case "advance":
		if j["state"] != "running" {
			return errors.New("Resume the build first")
		}
		switch j["percent"] {
		case 0:
			j["edgeClearance"] = 25 - d/2
			if j["layout"] == "pair" {
				j["edgeClearance"] = 20 - d/2
			}
			j["stage"] = "Dimensions checked"
		case 25:
			out, e := isolated("build", j, geometry{})
			if e != nil {
				return e
			}
			files[id] = out.Solid
			j["stage"] = "Solid generated"
		case 50:
			out, e := isolated("measure", j, files[id])
			if e != nil {
				return e
			}
			j["readback"] = out.Result
			j["stage"] = "Bore measured"
		case 75:
			j["sha256"] = fmt.Sprintf("%x", sha256.Sum256([]byte(files[id].Part)))
			j["stage"] = "STEP checked"
			j["state"] = "complete"
		}
		j["percent"] = j["percent"].(int) + 25
	default:
		return errors.New("Unknown build action")
	}
	return nil
}
func call(p M) (M, error) {
	args, _ := p["arguments"].(M)
	name, _ := p["name"].(string)
	id, _ := args["job_id"].(string)
	j := jobs[id]
	meta := M{}
	if name == "open_studio" {
		startCheck(true)
	}
	if name == "open_studio" && args["mode"] == "live" {
		return liveOpen(args)
	}
	if name == "live_build" {
		return liveControl(args)
	}
	if liveActions[name] != "" && args["run"] != nil {
		return liveLaunch(name, args)
	}
	if name == "export_file" {
		return exportTool(args)
	}
	if name == "workspace_event" || name == "present_design" {
		return workspaceEvent(name, args)
	}
	if name == "open_studio" {
		if id != "" {
			if j == nil || len(args) != 1 {
				return nil, invalid
			}
			return cadResult(j), nil
		}
		if arg(args, "project") == "" {
			if args["study"] != nil || args["revision"] != nil || arg(args, "mode") != "" && arg(args, "mode") != "home" {
				return nil, invalid
			}
			return cadResult(M{"workspaceStart": true, "resume": arg(args, "mode") != "home"}), nil
		}
		mode := arg(args, "mode")
		if mode == "" {
			mode = "studio"
		}
		if mode != "studio" && mode != "timeline" && mode != "design" {
			return nil, invalid
		}
		req := M{"action": "open", "project": args["project"]}
		if rev, ok := args["revision"]; ok {
			req["revision"] = rev
		}
		result, e := modelCall(req)
		if e != nil {
			return nil, e
		}
		d := result["structuredContent"].(M)
		if args["study"] != nil {
			if mode != "studio" {
				return nil, invalid
			}
			return analyze(M{"action": "open", "project": args["project"], "base": d["revision"], "study": args["study"]})
		}
		if mode != "design" {
			d["studioMode"] = mode
		}
		return result, nil
	}
	if name == "cad_setup" {
		return setupCall(args)
	}
	if name == "improve" {
		return improvementCall(args)
	}
	if name == "structural" {
		return structuralCall(args)
	}
	if name == "assembly" {
		return assemblyCall(args)
	}
	if name == "cad_part" {
		return cadCall(args)
	}
	if name == "design_model" {
		if arg(args, "action") == "recognise" {
			return recogniseProject(args)
		}
		return modelCall(args)
	}
	if name == "design_asset" && arg(args, "timeline") != "" {
		return timeline(args)
	}
	if name == "design_asset" {
		return assetCall(args)
	}
	if name == "project_list" || name == "save_revision" || name == "open_revision" {
		return projectCall(name, args)
	}
	if name == "show_plate" {
		d := 8.0
		if raw, ok := args["diameter"]; ok {
			var valid bool
			d, valid = raw.(float64)
			if !valid {
				return nil, errors.New("Enter a number in mm")
			}
		}
		d, e := diameter(d)
		if e != nil {
			return nil, e
		}
		spec := design{d, arg(args, "layout"), arg(args, "load"), arg(args, "material")}
		if spec.Layout == "" {
			spec.Layout = "single"
		}
		if spec.Layout == "single" && spec.Load == "" {
			spec.Load = "center"
		}
		if spec.Material == "" {
			spec.Material = "Unspecified"
		}
		if e = spec.validate(); e != nil {
			return nil, e
		}
		prev := jobs[arg(args, "previous")]
		if _, ok := args["previous"]; ok && prev == nil {
			return nil, errors.New("Previous build expired. Reopen the saved project.")
		}
		j, e = start(d)
		if e != nil {
			return nil, e
		}
		spec.apply(j)
		if prev != nil {
			for _, k := range []string{"project", "title", "base", "parent", "source"} {
				j[k] = prev[k]
			}
		}
	} else {
		if j == nil {
			return nil, errors.New("Build expired. Open another plate.")
		}
		switch name {
		case "plate_job":
			a, _ := args["action"].(string)
			if e := action(j, a); e != nil {
				return nil, e
			}
		case "plate_file", "reopen_plate":
			if j["state"] != "complete" {
				return nil, errors.New("Finish the build first")
			}
			d := j["diameter"].(float64)
			if name == "plate_file" {
				body := files[id].Part
				label := "plate"
				if j["layout"] == "pair" {
					label = "pair"
				}
				switch piece := arg(args, "piece"); piece {
				case "", "part":
				case "left", "right":
					if files[id].Half == "" {
						return nil, errors.New("This plate has no split sections")
					}
					body = files[id].Half
					label = piece
				default:
					return nil, errors.New("Unknown piece")
				}
				meta = M{"filename": "Xel-" + label + "-" + num(d) + "mm.step", "blob": base64.StdEncoding.EncodeToString([]byte(body))}
			} else {
				b, _ := args["blob"].(string)
				if len(b) > 65536 {
					return nil, errors.New("File too large")
				}
				raw, e := base64.StdEncoding.DecodeString(b)
				if e != nil || string(raw) != files[id].Part {
					return nil, errors.New("Choose the original STEP file from this build")
				}
				r, e := measure(geometry{string(raw), files[id].Half}, designOf(j))
				if e != nil {
					return nil, e
				}
				j["reopened"] = r
			}
		default:
			return nil, errors.New("Unknown tool")
		}
	}
	summary := fmt.Sprintf("Plate %s, hole %v mm, %s (%v%%), %s", j["id"], j["diameter"], j["stage"], j["percent"], j["state"])
	if j["reopened"] != nil {
		summary += ". Saved STEP reopened and verified."
	}
	content := []M{{"type": "text", "text": summary}}
	return M{"content": content, "structuredContent": j, "_meta": meta}, nil
}
func dispatch(m string, p M) (M, int) {
	switch m {
	case "initialize", "server/discover":
		v, _ := p["protocolVersion"].(string)
		switch v {
		case "2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25", "2026-07-28":
		default:
			v = "2025-11-25"
		}
		r := M{"capabilities": M{"tools": M{}, "resources": M{}}, "serverInfo": M{"name": "xel-3d-studio", "title": "Xel 3D Studio", "version": version}}
		if m == "initialize" {
			r["protocolVersion"] = v
		} else {
			r["supportedVersions"] = []string{"2026-07-28"}
			r["_meta"] = M{"io.modelcontextprotocol/serverInfo": r["serverInfo"]}
			delete(r, "serverInfo")
		}
		return r, 0
	case "ping":
		return M{}, 0
	case "resources/templates/list":
		return M{"resourceTemplates": []M{}}, 0
	case "resources/list":
		return M{"resources": []M{{"uri": uri, "name": "Xel 3D Studio", "mimeType": mime}}}, 0
	case "resources/read":
		if p["uri"] != uri {
			return nil, -32602
		}
		return M{"contents": []M{{"uri": uri, "mimeType": mime, "text": view, "_meta": M{"ui": M{"prefersBorder": true}, "openai/ui": M{"availableDisplayModes": []string{"inline", "fullscreen"}}}}}}, 0
	case "tools/list":
		return M{"tools": tools()}, 0
	case "tools/call":
		r, e := call(p)
		if e != nil {
			return M{"isError": true, "content": []M{{"type": "text", "text": e.Error()}}}, 0
		}
		return r, 0
	}
	return nil, -32601
}
func serve() {
	defer stopCheck()
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(nil, 16<<20)
	out := json.NewEncoder(os.Stdout)
	for in.Scan() {
		var q struct {
			ID     json.RawMessage `json:"id"`
			Method string
			Params M
		}
		if json.Unmarshal(in.Bytes(), &q) != nil {
			out.Encode(M{"jsonrpc": "2.0", "id": nil, "error": M{"code": -32700, "message": "Invalid JSON"}})
			continue
		}
		if q.ID == nil {
			continue
		}
		r, c := dispatch(q.Method, q.Params)
		resp := M{"jsonrpc": "2.0", "id": q.ID}
		if c == 0 {
			r["resultType"] = "complete"
			switch q.Method {
			case "server/discover", "tools/list", "resources/list", "resources/templates/list", "resources/read":
				r["ttlMs"] = 60000
				r["cacheScope"] = "private"
			}
			resp["result"] = r
		} else {
			resp["error"] = M{"code": c, "message": "Unknown method or parameter"}
		}
		if out.Encode(resp) != nil {
			return
		}
	}
}
func run() error {
	path, e := os.Executable()
	if e != nil {
		return e
	}
	read := func(name string) (string, error) {
		b, e := os.ReadFile(filepath.Join(filepath.Dir(path), name))
		return strings.ReplaceAll(string(b), "\r\n", "\n"), e
	}
	template, e = read("plate.step.in")
	if e != nil {
		return e
	}
	view, e = read("workspace.html")
	if e != nil {
		return e
	}
	if len(os.Args) == 4 && os.Args[1] == "reconstruct" {
		return reconstructLocal(os.Args[2], os.Args[3])
	}
	if len(os.Args) == 3 && os.Args[1] == "--live-worker" {
		return liveWorker(os.Args[2])
	}
	if len(os.Args) == 3 && os.Args[1] == "--worker" {
		return work(os.Args[2])
	}
	if len(os.Args) == 1 || os.Args[1] == "web" || os.Args[1] == "mcp-http" {
		view = strings.Replace(view, "<!--designer-->", editorHTML, 1)
		view = strings.Replace(view, "</body>", "<script>"+editorJS+"</script></body>", 1)
		if len(os.Args) > 1 {
			return serveHTTP(os.Args[1:])
		}
		serve()
		return nil
	}
	if len(os.Args) != 3 || os.Args[1] != "preview" {
		return errors.New("Usage: xel preview <diameter-mm>")
	}
	d, e := strconv.ParseFloat(os.Args[2], 64)
	if e != nil {
		return e
	}
	d, e = diameter(d)
	if e != nil {
		return e
	}
	step := makeStep(d)
	info, e := inspect(step, d)
	if e != nil {
		return e
	}
	var img bytes.Buffer
	if e = render(&img, d); e != nil {
		return e
	}
	dir, e := os.MkdirTemp(".", "Xel-plate-")
	if e != nil {
		return e
	}
	base := filepath.Join(dir, "plate-"+num(d)+"mm")
	if e = os.WriteFile(base+".png", img.Bytes(), 0600); e != nil {
		return e
	}
	if e = os.WriteFile(base+".step", []byte(step), 0600); e != nil {
		return e
	}
	info["preview"], _ = filepath.Abs(base + ".png")
	info["step"], _ = filepath.Abs(base + ".step")
	return json.NewEncoder(os.Stdout).Encode(info)
}

// Geometry export only. Request ParCAD's deferred pair mode, which omits
// quadratic clearance work. Leave the graph, build ID and reply files intact.
func geometryWorker() error {
	eng, err := installed()
	if err != nil {
		return err
	}
	exe := filepath.Join(filepath.Dir(eng.parcad), "parcad-occt-worker"+filepath.Ext(eng.parcad))
	cmd := exec.Command(exe)
	cmd.Stderr = os.Stderr
	pipe, err := cmd.StdinPipe()
	if err != nil {
		return err
	}
	if err = cmd.Start(); err != nil {
		return err
	}
	defer func() { pipe.Close(); cmd.Process.Kill(); cmd.Wait() }()
	scan := bufio.NewScanner(os.Stdin)
	scan.Buffer(make([]byte, 64<<10), 128<<20)
	encode := json.NewEncoder(pipe)
	for scan.Scan() {
		var frame map[string]json.RawMessage
		var req map[string]json.RawMessage
		if err = json.Unmarshal(scan.Bytes(), &frame); err != nil {
			return err
		}
		if err = json.Unmarshal(frame["request"], &req); err != nil || req == nil {
			return invalid
		}
		req["pairs"] = json.RawMessage(`"held"`)
		if frame["request"], err = json.Marshal(req); err != nil {
			return err
		}
		if err = encode.Encode(frame); err != nil {
			return err
		}
	}
	return scan.Err()
}

func main() {
	if len(os.Args) == 1 && os.Getenv("XEL_REPLAY_GEOMETRY") == "1" {
		if err := geometryWorker(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if e := run(); e != nil {
		fmt.Fprintln(os.Stderr, e)
		os.Exit(1)
	}
}

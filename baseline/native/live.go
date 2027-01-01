package main

import (
	"bytes"
	"context"
	_ "embed"
	"encoding/base64"
	"encoding/json"
	"errors"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

// A run belongs to one workspace. The view and the chat may use different
// stdio servers. Only a child processing one immutable request sets activeLive.
var activeLive *os.Root

//go:embed live.py
var livePython []byte
var liveActions = map[string]string{
	"assembly": " study build test prepare correct ", "cad_part": " build preview inspect correct ",
	"structural": " solve ", "improve": " search apply ", "design_model": " create edit restore ",
}

func existsLive(r *os.Root, name string) bool { _, e := r.Stat(name); return e == nil }
func liveWrite(r *os.Root, name string, b []byte) error {
	tmp := "pending-" + token()
	defer r.Remove(tmp)
	if e := durable(r, tmp, b); e != nil {
		return e
	}
	return r.Rename(tmp, name)
}
func liveRoot(r *os.Root, job string) (*os.Root, error) {
	if !identifier.MatchString(job) {
		return nil, invalid
	}
	return r.OpenRoot("live-" + job)
}
func liveBegin(a M) (M, error) {
	id := arg(a, "workspace")
	brief := strings.TrimSpace(arg(a, "brief"))
	if !identifier.MatchString(id) || len(brief) > 640 {
		return nil, invalid
	}
	if brief == "" {
		brief = "New design"
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	panel := "panel-" + id
	if s, e := r.Stat(panel); e != nil || time.Since(s.ModTime()) > time.Minute {
		return cadResult(M{"expired": true, "next": "Open one live workspace if the previous one was closed."}), nil
	}
	lock := "starting-" + id
	if st, err := r.Stat(lock); err == nil && time.Since(st.ModTime()) > time.Minute {
		r.Remove(lock)
	}
	if e = durable(r, lock, nil); e != nil {
		return nil, errors.New("Workspace is receiving another request")
	}
	defer r.Remove(lock)
	old, _ := readBounded(r, "feed-"+id)
	if prev, err := liveRoot(r, string(old)); err == nil {
		defer prev.Close()
		if !existsLive(prev, "result") && !existsLive(prev, "gate/cancel") {
			return cadResult(M{"busy": true, "workspace": id, "run": string(old), "next": "Continue the existing request or cancel it first."}), nil
		}
	}
	// Expire transient previews only. Never remove a revision or a project.
	entries, _ := os.ReadDir(r.Name())
	for _, f := range entries {
		if strings.HasPrefix(f.Name(), "live-") && identifier.MatchString(strings.TrimPrefix(f.Name(), "live-")) {
			if st, err := f.Info(); err == nil && time.Since(st.ModTime()) > 24*time.Hour {
				r.RemoveAll(f.Name())
			}
		}
	}
	job := token()
	if e = r.Mkdir("live-"+job, 0700); e != nil {
		return nil, e
	}
	d, e := liveRoot(r, job)
	if e != nil {
		return nil, e
	}
	defer d.Close()
	info := M{"workspace": id, "run": job, "brief": brief, "workspaceStart": true, "next": "Pass run to the design operation. Poll live_build status with run. The same workspace receives the result automatically."}
	b, _ := json.Marshal(info)
	if e = durable(d, "info", b); e != nil {
		return nil, e
	}
	if e = liveWrite(r, "feed-"+id, []byte(job)); e != nil {
		return nil, e
	}
	return cadResult(info), nil
}
func liveOpen(a M) (M, error) {
	x, e := workspaceEvent("workspace_event", M{"action": "connect"})
	if e != nil {
		return nil, e
	}
	return liveBegin(M{"workspace": x["structuredContent"].(M)["workspace"], "brief": a["brief"]})
}
func liveInfo(d *os.Root) (M, error) {
	var info M
	b, e := readBounded(d, "info")
	if e != nil || json.Unmarshal(b, &info) != nil {
		return nil, invalid
	}
	return info, nil
}
func liveLaunch(name string, a M) (M, error) {
	job := arg(a, "run")
	action := arg(a, "action")
	if !strings.Contains(liveActions[name], " "+action+" ") || action == "" || strings.Contains(action, " ") {
		return nil, invalid
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	d, e := liveRoot(r, job)
	if e != nil {
		return nil, e
	}
	defer d.Close()
	info, e := liveInfo(d)
	if e != nil {
		return nil, e
	}
	feed, _ := readBounded(r, "feed-"+arg(info, "workspace"))
	if string(feed) != job || existsLive(d, "gate") {
		return nil, invalid
	}
	delete(a, "run")
	data, e := json.Marshal(M{"name": name, "arguments": a})
	if e != nil || len(data) > 16<<20 {
		return nil, invalid
	}
	path, e := os.Executable()
	if e != nil {
		return nil, e
	}
	if e = durable(d, "started", []byte(name)); e != nil {
		return nil, errors.New("This run already started. Use live_build status")
	}
	cmd := exec.Command(path, "--live-worker", job)
	cmd.Stdin = bytes.NewReader(data)
	if e = cmd.Start(); e != nil {
		d.Remove("started")
		return nil, e
	}
	go func() {
		if cmd.Wait() != nil {
			root, err := designRoot()
			if err != nil {
				return
			}
			defer root.Close()
			run, err := liveRoot(root, job)
			if err != nil {
				return
			}
			defer run.Close()
			if !existsLive(run, "result") {
				b, _ := json.Marshal(cadResult(M{"error": "Local worker stopped. Check the latest saved revision before retrying."}))
				_ = liveWrite(run, "result", b)
			}
		}
	}()
	return cadResult(M{"run": job, "ready": false, "next": "Use live_build status with run. Do not reopen the workspace."}), nil
}
func liveEvent(label string) {
	if activeLive == nil {
		return
	}
	f, e := activeLive.OpenFile("events", os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600)
	if e == nil {
		defer f.Close()
		json.NewEncoder(f).Encode(M{"label": label})
	}
}

// Do not consume the engine's compute budget while paused at a checkpoint.
func engineContext(limit time.Duration) (context.Context, context.CancelFunc) {
	if activeLive == nil {
		return context.WithTimeout(context.Background(), limit)
	}
	ctx, cancel := context.WithTimeout(context.Background(), limit+30*time.Minute)
	go func() {
		tick := time.NewTicker(250 * time.Millisecond)
		defer tick.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-tick.C:
				if !existsLive(activeLive, "paused") {
					limit -= 250 * time.Millisecond
				}
				if limit <= 0 {
					cancel()
					return
				}
			}
		}
	}()
	return ctx, cancel
}
func liveCheckpoint() error {
	d := activeLive
	if d == nil {
		return nil
	}
	until := time.Now().Add(30 * time.Minute)
	for existsLive(d, "pause") && !existsLive(d, "gate") {
		if time.Now().After(until) {
			return errors.New("Pause expired after 30 minutes")
		}
		if !existsLive(d, "paused") {
			if e := durable(d, "paused", nil); e != nil {
				return e
			}
		}
		time.Sleep(150 * time.Millisecond)
	}
	d.Remove("paused")
	if existsLive(d, "gate/cancel") {
		return errors.New("Cancelled before saving")
	}
	return nil
}

// Compete for one exclusive gate before publishing or cancelling. Even
// concurrent requests in different processes cannot win both decisions.
func liveSeal() error {
	d := activeLive
	if d == nil {
		return nil
	}
	if e := liveCheckpoint(); e != nil {
		return e
	}
	if existsLive(d, "gate/save") {
		return nil
	}
	if e := d.Mkdir("gate", 0700); e != nil {
		return errors.New("Build stopped before saving")
	}
	return durable(d, "gate/save", nil)
}
func prepareLive(cmd *exec.Cmd) error {
	if activeLive != nil {
		if e := liveCheckpoint(); e != nil {
			return e
		}
		cmd.Env = append(cmd.Env, "XEL_FEED="+activeLive.Name())
	}
	return os.WriteFile(filepath.Join(cmd.Dir, "live.py"), livePython, 0600)
}
func liveWorker(job string) error {
	r, e := designRoot()
	if e != nil {
		return e
	}
	defer r.Close()
	d, e := liveRoot(r, job)
	if e != nil {
		return e
	}
	defer d.Close()
	activeLive = d
	var p M
	if json.NewDecoder(io.LimitReader(os.Stdin, 16<<20)).Decode(&p) != nil {
		return invalid
	}
	name := arg(p, "name")
	a, _ := p["arguments"].(M)
	if liveActions[name] == "" || a == nil || a["run"] != nil || !existsLive(d, "started") {
		return invalid
	}
	var result M
	liveEvent(map[string]string{"cad_part": "Starting CAD engine", "assembly": "Building components", "design_model": "Applying dimensions", "structural": "Preparing structural study", "improve": "Evaluating design alternatives"}[name])
	for {
		if e = liveCheckpoint(); e != nil {
			break
		}
		result, e = call(p)
		if e != nil {
			break
		}
		data, _ := result["structuredContent"].(M)
		if data["ready"] != false {
			break
		}
		if s := arg(data, "progress"); s != "" {
			liveEvent(s)
		}
		p["arguments"] = M{"action": "status", "job": data["job"]}
	}
	if e == nil {
		e = liveSeal()
	}
	if e != nil {
		result = cadResult(M{"error": e.Error()})
	}
	b, e := json.Marshal(result)
	if e != nil {
		return e
	}
	return liveWrite(d, "result", b)
}
func liveSnapshot(d *os.Root, full bool) (M, error) {
	info, e := liveInfo(d)
	if e != nil {
		return nil, e
	}
	s := M{"run": info["run"], "workspace": info["workspace"], "brief": info["brief"], "ready": false, "state": "waiting", "label": "Planning the design"}
	if existsLive(d, "started") {
		s["state"] = "running"
		s["label"] = "Starting the local worker"
	}
	var events []M
	if f, e := d.Open("events"); e == nil {
		defer f.Close()
		dec := json.NewDecoder(io.LimitReader(f, 512<<10))
		for len(events) < 1024 {
			var v M
			if dec.Decode(&v) != nil {
				break
			}
			events = append(events, v)
			s["label"] = v["label"]
		}
	}
	if !full {
		s["events"] = events
	}
	if existsLive(d, "gate/cancel") {
		s["state"] = "cancelled"
		s["ready"] = true
		return cadResult(s), nil
	}
	if existsLive(d, "pause") {
		s["state"] = "pausing"
		if existsLive(d, "paused") {
			s["state"] = "paused"
		}
	}
	if existsLive(d, "gate/save") {
		s["state"] = "saving"
	}
	if f, err := d.Open("result"); err == nil {
		defer f.Close()
		var result M
		if json.NewDecoder(io.LimitReader(f, 32<<20)).Decode(&result) != nil {
			return nil, invalid
		}
		data, _ := result["structuredContent"].(M)
		s["ready"] = true
		s["state"] = "complete"
		if data["choiceRequired"] == true {
			s["state"] = "review"
			s["reason"] = data["question"]
		} else if data["error"] != nil || data["passed"] == false {
			s["state"] = "failed"
			s["error"] = "Checks failed. Review the report before retrying."
			if data["error"] != nil {
				s["error"] = data["error"]
			}
		} else if data["project"] == nil || data["revision"] == nil || data["saved"] == false {
			s["state"] = "review"
			s["reason"] = data["reason"]
		} else {
			s["project"] = data["project"]
			s["revision"] = data["revision"]
			s["mode"] = "studio"
			if data["studioMode"] != "studio" && data["mechanism"] == nil && data["structural"] == nil {
				s["mode"] = "design"
			}
			if study, ok := data["structural"].(M); ok {
				s["study"] = study["id"]
			}
		}
		if full {
			for k, v := range s {
				data[k] = v
			}
			result["content"] = append([]any{M{"type": "text", "text": "Live build " + arg(s, "state") + " (ready)"}}, result["content"].([]any)...)
			return result, nil
		}
	} else if full {
		s["next"] = "Use live_build status again with this run. Do not open a new panel."
	}
	return cadResult(s), nil
}
func liveControl(a M) (M, error) {
	op := arg(a, "action")
	if op == "start" {
		return liveBegin(a)
	}
	r, e := designRoot()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	d, e := liveRoot(r, arg(a, "run"))
	if e != nil {
		return nil, e
	}
	defer d.Close()
	if op == "status" {
		return liveSnapshot(d, true)
	}
	if !existsLive(d, "gate") && !existsLive(d, "result") {
		switch op {
		case "pause":
			if !existsLive(d, "pause") {
				e = durable(d, "pause", nil)
			}
		case "resume":
			if existsLive(d, "pause") {
				e = d.Remove("pause")
			}
		case "cancel":
			if e = d.Mkdir("gate", 0700); e == nil {
				e = durable(d, "gate/cancel", nil)
			}
		default:
			return nil, invalid
		}
		if e != nil && !existsLive(d, "gate") {
			return nil, e
		}
	}
	return liveSnapshot(d, false)
}
func liveFrame(r *os.Root, id string, a M) (M, error) {
	job := arg(a, "run")
	frame := arg(a, "frame")
	b, _ := readBounded(r, "feed-"+id)
	if !identifier.MatchString(frame) || string(b) != job {
		return nil, invalid
	}
	d, e := liveRoot(r, job)
	if e != nil {
		return nil, e
	}
	defer d.Close()
	f, e := d.Open(frame + ".bin")
	if e != nil {
		return nil, e
	}
	defer f.Close()
	st, e := f.Stat()
	offset := int64(numberOf(a, "offset"))
	if e != nil || st.Size() > 4<<20 || offset < 0 || offset >= st.Size() {
		return nil, invalid
	}
	chunk := make([]byte, min(131072, st.Size()-offset))
	if _, e = f.ReadAt(chunk, offset); e != nil {
		return nil, e
	}
	out := cadResult(M{"size": st.Size()})
	out["_meta"] = M{"mesh": base64.StdEncoding.EncodeToString(chunk)}
	return out, nil
}

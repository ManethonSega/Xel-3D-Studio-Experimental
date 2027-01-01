package main

import (
	"crypto/sha256"
	"encoding/base64"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
	"time"
)

// App-only transfer. Paths come exclusively from the operating system picker.
// Neither the model nor the panel can request an arbitrary write or open path.
const exportLimit = 256 << 20
const exportChunk = 192 << 10

var exportName = regexp.MustCompile("^[A-Za-z0-9][A-Za-z0-9_-]{0,110}[.](zip|step|stl|3mf|json|png)$")
var pickExport = func(name string) (string, error) {
	return "", errors.New("Native Save As is unavailable in this session")
}
var revealExport = func(path string) error { return errors.New("Open folder is unavailable in this session") }
var saveCancelled = errors.New("Save cancelled")

type exportJob struct {
	id, name, hash, path, state, message string
	size, done                           int
	data                                 []byte
	updated                              time.Time
}

var exports = struct {
	sync.Mutex
	active           *exportJob
	lastID, lastPath string
}{}

func exportTool(a M) (M, error) {
	exports.Lock()
	defer exports.Unlock()
	job := exports.active
	action, id := arg(a, "action"), arg(a, "id")
	if action == "folder" {
		if id == "" || id != exports.lastID || len(a) != 2 {
			return nil, invalid
		}
		if e := revealExport(exports.lastPath); e != nil {
			return nil, e
		}
		return cadResult(M{"opened": true}), nil
	}
	if action == "begin" {
		var size int
		if len(a) != 4 || !exportName.MatchString(arg(a, "name")) || !assetID.MatchString(arg(a, "hash")) || unpack(a["size"], &size) != nil || size < 1 || size > exportLimit {
			return nil, errors.New("Choose a supported export up to 256 MiB")
		}
		if job != nil && (job.state == "writing" || job.state == "verifying" || job.state == "choosing" || job.state == "transfer" && time.Since(job.updated) < time.Minute) {
			return nil, errors.New("Finish the current Save As request first")
		}
		job = &exportJob{id: token(), name: arg(a, "name"), hash: arg(a, "hash"), size: size, state: "transfer"}
		exports.active = job
	} else {
		if job == nil || id == "" || job.id != id {
			return nil, errors.New("Export session expired. Retry to pick a destination again")
		}
		switch action {
		case "chunk":
			var offset int
			if len(a) != 4 || job.state != "transfer" || unpack(a["offset"], &offset) != nil || offset != len(job.data) || len(arg(a, "blob")) > exportChunk*4/3 {
				return nil, invalid
			}
			b, e := base64.StdEncoding.Strict().DecodeString(arg(a, "blob"))
			if e != nil || len(b) == 0 || len(b) > exportChunk || len(job.data)+len(b) > job.size {
				return nil, invalid
			}
			job.data = append(job.data, b...)
			job.done = len(job.data)
		case "save":
			if len(a) != 2 || job.state != "transfer" || len(job.data) != job.size {
				return nil, invalid
			}
			if digest(job.data) != job.hash {
				job.state = "failed"
				job.data = nil
				return nil, errors.New("Transfer checksum mismatch. No file was written")
			}
			job.state = "choosing"
			job.done = 0
			go job.save()
		case "abandon":
			if len(a) != 2 || job.state != "transfer" && job.state != "choosing" {
				return nil, invalid
			}
			job.state = "cancelled"
			job.data = nil
		case "status":
			if len(a) != 2 {
				return nil, invalid
			}
		default:
			return nil, invalid
		}
	}
	job.updated = time.Now()
	out := M{"id": job.id, "state": job.state, "done": job.done, "size": job.size}
	if job.message != "" {
		out["message"] = job.message
	}
	if job.path != "" {
		out["path"] = job.path
	}
	return M{"content": []M{{"type": "text", "text": "Local export · " + job.state}}, "_meta": out}, nil
}

func (j *exportJob) save() {
	path, err := pickExport(j.name)
	exports.Lock()
	if j.state != "choosing" {
		exports.Unlock()
		return
	}
	if err == nil && (!filepath.IsAbs(path) || !strings.EqualFold(filepath.Ext(path), filepath.Ext(j.name)) || strings.Contains(strings.TrimPrefix(path, filepath.VolumeName(path)), ":")) {
		err = fmt.Errorf("Choose a file ending in %s", filepath.Ext(j.name))
	}
	if err == nil {
		j.path = path
		j.state = "writing"
		exports.Unlock()
		err = writeExport(path, j.data, j.hash, func(state string, n int) {
			exports.Lock()
			j.state = state
			j.done = n
			exports.Unlock()
		})
		exports.Lock()
	}
	defer exports.Unlock()
	j.data = nil
	switch {
	case errors.Is(err, saveCancelled):
		j.state = "cancelled"
	case err != nil:
		j.state = "failed"
		j.message = err.Error()
	default:
		j.state = "saved"
		j.done = j.size
		exports.lastID = j.id
		exports.lastPath = path
	}
}

func verifyExport(path, hash string, size int, progress func(string, int)) error {
	f, e := os.Open(path)
	if e != nil {
		return e
	}
	defer f.Close()
	st, e := f.Stat()
	if e != nil {
		return e
	}
	if !st.Mode().IsRegular() || st.Size() != int64(size) {
		return errors.New("File size changed. Check the destination")
	}
	h := sha256.New()
	for n := 0; n < size; {
		k, err := io.CopyN(h, f, int64(min(exportChunk, size-n)))
		if err != nil {
			return err
		}
		n += int(k)
		progress("verifying", n)
	}
	if fmt.Sprintf("%x", h.Sum(nil)) != hash {
		return errors.New("File verification failed. Check the destination and retry")
	}
	return nil
}

// Write beside the destination, flush, and atomically publish only a complete file.
// The native picker requires confirmation before replacing an existing file.
func writeExport(path string, b []byte, hash string, progress func(string, int)) error {
	info, err := os.Lstat(path)
	if err != nil && !os.IsNotExist(err) {
		return err
	}
	if info != nil && !info.Mode().IsRegular() {
		return errors.New("Choose a regular file, not a folder or link")
	}
	tmp, err := os.CreateTemp(filepath.Dir(path), ".xel-export-*.tmp")
	if err != nil {
		return err
	}
	defer os.Remove(tmp.Name())
	defer tmp.Close()
	for n := 0; n < len(b); {
		k, e := tmp.Write(b[n:min(n+exportChunk, len(b))])
		if e != nil {
			return e
		}
		n += k
		progress("writing", n)
	}
	if err = tmp.Sync(); err != nil {
		return err
	}
	if err = tmp.Close(); err != nil {
		return err
	}
	if err = verifyExport(tmp.Name(), hash, len(b), func(string, int) {}); err != nil {
		return err
	}
	current, e := os.Lstat(path)
	if info == nil && !os.IsNotExist(e) || info != nil && (e != nil || !os.SameFile(info, current) || info.Size() != current.Size() || !info.ModTime().Equal(current.ModTime())) {
		return errors.New("The destination changed while saving. Choose the file again")
	}
	if err = os.Rename(tmp.Name(), path); err != nil {
		return err
	}
	progress("verifying", 0)
	return verifyExport(path, hash, len(b), progress)
}

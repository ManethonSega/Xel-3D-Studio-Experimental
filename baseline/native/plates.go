package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

// Keep the production checkpoint outside the immutable model record. Linking a
// fully flushed file publishes a generation only once, even across two panels.
func plateJob(root *os.Root, args M) (M, error) {
	var q struct {
		Plan       string
		Revision   int
		Generation int
		Checkpoint string
	}
	if unpack(args, &q) != nil || !identifier.MatchString(q.Plan) || q.Revision < 1 {
		return nil, invalid
	}
	dir := revisionDir(q.Plan, q.Revision)
	if _, err := root.Stat(filepath.Join(dir, "model.json")); err != nil {
		return nil, invalid
	}
	f, err := root.Open(dir)
	if err != nil {
		return nil, err
	}
	names, err := f.Readdirnames(-1)
	f.Close()
	if err != nil {
		return nil, err
	}
	ver := 0
	for _, s := range names {
		var n int
		if strings.HasPrefix(s, "plates-") {
			if _, err := fmt.Sscanf(s, "plates-%d.json", &n); err == nil {
				ver = max(ver, n)
			}
		}
	}
	path := func(n int) string { return filepath.Join(dir, fmt.Sprintf("plates-%d.json", n)) }
	meta := M{}
	if q.Checkpoint != "" {
		if q.Generation != ver {
			return nil, errors.New("Plate job changed in another panel. Refresh to load it")
		}
		b := []byte(q.Checkpoint)
		if len(b) > maxFile || !json.Valid(b) || b[0] != '{' {
			return nil, invalid
		}
		tmp := filepath.Join(dir, ".plates-"+token())
		defer root.Remove(tmp)
		if err := durable(root, tmp, append([]byte(digest(b)), b...)); err != nil {
			return nil, err
		}
		if err := root.Link(tmp, path(ver+1)); err != nil {
			return nil, errors.New("Could not save plate job. Check free space and refresh before retrying")
		}
		ver++
		if ver > 2 {
			root.Remove(path(ver - 2))
		}
	} else if ver > 0 {
		b, err := root.ReadFile(path(ver))
		if err != nil || len(b) < 65 || digest(b[64:]) != string(b[:64]) {
			return nil, errors.New("Plate checkpoint missing or damaged. Reopen this revision")
		}
		meta["checkpoint"] = string(b[64:])
	}
	meta["generation"] = ver
	return M{"content": []M{{"type": "text", "text": "Local plate job"}}, "_meta": meta}, nil
}

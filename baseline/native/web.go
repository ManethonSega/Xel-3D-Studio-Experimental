package main

import (
	"crypto/rand"
	"crypto/subtle"
	_ "embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	mimetype "mime"
	"net"
	"net/http"
	"os"
	"os/exec"
	"runtime"
	"strings"
	"sync"
	"time"
)

//go:embed browser.html
var browserHost string

// An HTTP listener owns one local user's state, just like one stdio process.
// Serialize both dispatch and snapshotting mutable job maps.
type studioHTTP struct {
	mu          sync.Mutex
	host, token string
	web         bool
}

func (s *studioHTTP) reply(id json.RawMessage, method string, params M) []byte {
	s.mu.Lock()
	defer s.mu.Unlock()
	var result M
	var code int
	if method == "tools/call" && params["name"] == "export_file" {
		result = M{"isError": true, "content": []M{{"type": "text", "text": "Use the browser download control. Native file dialogs are desktop-only."}}}
	} else {
		result, code = dispatch(method, params)
	}
	reply := M{"jsonrpc": "2.0", "id": id}
	if code != 0 {
		reply["error"] = M{"code": code, "message": "Unknown method or parameter"}
	} else {
		result["resultType"] = "complete"
		reply["result"] = result
	}
	b, e := json.Marshal(reply)
	if e != nil {
		b, _ = json.Marshal(M{"jsonrpc": "2.0", "id": id, "error": M{"code": -32603, "message": "Could not encode response"}})
	}
	return b
}

func (s *studioHTTP) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	h := w.Header()
	h.Set("Cache-Control", "no-store")
	h.Set("X-Content-Type-Options", "nosniff")
	h.Set("Referrer-Policy", "no-referrer")
	h.Set("X-Frame-Options", "DENY")
	if r.Host != s.host || (r.Header.Get("Origin") != "" && r.Header.Get("Origin") != "http://"+s.host) || r.Header.Get("Sec-Fetch-Site") == "cross-site" {
		http.Error(w, "Forbidden", 403)
		return
	}
	if s.web && r.Method == "GET" && r.URL.Path == "/" {
		h.Set("Content-Type", "text/html; charset=utf-8")
		h.Set("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval' blob:; style-src 'unsafe-inline'; frame-src 'self'; connect-src 'self' blob: data:; worker-src blob:; img-src blob: data:; font-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
		io.WriteString(w, browserHost)
		return
	}
	// A private tunnel may route to the capability URL if it cannot inject a header.
	private := !s.web && subtle.ConstantTimeCompare([]byte(r.URL.Path), []byte("/"+s.token+"/mcp")) == 1
	if !private && r.URL.Path != "/mcp" {
		http.NotFound(w, r)
		return
	}
	if !private && subtle.ConstantTimeCompare([]byte(r.Header.Get("Authorization")), []byte("Bearer "+s.token)) != 1 {
		h.Set("WWW-Authenticate", "Bearer")
		http.Error(w, "Launch Xel again to obtain an access link.", 401)
		return
	}
	if r.Method != "POST" {
		h.Set("Allow", "POST")
		w.WriteHeader(405)
		return
	}
	ct, _, _ := mimetype.ParseMediaType(r.Header.Get("Content-Type"))
	if ct != "application/json" {
		w.WriteHeader(415)
		return
	}
	b, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 16<<20))
	if err != nil {
		w.WriteHeader(413)
		return
	}
	var q struct {
		JSONRPC string
		ID      json.RawMessage
		Method  string
		Params  M
	}
	h.Set("Content-Type", "application/json")
	if json.Unmarshal(b, &q) != nil || q.JSONRPC != "2.0" || q.Method == "" || (q.ID != nil && !strings.ContainsRune("\"0123456789-", rune(q.ID[0]))) {
		w.WriteHeader(400)
		io.WriteString(w, `{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"Invalid request"}}`)
		return
	}
	if q.ID == nil {
		w.WriteHeader(202)
		return
	}
	w.Write(s.reply(q.ID, q.Method, q.Params))
}

func serveHTTP(args []string) error {
	defer stopCheck()
	web := args[0] == "web"
	f := flag.NewFlagSet(args[0], flag.ContinueOnError)
	port := f.Int("port", 0, "loopback TCP port (default: automatic)")
	quiet := f.Bool("no-open", false, "only print the private link")
	if err := f.Parse(args[1:]); err != nil {
		return err
	}
	if f.NArg() != 0 || *port < 0 || *port > 65535 {
		return errors.New("expected --port 0..65535 or --no-open")
	}
	var key [32]byte
	rand.Read(key[:])
	token := hex.EncodeToString(key[:])
	if !web && os.Getenv("XEL_MCP_TOKEN") != "" {
		token = os.Getenv("XEL_MCP_TOKEN")
		if b, e := hex.DecodeString(token); e != nil || len(b) != 32 {
			return errors.New("XEL_MCP_TOKEN requires 64 random hex digits")
		}
	}
	ln, err := net.Listen("tcp4", fmt.Sprintf("127.0.0.1:%d", *port))
	if err != nil {
		return err
	}
	defer ln.Close()
	host := ln.Addr().String()
	view = strings.Replace(view, "</head>", fmt.Sprintf("<script>window.xelBrowser=true;window.xelStandalone=%t</script></head>", web), 1)
	url := "http://" + host + "/" + token + "/mcp"
	if web {
		url = "http://" + host + "/#" + token
	}
	fmt.Println(url)
	if web && !*quiet {
		cmd := exec.Command("xdg-open", url)
		if runtime.GOOS == "windows" {
			cmd = exec.Command("rundll32.exe", "url.dll,FileProtocolHandler", url)
		}
		if cmd.Start() == nil {
			go cmd.Wait()
		}
	}
	server := http.Server{Handler: &studioHTTP{host: host, token: token, web: web}, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 60 * time.Second, IdleTimeout: 90 * time.Second, MaxHeaderBytes: 16384}
	return server.Serve(ln)
}

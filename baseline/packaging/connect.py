"""Start the private Xel server and OpenAI's official tunnel client together."""
import argparse
import getpass
import os
from pathlib import Path
import shutil
import subprocess
import sys

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doctor", action="store_true", help="check the connection and exit")
    args = parser.parse_args()
    client = shutil.which("tunnel-client")
    if not client:
        sys.exit("Install tunnel-client on PATH from https://github.com/openai/tunnel-client/releases/latest")
    binary = Path(__file__).resolve().with_name("xel.exe" if os.name=="nt" else "xel")
    if not binary.is_file():
        sys.exit("Run connect.py from the extracted Xel package.")
    tunnel = os.getenv("CONTROL_PLANE_TUNNEL_ID") or input("Private tunnel ID: ").strip()
    key = os.getenv("CONTROL_PLANE_API_KEY") or getpass.getpass("Tunnel runtime key (Read and Use only): ").strip()
    if not tunnel or not key:
        sys.exit("Tunnel ID and runtime key required.")
    local = {k:v for k,v in os.environ.items() if not k.startswith(("CONTROL_PLANE_","OPENAI_","MCP_","XEL_MCP_"))}
    server = subprocess.Popen([binary,"mcp-http"],stdout=subprocess.PIPE,text=True,env=local)
    try:
        link=server.stdout.readline().strip()
        if not link.startswith("http://127.0.0.1:"):
            sys.exit("Could not start Xel.")
        origin,secret,_=link.rsplit("/",2)
        env=dict(local,CONTROL_PLANE_TUNNEL_ID=tunnel,CONTROL_PLANE_API_KEY=key,
                 XEL_UPSTREAM_AUTH="Bearer "+secret)
        cmd=[client,"doctor" if args.doctor else "run",
             "--mcp.server-url",origin+"/mcp","--mcp.oauth-discovery=disabled",
             "--mcp.extra-headers","Authorization: env:XEL_UPSTREAM_AUTH"]
        if args.doctor:
            cmd.append("--explain")
        proc=subprocess.Popen(cmd,env=env)
        try:
            while proc.poll() is None:
                if server.poll() is not None:
                    sys.exit("Xel stopped. Closing the tunnel.")
                try:
                    proc.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
            return proc.returncode
        finally:
            stop(proc)
    finally:
        stop(server)

def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

if __name__=="__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)

"""Standard Python MCP client, using the same bearer path as the tunnel client."""
import asyncio
import os
import tempfile
import subprocess
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from workflow import OUT

async def smoke(link):
    origin, token, _ = link.rsplit("/", 2)
    async with httpx.AsyncClient(headers={"Authorization": "Bearer "+token},trust_env=False,timeout=60) as http:
        async with streamable_http_client(origin+"/mcp",http_client=http) as (read,write,_):
            async with ClientSession(read,write) as session:
                hello = await session.initialize()
                print("MCP",hello.protocolVersion, hello.serverInfo)
                tools=(await session.list_tools()).tools
                assert len(tools)==19
                uri=next(t.meta["ui"]["resourceUri"] for t in tools if t.name=="open_studio")
                data=await session.read_resource(uri)
                assert data.contents[0].mimeType=="text/html;profile=mcp-app"
                assert "window.xelStandalone=false" in data.contents[0].text
                result=await session.call_tool("show_plate",{"diameter":10})
                assert not result.isError and result.structuredContent["diameter"]==10
                print("PASS SDK handshake, tools, workspace resource and show_plate")

with tempfile.TemporaryDirectory() as profile:
    binary=OUT/"dist"/"Xel"/("xel.exe" if os.name=="nt" else "xel")
    p=subprocess.Popen([binary,"mcp-http"],env=dict(os.environ,LOCALAPPDATA=profile),stdout=subprocess.PIPE,text=True)
    try:
        asyncio.run(smoke(p.stdout.readline().strip()))
    finally:
        p.terminate()
        p.wait(timeout=20)

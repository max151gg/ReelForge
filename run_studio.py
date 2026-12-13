"""Single-user loopback launcher. Run after installation or through Start.cmd."""
import argparse
from contextlib import closing
from pathlib import Path
import socket
import threading
import time
from urllib.request import urlopen
import webbrowser

import uvicorn

from app import config


def show_when_ready(url):
    for _ in range(60):
        try:
            with urlopen(url+"/api/health",timeout=1) as response:
                if response.status==200:
                    webbrowser.open_new_tab(url)
                    return
        except OSError:
            time.sleep(.25)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args()
    url=f"http://127.0.0.1:{args.port}"
    with closing(socket.socket()) as connection:
        connection.settimeout(.5)
        busy=connection.connect_ex(("127.0.0.1",args.port))==0
    if busy:
        from json import load
        try:
            with urlopen(url+"/api/health",timeout=2) as resp:
                running = load(resp).get("studio")=="reelforge"
        except (ValueError, OSError, AttributeError):
            running=False
        if not running:
            raise SystemExit(f"Port {args.port} is occupied. Launch with a different --port.")
        if not args.no_browser:
            webbrowser.open_new_tab(url)
        print(f"Studio already running at {url}")
        return
    if not args.no_browser:
        threading.Thread(target=show_when_ready,args=(url,),daemon=True).start()
    print(f"{config.ROOT.name} at {url}. Press Ctrl+C to stop.",flush=True)
    uvicorn.run("app.main:app",host="127.0.0.1",port=args.port,access_log=False,proxy_headers=False)


if __name__=="__main__":
    main()

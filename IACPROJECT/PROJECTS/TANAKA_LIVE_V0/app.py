from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse, json, os, random, threading, time
from live_core import DemoResponder, OpenAIResponder, OverlayState, ReplyPipeline, TANAKA_INSTRUCTIONS

def serve(state, html, port):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/state.json"):
                body=json.dumps(state.snapshot(),ensure_ascii=False).encode()
                self.send_response(200); self.send_header("Content-Type","application/json; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
            if self.path in ("/","/overlay.html"):
                body=html.read_bytes()
                self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
            self.send_error(404)
        def log_message(self,*a): pass
    s=ThreadingHTTPServer(("127.0.0.1",port),H)
    threading.Thread(target=s.serve_forever,daemon=True).start()
    return s

def tiktok_start(username, on_comment):
    try:
        from TikTokLive import TikTokLiveClient
        from TikTokLive.events import CommentEvent
    except ImportError as e:
        raise SystemExit("TikTokLive が必要: pip install TikTokLive") from e
    c=TikTokLiveClient(unique_id=username.lstrip("@"))
    @c.on(CommentEvent)
    async def on_evt(event):
        user=(event.user.nickname or event.user.unique_id or "リスナー").strip()
        text=(event.comment or "").strip()
        if text: on_comment(user,text)
    threading.Thread(target=c.run,daemon=True).start()
    return c

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",choices=["demo","stdin","tiktok"],default="demo")
    p.add_argument("--provider",choices=["demo","openai"],default="demo")
    p.add_argument("--username",default=os.getenv("TIKTOK_USERNAME",""))
    p.add_argument("--model",default=os.getenv("OPENAI_MODEL","gpt-5.6-luna"))
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--batch-size",type=int,default=3)
    p.add_argument("--batch-window",type=float,default=1.2)
    a=p.parse_args()
    state=OverlayState()
    responder=DemoResponder() if a.provider=="demo" else OpenAIResponder(a.model,TANAKA_INSTRUCTIONS)
    pipe=ReplyPipeline(state,responder,a.batch_window,a.batch_size,on_reply=lambda r,cs: print("[reply]",r))
    pipe.start()
    serve(state,Path(__file__).with_name("overlay.html"),a.port)
    print(f"[OVERLAY] http://127.0.0.1:{a.port}/")
    if a.provider=="demo": print("[SAFE] paid API calls = 0")
    if a.source=="stdin":
        state.update(mode="LOCAL",status="入力待ち")
        while True:
            x=input("> ").strip()
            if ":" in x: u,t=x.split(":",1)
            else: u,t="リスナー",x
            pipe.submit(u,t)
    elif a.source=="tiktok":
        if not a.username: raise SystemExit("--username required")
        state.update(mode="LIVE",status="TikTok接続中")
        tiktok_start(a.username,pipe.submit)
        while True: time.sleep(1)
    else:
        state.update(mode="DEMO",status="デモ配信中",likes=240,viewers=30,bgm="free BGM")
        samples=[("りんご","今日誕生日！"),("ひ。","まじか。"),("kkkttubu","配信終了して！"),("おうか","こんにちは")]
        while True:
            u,t=random.choice(samples); pipe.submit(u,t); state.increment("likes",random.randint(20,80)); time.sleep(random.uniform(1.5,3.0))

if __name__=="__main__": main()

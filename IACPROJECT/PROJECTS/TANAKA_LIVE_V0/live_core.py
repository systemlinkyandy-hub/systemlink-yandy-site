from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Optional
import queue, threading, time

@dataclass(frozen=True)
class Comment:
    user: str
    text: str
    ts: float

class OverlayState:
    def __init__(self, character="田中", bgm="-"):
        self._lock = threading.Lock()
        self._data = {
            "character": character, "mode": "STANDBY", "status": "待機中",
            "likes": 0, "like_goal": 3000, "viewers": 0, "gift_rank": "-",
            "bgm": bgm, "comment_user": "", "comment_text": "", "reply_text": "",
            "typing": False, "queue_depth": 0, "motion": "standby",
        }
    def update(self, **changes):
        with self._lock: self._data.update(changes)
    def increment(self, key, amount=1):
        with self._lock: self._data[key] = int(self._data.get(key, 0)) + amount
    def snapshot(self):
        with self._lock: d = dict(self._data)
        d["clock"] = time.strftime("%H:%M")
        return d

class DemoResponder:
    def __call__(self, comments):
        if len(comments) == 1:
            c = comments[0]
            return f"{c.user}さん、来てくれてありがとう。{c.text}、ちゃんと見えてるよ。"
        names = "、".join(f"{c.user}さん" for c in comments)
        return f"{names}、まとめて返すね。みんな来てくれてありがとう。"

class OpenAIResponder:
    def __init__(self, model, instructions):
        self.model, self.instructions, self._client = model, instructions, None
    def __call__(self, comments):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI()
        joined = "\n".join(f"- {c.user}: {c.text}" for c in comments)
        r = self._client.responses.create(
            model=self.model,
            instructions=self.instructions,
            input="TikTok LIVEコメントへ短く自然に返答。複数件なら全員の名前を入れて一つにまとめる。\n"+joined,
            max_output_tokens=180,
        )
        return r.output_text.strip()

class ReplyPipeline:
    def __init__(self, state, responder, batch_window=1.2, batch_size=3, typing_interval=.035, on_reply=None):
        self.state, self.responder = state, responder
        self.batch_window, self.batch_size, self.typing_interval = batch_window, batch_size, typing_interval
        self.on_reply = on_reply
        self.q = queue.Queue()
        self.stop_event = threading.Event()
        self.thread = None
    def start(self):
        if self.thread and self.thread.is_alive(): return
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
    def stop(self):
        self.stop_event.set()
        if self.thread: self.thread.join(timeout=2)
    def submit(self, user, text):
        user, text = (user or "リスナー").strip(), (text or "").strip()
        if not text: return
        self.q.put(Comment(user, text, time.time()))
        self.state.update(mode="LIVE", status="コメント受信", comment_user=user, comment_text=text, queue_depth=self.q.qsize())
    def _collect(self, first):
        batch=[first]; deadline=time.monotonic()+self.batch_window
        while len(batch)<self.batch_size:
            rem=deadline-time.monotonic()
            if rem<=0: break
            try: batch.append(self.q.get(timeout=rem))
            except queue.Empty: break
        return batch
    def _run(self):
        while not self.stop_event.is_set():
            try: first=self.q.get(timeout=.2)
            except queue.Empty: continue
            batch=self._collect(first)
            self.state.update(status="返答生成中", typing=True, reply_text="|", motion="thinking", queue_depth=self.q.qsize())
            try:
                reply=self.responder(batch)
                for i in range(1,len(reply)+1):
                    if self.stop_event.is_set(): break
                    self.state.update(reply_text=reply[:i]+"|", typing=True)
                    time.sleep(self.typing_interval)
                self.state.update(status="返答完了", typing=False, reply_text=reply, motion="speaking")
                if self.on_reply: self.on_reply(reply,batch)
            finally:
                for _ in batch: self.q.task_done()
                self.state.update(queue_depth=self.q.qsize())

TANAKA_INSTRUCTIONS = """あなたはIACProjectの田中。落ち着いた敬語で短く自然に返す。
視聴者を名前で呼び、複数コメントなら全員を取りこぼさず一つの返答にまとめる。
過剰に詩的にしない。コメントへの反応を先に返す。"""

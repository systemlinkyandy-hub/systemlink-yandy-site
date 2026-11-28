import time, unittest
from live_core import Comment, DemoResponder, OverlayState, ReplyPipeline
class T(unittest.TestCase):
    def test_names(self):
        x=DemoResponder()([Comment("A","x",0),Comment("B","y",0),Comment("C","z",0)])
        for n in ("Aさん","Bさん","Cさん"): self.assertIn(n,x)
    def test_batch(self):
        s=OverlayState(); got=[]
        p=ReplyPipeline(s,DemoResponder(),batch_window=.05,batch_size=3,typing_interval=0,on_reply=lambda r,c:got.append(c));p.start()
        for u in ("A","B","C"): p.submit(u,"x")
        end=time.time()+1
        while not got and time.time()<end: time.sleep(.01)
        p.stop(); self.assertEqual(3,len(got[0])); self.assertFalse(s.snapshot()["typing"])
if __name__=="__main__": unittest.main()

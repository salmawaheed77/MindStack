import time
t = time.time()
from stt import speech_to_text as s
print("import stt: %.1fs | faster-whisper=%s | model=%s" % (time.time() - t, s._FAST, s.MODEL_NAME))

t = time.time(); s._get_model()
print("load whisper model: %.1fs" % (time.time() - t))

import numpy as np
noise = (np.random.randn(16000 * 4) * 0.02).astype("float32")
t = time.time(); s._transcribe_array(noise)
print("transcribe 4s of audio: %.1fs" % (time.time() - t))

t = time.time()
from nlp.intent import understand
print("import nlp: %.1fs" % (time.time() - t))

for cmd in ["افتح فايرفوكس", "اعمل فولدر اسمه College", "اعمل فولدر اسمه Test"]:
    t = time.time(); r = understand(cmd)
    print("understand %r -> %s : %.1fs" % (cmd, r, time.time() - t))

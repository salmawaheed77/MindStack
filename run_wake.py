from stt import speech_to_text as stt

try:
    while True:
        cmd = stt.listen_for_wake_word()
        if cmd:
            print("Command:", cmd)
except KeyboardInterrupt:
    print("Stopped")

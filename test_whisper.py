try:
    import whisper
    print("Whisper installed")
    print("Available models:", whisper.available_models())
except ImportError:
    print("Whisper not installed")

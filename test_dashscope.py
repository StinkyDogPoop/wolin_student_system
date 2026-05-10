import os
from dashscope import Transcription

api_key = os.getenv('DASHSCOPE_API_KEY')
if not api_key:
    print("No API key")
else:
    print(f"API key exists: {api_key[:10]}...")
    # Try a simple test
    try:
        # Just check the response structure without making a real call
        print("Transcription.call signature:")
        help(Transcription.call)
    except Exception as e:
        print(f"Error: {e}")

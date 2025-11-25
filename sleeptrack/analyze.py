import librosa
import numpy as np
from pydub import AudioSegment
import os

from pydub import AudioSegment

AudioSegment.converter = r"C:\Users\s_suzuki\Desktop\授業用\卒業制作課題\myproject\ffmpeg\bin\ffmpeg.exe"
AudioSegment.ffprobe = r"C:\Users\s_suzuki\Desktop\授業用\卒業制作課題\myproject\ffmpeg\bin\ffprobe.exe"

def analyze_audio(file_path):
    
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"入力ファイルが見つかりません: {file_path}")
    
    if not os.path.exists(AudioSegment.converter):
        raise FileNotFoundError(f"ffmpeg が見つかりません: {AudioSegment.converter}")
    if not os.path.exists(AudioSegment.ffprobe):
        raise FileNotFoundError(f"ffprobe が見つかりません: {AudioSegment.ffprobe}")
    
    
    fixed_path = file_path.replace('.wav', '_fixed.wav')
    
    sound = AudioSegment.from_file(file_path)
    sound.export(fixed_path, format="wav")
    
    # librosaで読み込み
    # sr=None を指定して元のサンプリングレートを維持
    y, sr = librosa.load(fixed_path, sr=None)
    
    # 簡易解析：音量の変化から睡眠深度を推定（例）
    frame_size = 2048
    hop_length = 512
    rms = librosa.feature.rms(y=y, frame_length=frame_size, hop_length=hop_length)[0]
    times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop_length)
    
    result = []
    for t, r in zip(times, rms):
        depth = 'deep' if r < 0.01 else 'light'
        result.append((t, depth))
        
    return result


import librosa

def analyze_audio(file_path):
    y, sr = librosa.load(file_path)
    duration = librosa.get_duration(y=y, sr=sr)
    segments = []
    for i in range(0, int(duration), 10):
        label = 'deep' if i % 30 < 15 else 'light'
        segments.append((i, label))
    return segments
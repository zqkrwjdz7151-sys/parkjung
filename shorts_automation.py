from __future__ import annotations

import argparse
import math
import os
import random
import re
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import List

import pyttsx3
from moviepy import (
    AudioFileClip,
    ColorClip,
    CompositeVideoClip,
    TextClip,
    VideoClip,
)

try:
    from openai import OpenAI
except Exception:
    OpenAI = None


VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30
DEFAULT_DURATION = 35


@dataclass
class ShortsConfig:
    keyword: str
    output_dir: Path
    duration: int = DEFAULT_DURATION
    voice_rate: int = 165
    voice_volume: float = 1.0
    ai_model: str = "gpt-4o-mini"


class ScriptGenerator:
    def __init__(self, model: str = "gpt-4o-mini") -> None:
        self.model = model

    def generate(self, keyword: str) -> str:
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key and OpenAI is not None:
            return self._generate_with_openai(keyword, api_key)
        return self._generate_local_template(keyword)

    def _generate_with_openai(self, keyword: str, api_key: str) -> str:
        client = OpenAI(api_key=api_key)
        prompt = (
            "Create a Korean YouTube Shorts script."
            "Requirements:\n"
            "1) 140~190 words.\n"
            "2) Hook in first sentence.\n"
            "3) Simple spoken style.\n"
            "4) End with CTA sentence.\n"
            f"Topic keyword: {keyword}"
        )
        response = client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "user",
                    "content": [{"type": "text", "text": prompt}],
                }
            ],
        )
        text = getattr(response, "output_text", "").strip()
        if not text:
            raise RuntimeError("AI script generation returned an empty response.")
        return text

    def _generate_local_template(self, keyword: str) -> str:
        hooks = [
            f"{keyword}, 제대로 알면 인생이 쉬워집니다.",
            f"아직도 {keyword}를 어렵게 느끼시나요?",
            f"{keyword}를 단 1분 만에 정리해드릴게요.",
        ]
        points = [
            "핵심은 복잡함을 버리고 한 가지 기준으로 판단하는 것입니다.",
            "처음에는 작은 실험부터 시작해서 결과를 기록해야 합니다.",
            "실패는 데이터라고 생각하고, 바로 다음 시도를 설계하세요.",
            "매일 10분만 투자해도 체감 차이가 크게 생깁니다.",
        ]
        random.shuffle(points)
        script = [
            random.choice(hooks),
            f"오늘은 {keyword}의 핵심만 짧고 강하게 알려드릴게요.",
            points[0],
            points[1],
            f"정리하면, {keyword}는 꾸준함과 기록이 성과를 만듭니다.",
            "도움이 됐다면 좋아요와 구독으로 다음 영상도 받아보세요!",
        ]
        return " ".join(script)


class VoiceGenerator:
    def __init__(self, rate: int = 165, volume: float = 1.0) -> None:
        self.rate = rate
        self.volume = volume

    def generate(self, script: str, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        engine = pyttsx3.init()
        engine.setProperty("rate", self.rate)
        engine.setProperty("volume", self.volume)
        for voice in engine.getProperty("voices"):
            name = str(getattr(voice, "name", "")).lower()
            if "korean" in name or "ko" in name:
                engine.setProperty("voice", voice.id)
                break
        engine.save_to_file(script, str(output_path))
        engine.runAndWait()
        return output_path


class ShortsVideoBuilder:
    def build(
        self,
        script: str,
        voice_path: Path,
        output_path: Path,
        duration: int,
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        audio = AudioFileClip(str(voice_path))
        final_duration = max(duration, int(math.ceil(audio.duration)))

        background = self._create_animated_background(final_duration)
        title = self._create_title_overlay(script, final_duration)
        subtitles = self._create_subtitles(script, final_duration)

        video = CompositeVideoClip([background, title, *subtitles], size=(VIDEO_WIDTH, VIDEO_HEIGHT))
        video = video.with_audio(audio)
        video.write_videofile(
            str(output_path),
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            threads=4,
            preset="medium",
        )

        audio.close()
        video.close()
        return output_path

    def _create_animated_background(self, duration: int) -> VideoClip:
        color1 = [20, 20, 60]
        color2 = [90, 15, 120]

        def make_frame(t: float):
            blend = (math.sin(t * 0.6) + 1) / 2
            r = int(color1[0] * (1 - blend) + color2[0] * blend)
            g = int(color1[1] * (1 - blend) + color2[1] * blend)
            b = int(color1[2] * (1 - blend) + color2[2] * blend)
            return ColorClip((VIDEO_WIDTH, VIDEO_HEIGHT), color=(r, g, b)).get_frame(0)

        return VideoClip(make_frame, duration=duration)

    def _create_title_overlay(self, script: str, duration: int) -> TextClip:
        first_sentence = split_sentences(script)[0][:38]
        return (
            TextClip(
                text=f"{first_sentence}",
                font_size=74,
                color="white",
                method="caption",
                size=(950, 400),
                text_align="center",
                stroke_color="black",
                stroke_width=2,
            )
            .with_position(("center", 180))
            .with_duration(duration)
        )

    def _create_subtitles(self, script: str, duration: int) -> List[TextClip]:
        chunks = chunk_for_subtitles(script)
        if not chunks:
            return []
        chunk_duration = duration / len(chunks)
        clips: List[TextClip] = []
        for i, subtitle in enumerate(chunks):
            clip = (
                TextClip(
                    text=subtitle,
                    font_size=58,
                    color="white",
                    method="caption",
                    size=(940, 240),
                    text_align="center",
                    stroke_color="black",
                    stroke_width=2,
                )
                .with_start(i * chunk_duration)
                .with_duration(chunk_duration)
                .with_position(("center", 1450))
            )
            clips.append(clip)
        return clips


def split_sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def chunk_for_subtitles(script: str, max_chars: int = 30) -> List[str]:
    words = script.replace("\n", " ").split()
    chunks: List[str] = []
    current: List[str] = []
    for w in words:
        candidate = " ".join([*current, w])
        if len(candidate) <= max_chars:
            current.append(w)
        else:
            if current:
                chunks.append(" ".join(current))
            current = [w]
    if current:
        chunks.append(" ".join(current))
    return chunks


def sanitize_filename(name: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9가-힣_-]+", "_", name).strip("_")
    return safe or "shorts"


def run_pipeline(config: ShortsConfig) -> dict:
    generator = ScriptGenerator(model=config.ai_model)
    voice = VoiceGenerator(rate=config.voice_rate, volume=config.voice_volume)
    builder = ShortsVideoBuilder()

    script = generator.generate(config.keyword)

    base = sanitize_filename(config.keyword)
    script_path = config.output_dir / f"{base}_script.txt"
    audio_path = config.output_dir / f"{base}_voice.wav"
    video_path = config.output_dir / f"{base}_shorts.mp4"

    config.output_dir.mkdir(parents=True, exist_ok=True)
    script_path.write_text(script, encoding="utf-8")
    voice.generate(script, audio_path)
    builder.build(script, audio_path, video_path, duration=config.duration)

    return {
        "script": script,
        "script_path": script_path,
        "audio_path": audio_path,
        "video_path": video_path,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Local YouTube Shorts automation tool")
    parser.add_argument("--keyword", help="Shorts topic keyword", required=False)
    parser.add_argument("--output", default="output", help="Output directory")
    parser.add_argument("--duration", type=int, default=DEFAULT_DURATION, help="Minimum video duration (sec)")
    parser.add_argument("--voice-rate", type=int, default=165, help="TTS voice speed")
    parser.add_argument("--voice-volume", type=float, default=1.0, help="TTS voice volume 0.0~1.0")
    parser.add_argument("--ai-model", default="gpt-4o-mini", help="OpenAI model name for script generation")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    keyword = args.keyword or input("키워드를 입력하세요: ").strip()
    if not keyword:
        raise SystemExit("키워드는 비어 있을 수 없습니다.")

    config = ShortsConfig(
        keyword=keyword,
        output_dir=Path(args.output),
        duration=args.duration,
        voice_rate=args.voice_rate,
        voice_volume=args.voice_volume,
        ai_model=args.ai_model,
    )

    result = run_pipeline(config)

    print("\n[완료] Shorts 생성 결과")
    print(f"- 스크립트: {result['script_path']}")
    print(f"- 음성: {result['audio_path']}")
    print(f"- 영상: {result['video_path']}")
    print("\n스크립트 미리보기:")
    print(textwrap.shorten(result["script"], width=220, placeholder=" ..."))


if __name__ == "__main__":
    main()

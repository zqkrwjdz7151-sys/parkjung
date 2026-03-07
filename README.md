# Local YouTube Shorts Automation Tool (Python)

키워드만 입력하면 아래 작업을 자동으로 수행하는 **로컬 실행용** Shorts 제작 도구입니다.

- 키워드 입력
- AI 스크립트 생성 (OpenAI API 키가 있으면 사용)
- 음성(TTS) 생성
- 세로형(9:16) 비디오 자동 생성
- 자막 자동 삽입
- Shorts용 MP4 내보내기

> 서버 구축 없이 `python` 명령으로 바로 실행합니다. (Windows 로컬 환경 기준)

---

## 1) Requirements

- Python 3.10+
- Windows (권장)
- FFmpeg (moviepy가 내부적으로 사용)

### Install

```bash
pip install -r requirements.txt
```

---

## 2) (Optional) OpenAI API 설정

AI 스크립트를 사용하려면 환경변수 `OPENAI_API_KEY`를 설정하세요.

### Windows PowerShell

```powershell
setx OPENAI_API_KEY "your_api_key_here"
```

API 키가 없으면, 내장 템플릿으로 스크립트를 자동 생성합니다.

---

## 3) 실행 방법

### 기본 실행 (키워드 직접 입력)

```bash
python shorts_automation.py
```

### 인자 실행

```bash
python shorts_automation.py --keyword "다이어트 식단" --output output --duration 35
```

주요 옵션:

- `--keyword`: 영상 주제 키워드
- `--output`: 결과 저장 폴더 (기본값 `output`)
- `--duration`: 최소 영상 길이(초)
- `--voice-rate`: TTS 속도
- `--voice-volume`: TTS 볼륨(0.0~1.0)
- `--ai-model`: OpenAI 모델명 (기본 `gpt-4o-mini`)

---

## 4) 출력 결과

예: 키워드가 `다이어트 식단`일 때

- `output/다이어트_식단_script.txt` → 생성 스크립트
- `output/다이어트_식단_voice.wav` → TTS 음성 파일
- `output/다이어트_식단_shorts.mp4` → 9:16 숏폼 영상 (자막 포함)

---

## 5) 동작 구조

1. 키워드를 받아 스크립트 생성
2. 스크립트를 TTS로 변환
3. 배경 애니메이션 + 타이틀 + 자막 오버레이 생성
4. 음성과 합성 후 MP4(1080x1920)로 저장

---

## 6) 참고

- 한국어 음성은 Windows의 설치된 음성 엔진에 따라 품질이 달라질 수 있습니다.
- 더 자연스러운 음성이 필요하면, VoiceGenerator 부분을 외부 TTS API로 교체하면 됩니다.
- 기본 배경은 코드에서 생성되는 애니메이션이며, 필요 시 직접 영상 클립을 합성하도록 확장 가능합니다.

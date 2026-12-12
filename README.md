# creative-coding-skills

에이전트(Claude Code)가 크리에이티브 코딩으로 어떤 비주얼이든 만들 수 있게 하는 스킬 모음입니다.
스킬마다 설명서(SKILL.md), 레퍼런스, **실제로 돌아가는 예제**, 그리고 예제를 렌더링해서 결과를
확인하는 `verify.sh`가 들어 있습니다. 아래 갤러리의 이미지는 전부 이 레포의 예제가 직접 렌더링한 것입니다.

An all-in-one Claude Code plugin for creative coding. Every skill ships a SKILL.md, references,
runnable examples and a `verify.sh` that renders them and checks the output.

![contact sheet](gallery/contact-sheet.png)

## 설치 / Install

**Claude Code 플러그인으로 (권장)**
```bash
claude plugin marketplace add <owner>/creative-coding-skills   # GitHub에 올린 뒤
claude plugin install creative-coding-skills@creative-coding
```
로컬 폴더에서 바로: `claude plugin marketplace add /path/to/creative-coding-skills` 후 같은 install 명령.
한 세션만 써보려면: `claude --plugin-dir /path/to/creative-coding-skills`.

**스킬 폴더만 복사해서**: `cp -r skills/* ~/.claude/skills/`

**예제를 직접 돌리려면 (선택)**
```bash
bash scripts/setup.sh        # npm / pip 의존성 설치, ffmpeg 등 시스템 도구 유무 확인
bash scripts/verify-all.sh   # 전체 검증 + gallery/contact-sheet.png 생성
```
Node 20+, Python 3.10+. 리눅스 서버에서 WebGL 렌더링은 `xvfb-run`이 필요합니다.

## 스킬 / Skills

| 스킬 | 내용 | 검증 방법 (이 레포에서 실제로 돌린 것) |
|---|---|---|
| `creative-coding` | 시작점. 매체 선택, 공통 작업 흐름(컨셉→파라미터→시드→렌더→확인→납품), 취향 규칙 | 문서만 |
| `p5js` | p5.js 2.x 스케치 5종 + 시드 뷰어 템플릿, 헤드리스 렌더러 | jsdom+napi canvas로 렌더, 시드 결정성, 프레임 차이 |
| `glsl-shaders` | ShaderToy식 셰이더 10종 + 피드백 버퍼, 노이즈/SDF/레이마칭 레퍼런스, 포팅 가이드 | glslangValidator(ES1.00/3.00) + headless-gl 렌더 |
| `threejs` | 단일 HTML three.js 예제 6종 + 템플릿 | three 0.162로 headless 렌더, r187 API는 정적 검사만 |
| `generative-algorithms` | 플로우필드, 반응확산, L-system, 보로노이, 서클 패킹, DLA, 보이드 등 15종 | Python 렌더 19개 + JS 스니펫 20개 테스트 |
| `plotter-svg` | 플로터용 SVG 라이브러리, 펜 이동 최적화, 예제 6종 | 셀프테스트 18/18, 펜업 거리 53.6–95.5% 절감 |
| `projection-mapping` | 코너핀(호모그래피, CSS matrix3d), 테이블 cm 좌표 작업, 엣지 블렌딩, 그레이코드 캘리브레이션, 투사거리 계산 | 재투영 오차, 블렌드 합=1, 시뮬레이션 캘리브레이션 평균 0.66px, JS/Python 일치 |
| `touchdesigner` | TD 네트워크를 만드는 Python 빌더 스크립트 4종, GLSL TOP | 문법 + 엄격한 목(mock) API 검사만 (TD 실행 안 함) |
| `native-frameworks` | Processing, openFrameworks, nannou | Processing은 파서 검사, oF 컴파일 안 함, nannou는 선택 |
| `audio-reactive` | FFT 밴드, 온셋, 비트 동기 렌더, 뮤직비디오 | 120BPM 합성음에서 온셋 정밀도 1.000 / 재현율 0.972, MP4 생성 |
| `computer-vision-input` | 웹캠, MediaPipe/ml5 추적, 배경차분, 옵티컬플로, 호모그래피 | 합성 영상 기준 추적 평균 오차 0.18px, 플로 0.003px, 호모그래피 1.59px |
| `sound-and-livecoding` | Tone.js, Web Audio, Strudel, Hydra, SuperCollider | Strudel 26/26, Hydra 셰이더 컴파일, Tone.js 타이밍 3.06ms 이내 |
| `export-and-delivery` | 프레임→MP4/WebM/GIF/ProRes, 루프 이음새 검사, 인쇄 해상도 | ffmpeg 인코딩 후 ffprobe로 코덱·프레임 수 확인 |

## 테스트하지 못한 것 / Not tested
- 실제 브라우저 (이 환경에서 Chromium 다운로드가 막혀 있어 jsdom·headless-gl로 대신 확인)
- 실제 프로젝터와 카메라, TouchDesigner·openFrameworks 실행, MadMapper/Resolume 프로젝트 파일
- vpype(플로터 CLI)와 SuperCollider 실행: 설치가 이 환경에서 허용되지 않아 명령만 문서화
- three.js 최신(r187)은 WebGL2가 필요해 헤드리스 렌더는 0.162로 대신

## 구조 / Layout
```
.claude-plugin/   plugin.json, marketplace.json, icon.png
skills/<name>/    SKILL.md, references/, examples/, templates/, scripts/verify.sh
scripts/          setup.sh, verify-all.sh, check_image.py
gallery/          렌더 결과 (verify.sh가 다시 만듦)
```
새 스킬 규칙은 [CONTRIBUTING.md](CONTRIBUTING.md). 각 스킬의 `references/sources.md`에는 실제로 열어 본 출처만 적었습니다.

## License
MIT

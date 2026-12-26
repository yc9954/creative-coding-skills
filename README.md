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
claude plugin marketplace add yc9954/creative-coding-skills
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
Node 20+, Python 3.10+, g++ (아두이노 프레이밍 호스트 테스트). 리눅스 서버에서 WebGL 렌더링은 `xvfb-run`이 필요합니다.
Blender(bpy) 예제는 Python 3.13 가상환경에 `pip install bpy`가 있을 때만 돌고, 없으면 SKIPPED로 표시됩니다.

## 스킬 / Skills

마지막 전체 검증(2026-12-21): 검사가 있는 스킬 23개 모두 PASS(허브 스킬 creative-coding은 문서만 있음), 갤러리 PNG 436장. 앱·브라우저·장치가 필요한 부분은 SKIPPED로 따로 표시됩니다.


| 스킬 | 내용 | 검증 방법 (이 레포에서 실제로 돌린 것) |
|---|---|---|
| `creative-coding` | 시작점. 매체 선택, 공통 작업 흐름(컨셉→파라미터→시드→렌더→확인→납품), 취향 규칙 | 문서만 |
| `p5js` | p5.js 2.x 스케치 5종 + WEBGL 조명·셰이더 훅·GPU 반응-확산 예제 + 시드 뷰어 템플릿, 2D·WEBGL 헤드리스 렌더러 | jsdom+napi canvas로 렌더, 시드 결정성, 프레임 차이, WEBGL 픽셀 검사 9개(headless-gl) |
| `glsl-shaders` | ShaderToy식 셰이더 14종(Mandelbulb, 패스 트레이서, Kuwahara 유화풍 필터, XDoG 선화 포함) + 피드백 버퍼, 노이즈/SDF/레이마칭 레퍼런스, 포팅 가이드 | glslangValidator(ES1.00/3.00) + headless-gl 렌더 |
| `threejs` | 단일 HTML three.js 예제 9종(곡선·튜브·굵은 선, MarchingCubes 메타볼, 경로 추적 점진 누적 포함) + 템플릿 | three 0.162로 headless 렌더, r187 API는 정적 검사만, 곡선·튜브·Line2·레이캐스트 검사 6개, MarchingCubes 검사 6개, 점진 누적 검사 7개 |
| `generative-algorithms` | 플로우필드, 반응확산, L-system, 보로노이, 서클 패킹, DLA, 보이드, 피지룸(점균류) 네트워크, Lenia(연속 셀룰러 오토마타), 수력 침식 지형, 파티클 라이프, 클라드니 도형, 쌍곡 타일링, 포토모자이크, 푸리에 원 그리기(에피사이클)·스피로그래프, 슈퍼포뮬라(2D·3D 슈퍼셰이프), 하모노그래프, 스트링 아트(실 초상화), 이슬람 별 문양, 모래더미(샌드파일), 펜로즈 타일링, 드래곤 곡선, 공간 채움 곡선, 마칭 스퀘어, 3D 등치면 메시(마칭 테트라헤드라, 서피스 네츠, 듀얼 컨투어링), 종이 마블링(잉크 방울·빗질 변환), 랭턴의 개미, 마우러 장미, 거울 곡선(콜람·소나·켈트 매듭), IFS·프랙탈 플레임, 탈출 시간 프랙탈(만델브로·쥘리아·버닝십·뉴턴), 아폴로니안 개스킷, 기요셰(지폐 보안 문양), 잎차례(황금각·피보나치 구), 왕 타일·오토타일, 옵아트·모아레, 랜덤 워크·윌슨 미로, 벽지군(평면 대칭 17가지), 도메인 컬러링(복소함수), 토러스 매듭·튜브, 진화 아트(유전 알고리즘), 프리즈군(띠 무늬 대칭 7가지), 자기 회피 보행(피벗 알고리즘), 리사주 매듭(알렉산더 다항식), 소수 나선(울람·색스), 직조 드래프트(능직·주자직·하운즈투스), 아이소메트릭(2:1 픽셀아트·복셀), 로제트군·만화경(만다라 대칭), 프랙탈 차원(박스 카운팅), 퍼콜레이션(침투 클러스터), 히토메자시(사시코 자수), 로렌츠 끌개(카오스 흐름), 원 반전(슈타이너·파푸스 사슬), 정수 수열 그림(레카만·투에-모스·콜라츠), 드로스테 효과(에셔 소용돌이), 쇼트키 군(인드라의 진주), 뢰슬러·토마스 끌개, 에농·표준 사상(카오스 지도), 이케다 사상(광학 공진기 끌개), 할보르센·아이자와 끌개 등 | Python 렌더 + JS 스니펫 20개 테스트, 피지룸 모델 자체 검사 10개, Lenia 검사 10개, 침식 검사 10개, 파티클 라이프 검사 10개, 클라드니 검사 10개, 쌍곡 타일링 검사 10개, 포토모자이크 검사 10개, 푸리에 에피사이클 검사 12개, 슈퍼포뮬라 검사 12개, 하모노그래프 검사 10개, 스트링 아트 검사 11개, 이슬람 별 문양 검사 11개, 모래더미 검사 11개, 펜로즈 타일링 검사 11개, 드래곤 곡선 검사 11개, 공간 채움 곡선 검사 11개, 마칭 스퀘어 검사 11개, 랭턴의 개미 검사 11개, 마우러 장미 검사 11개, 거울 곡선 검사 11개, IFS·프랙탈 플레임 검사 11개, 탈출 시간 프랙탈 검사 11개, 아폴로니안 개스킷 검사 11개, 기요셰 검사 11개, 잎차례 검사 11개, 왕 타일 검사 11개, 옵아트·모아레 검사 11개, 랜덤 워크 검사 11개, 벽지군 검사 11개, 도메인 컬러링 검사 11개, 토러스 매듭 검사 11개, 진화 아트 검사 11개, 프리즈군 검사 9개, 자기 회피 보행 검사 11개, 리사주 매듭 검사 11개, 소수 나선 검사 11개, 직조 드래프트 검사 11개, 아이소메트릭 검사 11개, 로제트·만화경 검사 11개, 프랙탈 차원 검사 11개, 퍼콜레이션 검사 11개, 히토메자시 검사 11개, 로렌츠 끌개 검사 12개, 원 반전 검사 13개, 정수 수열 검사 12개, 드로스테 검사 11개, 쇼트키 군 검사 12개, 뢰슬러·토마스 끌개 검사 12개, 에농·표준 사상 검사 13개, 이케다 사상 검사 11개, 할보르센·아이자와 검사 11개 |
| `plotter-svg` | 플로터용 SVG 라이브러리, 펜 이동 최적화, 예제 9종(TSP 아트 한붓그리기, 3D 장면 은선 제거, Rutt-Etra 스캔라인·나선 스퀴글 포함) | 셀프테스트 18/18, TSP 아트 검사 11개, 3D 은선 검사 6개, 이미지→선 검사 9개, 펜업 거리 53.6–95.5% 절감 |
| `projection-mapping` | 코너핀(호모그래피, CSS matrix3d), 테이블 cm 좌표 작업, 엣지 블렌딩, 그레이코드 캘리브레이션, 투사거리 계산, MadMapper·Resolume식 메시 워프(원근 코너, 리니어·베지어 점) | 재투영 오차, 블렌드 합=1, 시뮬레이션 캘리브레이션 평균 0.66px, JS/Python 일치, 메시 워프 검사 13개 |
| `touchdesigner` | TD 네트워크를 만드는 Python 빌더 스크립트 4종, GLSL TOP | 문법 + 엄격한 목(mock) API 검사만 (TD 실행 안 함) |
| `native-frameworks` | Processing, openFrameworks, nannou, Cinder, NAP, C4 | Processing Java 스케치 11/11, .pde 2개 컴파일·실행(P2D 포함), P3D 7/7, 셰이더 5/5, Cinder식 타임라인 Python 모델 10/10, NAP식 데이터·씬 모델 11/11, C4(iOS)식 도형·애니메이션 모델 11/11, oF·Cinder C++ 컴파일 안 함, nannou 헤드리스 렌더 14/14(첫 빌드가 길어 선택 실행) |
| `audio-reactive` | FFT 밴드, 온셋, 비트 동기 렌더, 뮤직비디오, 음높이 추적(YIN, HMM 기반 pYIN)과 음정→색 매핑, 크로마·조성·코드 추정과 화성→색 매핑 | 120BPM 합성음에서 온셋 정밀도 1.000 / 재현율 0.972, MP4 생성, YIN 검사 10개, 화성 검사 10개 |
| `computer-vision-input` | 웹캠, MediaPipe/ml5 추적, 배경차분, 옵티컬플로, 호모그래피, 슬릿 스캔·시간 변위, 심 카빙(내용 인식 크기 조절), Leap Motion(Ultraleap)식 손 데이터 모델 | 합성 영상 기준 추적 평균 오차 0.18px, 플로 0.003px, 호모그래피 1.59px, 슬릿 스캔 검사 10개, 심 카빙 검사 10개, Leap식 손 모델 검사 15개 |
| `sound-and-livecoding` | Tone.js, Web Audio, Strudel, TidalCycles, Hydra, SuperCollider, Sonic Pi, 오실로스코프 뮤직(스테레오로 그리기), 셰퍼드 음·리세 글리산도(끝없이 올라가는 소리), 카플러스-스트롱 현 합성, FM 합성(초우닝), 그래뉼러 합성, 가산 합성, 무그 래더 필터, 인공 잔향(FDN), 채널 보코더, 모달 합성(막대·북), 위상 보코더(시간 늘이기·피치 변경), 상태변수 필터(SVF), 앨리어싱 줄이기(PolyBLEP·ADAA) | Strudel 26/26, Hydra 헤드리스 렌더 7/7, Tone.js 타이밍 3.06ms 이내, Sonic Pi 헤드리스 서버 녹음 측정, Tidal과 Strudel 패턴 비교 18건, 오실로스코프 뮤직 신호 검사 10개, 셰퍼드 음 검사 10개, 카플러스-스트롱 검사 11개, FM 합성 검사 10개, 그래뉼러 합성 검사 12개, 가산 합성 검사 11개, 무그 래더 검사 12개, 잔향 검사 12개, 보코더 검사 9개, 모달 합성 검사 11개, 위상 보코더 검사 10개, 상태변수 필터 검사 10개, 앨리어싱 검사 11개 |
| `export-and-delivery` | 프레임→MP4/WebM/GIF/ProRes, 루프 이음새 검사, 인쇄 해상도 | ffmpeg 인코딩 후 ffprobe로 코덱·프레임 수 확인 |
| `webgpu-wgsl` | WebGPU 캔버스 설정, WGSL 컴퓨트(파티클, 보이드, 반응확산, 라이프 게임, prefix sum) | Tint로 WGSL 8개 검증(잘못된 4개 거부 확인), Dawn으로 실행해 CPU 결과와 비교 |
| `web-3d-engines-and-dcc` | OGL, regl, twgl, Babylon.js, PlayCanvas(glTF 불러오기·내보내기), Blender bpy(지오메트리 노드), 3D 가우시안 스플래팅 렌더러, Unity/Godot 안내 | 헤드리스 렌더, Babylon NullEngine 10개 검사, bpy 지오메트리 노드 + Cycles 렌더, Unity 엔진 규칙 Python 모델 12/12, 가우시안 스플래팅 검사 10개 |
| `web-2d-and-cad` | canvas-sketch, Paper.js 불리언, Two.js, Zdog, Rough.js, 터틀, tixy, Maker.js·JSCAD 제작용 CAD | 불리언 면적 오차 4e-4 이내, DXF 출력, STL 수밀성 검사 |
| `web-motion-ui` | 웹사이트 모션 UI: 텍스트 애니메이션, 커서, 스크롤, 배경 셰이더, 컴포넌트 (React Bits 계열을 직접 구현) | 22개 모듈 컴파일, 스프링이 Motion과 3.1e-3 이내, 컴포넌트 15종 SSR, jsdom 인터랙션 13개, 셰이더 10개 렌더 |
| `data-art` | D3, Observable Plot, Vega-Lite, 지도·지구본, 트리맵·생키·코드 다이어그램, 스티플링 | 레이아웃을 숫자로 검사 (원 912개 겹침 0, 생키 유량 보존 등) |
| `typography-and-textmode` | opentype.js 글꼴 윤곽, 가변 폰트, 키네틱 타입, ASCII, 디더링, 하프톤, 픽셀 아트, 워드 클라우드 | 디더 평균 밝기 보존, ASCII 상관 0.891, TIC-80 팔레트 제약, 워드 클라우드 검사 11개 |
| `physics-simulation` | Verlet 로프·천, 소프트바디, 스프링, 유체, n체, matter-js, 이중 진자(카오스), 자석 진자(프랙탈 끌림 영역) | 에너지 드리프트(Euler/Verlet/RK4 비교), 천 변형률, 유체 발산 ~2e-14, 이중 진자 검사 11개, 자석 진자 검사 12개 |
| `creative-ml` | CPPN, 신경 세포 자동자(NCA), 잠재공간 slerp, 오토인코더, TF.js, 오프라인 OCR, DTW 제스처 인식 | NCA 학습·재생 확인, TF.js와 numpy 결과 3e-6 이내, Tesseract.js OCR 정답 대조, DTW 스트림 제스처 6/6 검출 |
| `xr-and-spatial` | WebXR VR/AR, A-Frame, MindAR, 360·돔 영상 변환, VR180, 공간 음향, 앰비소닉스·VBAP | 등장방형↔큐브맵 왕복 오차 0.42/255, 돔마스터, 스테레오 깊이, 앰비소닉스 rE 폭 45° |
| `physical-computing` | 아두이노·ESP32·라즈베리파이(gpiozero), XOD 비주얼 패치, 시리얼 프레이밍(COBS/SLIP/CRC), OSC, MIDI 파일, Art-Net·sACN DMX, 쇼 타임코드(SMPTE LTC·MTC), LED 매핑과 전력 계산, 센서 스무딩, Teensy 오디오 패치 설계, Makey Makey식 터치→키 입력 모델 | python-osc·mido와 바이트 비교, COBS 공식 테스트 벡터, g++로 아두이노 코드 호스트 테스트, 우노용 컴파일 후 simavr 시뮬레이션에서 시리얼 프레임 검사, XOD 패치를 C++로 변환해 같은 방식으로 PWM·LED 검사, gpiozero 모의 핀으로 타이밍 검사, LTC 인코더·디코더를 libltc와 비트 단위 교차 검증, Teensy 오디오 블록 엔진으로 AudioMemory 크기 측정, Makey Makey식 이동 창 평균·임계값 14개 검사 |
| `visual-programming-and-av-tools` | VJ용 ISF 셰이더(Resolume, VDMX), Pure Data 패치 생성, Max·vvvv 등 안내, TiXL식 풀 평가·더티 플래그 엔진, Isadora식 씬 쇼 엔진, Notch식 JS 노드·노출 파라미터 모델, vvvv식 스프레드·루프 영역, Spout식 프로세스 간 프레임 공유(공유 메모리), KlakMath식 해시 난수·스프링 트윈, Quartz Composer식 공급자·처리기·소비자 평가, 라이브코딩 언어, Syphon/Spout/NDI, OSCQuery 파라미터 공개, NodeBox식 리스트 매칭 노드 네트워크, Max .maxpat 패치 생성, cables.gl식 트리거·값 포트 패치, Vuo식 이벤트 흐름(벽·문·트리거) | ISF를 GLSL로 변환해 렌더, Pd 패치 연결 검사, Csound·ChucK·Glicol 오프라인 렌더 측정, OSCQuery 호스트를 HTTP·OSC·웹소켓으로 검사, 리스트 매칭 실행 횟수 검사, 생성한 .maxpat을 실제 Max 파일의 입출력 개수와 대조하고 다시 읽어 소리 시뮬레이션, cables식 트리거 순서·값 전달 규칙 13개 검사, Vuo식 이벤트 규칙 10개 검사 |

## 커버리지와 매일 학습 / Coverage and daily learning
[docs/coverage.md](docs/coverage.md)는 awesome-creative-coding과 React Bits의 모든 카테고리를 어느 스킬이
담당하는지, 그리고 verified / partial / reference / gap 중 어디까지 확인됐는지 정리한 표입니다.
매일 새 기법을 하나씩 더하는 작업은 `daily-knowledge` 브랜치에 올라오고, 기록은
[docs/learning-log.md](docs/learning-log.md)에 쌓입니다. 표 맨 아래 Gap queue가 다음에 채울 순서입니다.

React Bits 코드는 MIT + Commons Clause라 재배포가 금지되어 있어, `web-motion-ui`에는 같은 종류의 효과를
직접 새로 구현했고 실제 React Bits 컴포넌트는 공식 CLI(`npx shadcn@latest add @react-bits/<Name>-TS-TW`)로
설치하도록 안내합니다.

## 테스트하지 못한 것 / Not tested
- 실제 브라우저 (이 환경에서 Chromium 다운로드가 막혀 있어 jsdom·headless-gl로 대신 확인)
- 실제 프로젝터와 카메라, TouchDesigner·openFrameworks 실행, MadMapper/Resolume 프로젝트 파일
- vpype(플로터 CLI)와 SuperCollider 실행: 설치가 이 환경에서 허용되지 않아 명령만 문서화
- three.js 최신(r187)은 WebGL2가 필요해 헤드리스 렌더는 0.162로 대신
- 실제 보드(아두이노 업로드; 우노 컴파일과 시뮬레이션은 검증), FastLED 스케치, DMX 조명, LED 스트립, 실제 MIDI/시리얼 장치
- WebXR·AR 페이지와 Pixi·Fabric 브라우저 페이지는 문법 검사만 (헤드셋·브라우저 없음, Pixi·Fabric은 Node 빌드로 실행)
- 물리 엔진의 관절·소프트 바디(Box2D, Planck, Rapier, cannon-es, Oimo, Ammo 강체는 Node에서 실행), diffusers/ComfyUI, Unity 프로젝트, Godot 4(Godot 3.5는 실행)
- 라이브코딩: Overtone은 코드 조각만, Tidal은 패턴 엔진만(소리 없음), Glicol은 브라우저 실시간 재생 없이 Rust 엔진 오프라인 렌더만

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

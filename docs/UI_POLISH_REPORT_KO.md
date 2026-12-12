# Kokage OS PR #23 GUI 최종 검증

2026-12-12 KST · [Draft PR #23](https://github.com/SEJIN0523/Kokage-OS/pull/23)

실제 1.0.11 설치 VM에서 업데이트 GUI의 관리자 인증, 즐겨찾기, 휴지통 복원, 대량 파일 목록, 전체 세션 유휴 측정을 확인했다. 검토 대상 패키지와 원본 디자인이 일치하는 코드 범위를 고정했다. PR은 draft이며 병합과 공개 배포는 오너 승인 대기다.

- 기준선 `0be095c43f5c15585ffc5bc59e9115c44c3f668b`, 설치 검증한 패키지 소스 `293f5d27ba259f364214bdd1ff83d301f34ed7ce`, 제품 코드가 같은 CI head `889535f369d886f4483b64be5a8af356c4a80745`.
- 검토용 후보 `kokage-desktop_1.0.11+pr23.293f5d27ba25_amd64.deb`. SHA-256 `beefecf3bf3f32d1e58c2d6c2c49009c0002f5c3ca2f4c64e90fde9d1e60b468`.
- [Source checks](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48970317164), [Native UI checks](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48970312072), [Debian GUI polish](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48970312001) 통과.

## 핵심 변경과 원인

기존 Files fixture는 QApplication 팔레트와 PNG 저장 성공만 검사했다. 실제 하위 위젯에는 전체 창 QSS가 잡고 있던 초기 밝은 팔레트가 남았다. 수정 전 앱의 Window/Base는 다크 `#0c1222/#131b2f`인데 viewport/입력은 `#ffffff`, toolbar는 `#efefef`였다.

수정 위치는 `native/kokage-style/kokage.cpp`이며, 공통 카드/설정 변경은 `native/kokage-ui/kit.cpp`와 `native/kokage-control/main.cpp`에 있다. Files용 전체 창 stylesheet를 제거하고 기존 QProxyStyle과 네이티브 geometry 설정을 사용한다. 사용자가 지정한 stylesheet는 지우지 않는다. 기존 단일 QFileSystemWatcher, 의미 색/토큰, 파일 엔진, Qt 액션/모델/탭/단축키를 유지했다. 새 watcher나 제품 상주 서비스는 없다.

`scripts/stage-design.py`는 QTermWidget6가 요구하는 ForegroundIntense/BackgroundIntense 누락을 보완한다. 기존 normal 역할 색을 그대로 재사용하며 새 디자인 색이나 폰트를 만들지 않았다. 기존 로그의 빈 색상/black fallback을 방지하는 리소스 수정이다.

테스트는 배경만 검사하지 않는다. 실제 geometry/DPR에 맞춘 빈 viewport/입력/toolbar ROI(5×5, 채널 오차4/255, 25점중24점 일치), 한국어 행의 실제 전경 픽셀(안티앨리어싱 허용32/255, 아이콘 제외, 최소8점)과 기대 전경·배경 대비4.5를 검사한다. 사진/아이콘 전체 평균 명도나 PNG 해시를 색상 합격 기준으로 사용하지 않는다.

## 실제 업데이트 GUI와 관리자 인증

- 같은 1.0.11과 후보 `.deb`를 저장소 도구 `scripts/apt-repo.sh`로 구성한 일회용 서명 APT 저장소를 사용했다. 설치 VM에서 전용 공개 키를 `Signed-By`로 지정하고 기존 LXQt Polkit/PAM으로 인증했다. 공식 저장소와 별개인 VM 스냅샷에서 수행했다.
- 실제 활성 X11 세션의 Control Center로 목록을 갱신했다. 인증 취소와 잘못된 암호는 `1.0.11` 및 업데이트 작업 기록을 보존했다. 정상 로그인 암호로 `org.kokage.update.install`을 승인해 후보 버전과 성공 기록을 대조했다. 표준 Polkit `.policy`, 업데이트 도우미 및 사용자 실행 파일의 해시가 일치했다.
- 업데이트 GUI에서 다시 시작을 요청했고 게스트의 재시작 신호를 확인했다. QEMU/WHPX가 리셋 뒤 `paused`에 머물러 같은 디스크를 다시 켰다. 새로운 boot ID, 후보 세션 로그인, 재시작 대기 해제 및 실제 Qt 플러그인 로드를 확인했다. 롤백에서도 관리자 인증을 거쳤고 1.0.11로 새로 부팅한 뒤 그래픽 로그인과 사용자 설정·복원 파일의 지문을 확인했다.

## T01~T32 검증표

| ID | 환경 | 판정과 확인 범위 |
| --- | --- | --- |
| T01 | Native UI CI / Debian SDK | **PASS**. Qt6 네이티브 빌드·링크와 Kokage 스타일 로드. |
| T02 | Native UI CI | **PASS**. 기존 공통 위젯과 반응형 카드·탐색 회귀. |
| T03 | Native UI CI / Debian SDK | **PASS**. Qt 액션·모델·선택 모드·단축키·탭 조작과 중복 삽입 방지. |
| T04 | 이전 기준 fixture / 설치 VM | **PASS**. 강화 검사가 원본 렌더 결함을 탐지했다. 원본 Dark 진입과 Light 복귀 결함을 설치 VM에서도 재현했다. |
| T05 | Debian SDK / 설치 VM | **PASS**. 배경·텍스트 픽셀 및 대비 검사와 대표 화면 직접 비교. 전체 디자인 승인 대기. |
| T06 | Debian SDK / 설치 VM | **PASS**. 1920×1080@1×와 3840×2160@2×의 패널 예약분 34·68px, 논리 작업영역 1920×1046. 분수 배율과 실기기 검증 대기. |
| T07 | Debian SDK | **PASS**. 1×/2×에서 두 탭·현재 경로·선택 상태를 유지하며 Light/Dark 20회 전환. |
| T08 | Native UI CI / 설치 VM | **부분 확인**. 샘플 13개 설정 화면과 설치 VM의 기본 12페이지 표시, 업데이트 페이지의 실제 관리자 인증·설치·복구. 다른 설정 변경 조합은 검증 대기. |
| T09 | Debian SDK | **부분 확인**. 700×520 시스템 페이지에서 PageDown·휠로 하단 접근. 전체 페이지의 모든 포커스 이동은 검증 대기. |
| T10 | Debian SDK / 설치 VM | **PASS**. 실제 Files Light 목록·도구 모음·경로·텍스트. |
| T11 | Debian SDK / 설치 VM | **PASS**. 실제 Files Dark 목록·도구 모음·경로·텍스트. |
| T12 | Debian SDK / 설치 VM | **PASS**. 새 Dark 프로세스, 열린 창과 탭, 반대 테마 복귀. |
| T13 | 설치 VM | **PASS**. 현재 폴더 즐겨찾기 추가, 창을 닫아 다시 연 뒤 이용, 제거 뒤 원래 폴더 보존. |
| T14 | 설치 VM의 `934adb3` 후보 | **PASS**. 64 MiB 가상 USB를 Files에서 마운트하고 일반 권한으로 해제. |
| T15 | Debian SDK / 설치 VM | **부분 확인**. Ctrl+T/W, 한글 경로, 탭·선택 상태 보존. 탭 순서 변경 전수는 검증 대기. |
| T16 | Debian SDK | **PASS**. 임시 파일 복사·이동·한글 이름 변경과 콘텐츠 SHA-256 대조. |
| T17 | Debian SDK / 설치 VM | **부분 확인**. 안전한 충돌 기본 취소, 이름을 바꿔 복사, 명시적 덮어쓰기. 휴지통으로 이동 후 복원한 파일의 SHA-256 일치. 대용량 작업의 진행 중 취소는 검증 대기. |
| T18 | 설치 VM | **PASS**. 5,001개 상세 목록과 긴 한글 이름에서 Home·End 및 전체 선택. GUI 클립보드의 파일 URI 전부를 디스크 목록과 대조했다. 썸네일 전수는 검증 대기. |
| T19 | Debian SDK / 설치 VM | **부분 확인**. 컨텍스트 메뉴·파일 속성·접근 거부 오류. 열기·저장 대화상자의 모든 변형은 검증 대기. |
| T20 | Debian SDK / 설치 VM | **부분 확인**. QTerminal·LXImage 실행 및 테마 장면, LXImage 별도 캔버스 배경 기본값 확인. 두 앱 전체 기능은 검증 대기. |
| T21 | 설치 VM | **부분 확인**. 실제 패널·시작 메뉴·대표 트레이 장면 확인. 전체 팝업과 접근성 전수는 검증 대기. |
| T22 | 설치 VM | **PASS**. 실제 KWin X11 창 장식, LightDM 로그인과 잠금·인증 복귀. |
| T23 | Debian SDK | **부분 확인**. Azure·Sakura Light/Dark, 사용자 팔레트 보호. 모든 테마와 앱 조합은 검증 대기. |
| T24 | Debian SDK / 설치 VM | **부분 확인**. 한글 이름·경로·충돌 대화상자, 실제 Fcitx5 `한글` 입력과 파일 바이트 확인. 물리 입력기 조합은 검증 대기. |
| T25 | Debian SDK / 설치 VM | **PASS**. 실제 후보와 롤백 패키지 SHA-256, 허용 payload 차이, 설치된 표준 경로 Qt 플러그인 확인. |
| T26 | 설치 VM | **PASS**. 원본 1.0.11 ISO로 BIOS 새 설치 후 ext4 디스크 부팅·LightDM·LXQt/KWin 확인. 후보의 전달 단위는 업데이트 `.deb`다. |
| T27 | 설치 VM의 업데이트 GUI | **PASS**. 정확한 서명 후보 설치, 작업 기록, 다시 시작 명령과 같은 디스크의 새 부팅·로그인. 취소·오입력에서 기존 버전 보존. |
| T28 | 설치 VM의 업데이트 GUI | **PASS**. GUI에서 Polkit 인증 후 1.0.11 복구, 새 부팅·그래픽 로그인과 기존 설정·파일 보존. |
| T29 | 동일 QEMU/WHPX 설치 VM | **PASS · 측정 완료**. 세션 PSS 433.96 → 432.22 MiB, 게스트 유휴 CPU 0.075 → 0.025%. 각 10초×5회 중앙값. |
| T30 | 원본 대비 소스 / 설치 VM | **PASS**. 원본 디자인 자산과 전력·브라우저·부팅·인증 범위 확인. 설치 전후 표준 Polkit 정책과 업데이트 도우미 해시 대조. |
| T31 | 실제 맥북 | **BLOCKED**. 오너 승인과 물리 기기 검증 환경 필요. |
| T32 | 설치 VM의 업데이트 GUI / 격리 서명 APT | **PASS**. `Signed-By`를 적용한 격리 저장소와 실제 LXQt Polkit/PAM에서 취소·암호 거부·정상 설치·롤백 인증을 확인했다. 공개 저장소 승인과 전달은 대기. |

## 전체 세션 유휴 성능

QEMU/WHPX에서 동일 디스크와 4 vCPU·8 GiB·1920×1080@1× 조건을 사용했다. 각 버전의 디스크 부팅 후 LXQt/KWin X11에 로그인하고 25초 안정화 뒤 10초씩 5회 측정했다. PSS와 vCPU 사용률은 각각 중앙값이다.

| 지표 | 1.0.11 | 후보 |
| --- | ---: | ---: |
| 세션 PSS (QA 계정 프로세스와 Xorg) | 433.96 MiB | 432.22 MiB |
| 전체 게스트 프로세스 PSS | 486.87 MiB | 485.53 MiB |
| 게스트 RAM 사용량 (MemTotal − MemAvailable) | 657.27 MiB | 656.95 MiB |
| 게스트 전체 vCPU 사용률 | 0.075 % | 0.025 % |

게스트 전체 프로세스 PSS는 root에서 읽을 수 있는 `smaps_rollup`의 합이다. CPU는 게스트 `/proc/stat`에서 idle과 iowait를 제외한 사용률이다. 측정 범위는 짧은 VM 유휴 구간이다. 실기기의 전력·발열과 장기 추이는 별도 검증 항목이다.

## 검증 기록과 승인 범위

직접 받은 [원본 1.0.11 ISO](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48899493535/artifacts/16584762222), [최종 Debian GUI ZIP](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48970312001/artifacts/16615370646), [Native UI 캡처](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48970312072/artifacts/16614399374)의 SHA-256을 대조했다. 패키지, 화면 원본, 두 버전의 유휴 표본 및 Polkit 로그를 승인용 로컬 묶음에 보존했다.

오너 승인 대기 항목은 공개 서명 저장소 게시, 병합, 물리 맥북 검증이다. 분수 배율, 전체 접근성, 대량 파일 작업 취소와 설정 전수 확인 범위는 위 표를 따른다. [이전 단계의 상세 근거](https://github.com/SEJIN0523/Kokage-OS/blob/889535f369d886f4483b64be5a8af356c4a80745/docs/UI_POLISH_REPORT_KO.md)

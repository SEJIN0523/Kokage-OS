# Kokage GUI Polish — Phase A/B 및 부분 후보 검증

상태 **로컬 설치 VM 부분 검증 완료**. 최신 캡처 접근 차단 해소와 직접 시각 검토를 확인했다. 전체 디자인 승인과 공개 배포 판정은 오너 검토가 필요하다.

- PR: [#23](https://github.com/SEJIN0523/Kokage-OS/pull/23), open/draft.
- Base SHA / 공통 조상: `0be095c43f5c15585ffc5bc59e9115c44c3f668b` (`feat/macbook-low-heat-1.0.11`).
- 클라우드 검증 후보 SHA: `934adb374317f8bf046dc658eb6f73782bf60ff5`. 후행 문서 커밋은 이 코드 검증 SHA와 구분한다.
- 클라우드 실행: [48962858879](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48962858879). `PASS, 2026-12-12 19:23:18~19:26:55 KST (UTC 10:23:18~10:26:55)`.
- 수행 환경: 공개 GitHub 표준 Ubuntu24.04 러너. Ubuntu/Qt6.4.2 네이티브 검사와 Debian13 컨테이너/Qt6.8.2/Xvfb/Openbox 실제 앱 검사를 구분했다. 전체 Kokage 설치 VM 또는 맥북 결과가 아니다.
- Debian 실제 앱: PCManFM-Qt2.1.0-2, QTerminal2.1.0-1, LXImage-Qt2.1.1-1. 상세 설치 버전은 `debian/packages.tsv`.
- 배포 상태: **미병합 / 미배포**. main, 공개 APT/Release, 공식 버전, 오너의 맥북은 변경하지 않았다.

## 핵심 변경과 원인

기존 Files fixture는 QApplication 팔레트와 PNG 저장 성공만 검사했다. 실제 하위 위젯에는 전체 창 QSS가 잡고 있던 초기 밝은 팔레트가 남았다. 수정 전 앱의 Window/Base는 다크 `#0c1222/#131b2f`인데 viewport/입력은 `#ffffff`, toolbar는 `#efefef`였다.

수정 위치는 `native/kokage-style/kokage.cpp`이며, 공통 카드/설정 변경은 `native/kokage-ui/kit.cpp`와 `native/kokage-control/main.cpp`에 있다. Files용 전체 창 stylesheet를 제거하고 기존 QProxyStyle과 네이티브 geometry 설정을 사용한다. 사용자가 지정한 stylesheet는 지우지 않는다. 기존 단일 QFileSystemWatcher, 의미 색/토큰, 파일 엔진, Qt 액션/모델/탭/단축키를 유지했다. 새 watcher나 제품 상주 서비스는 없다.

`scripts/stage-design.py`는 QTermWidget6가 요구하는 ForegroundIntense/BackgroundIntense 누락을 보완한다. 기존 normal 역할 색을 그대로 재사용하며 새 디자인 색이나 폰트를 만들지 않았다. 기존 로그의 빈 색상/black fallback을 방지하는 리소스 수정이다.

테스트는 배경만 검사하지 않는다. 실제 geometry/DPR에 맞춘 빈 viewport/입력/toolbar ROI(5×5, 채널 오차4/255, 25점중24점 일치), 한국어 행의 실제 전경 픽셀(안티앨리어싱 허용32/255, 아이콘 제외, 최소8점)과 기대 전경·배경 대비4.5를 검사한다. 사진/아이콘 전체 평균 명도나 PNG 해시를 색상 합격 기준으로 사용하지 않는다.

## 수정 전 실패와 수정 후 근거

| 항목 | 기준선/이전 관측 | 후보/최신 관측 | 판정과 범위 |
|---|---|---|---|
| fixture 다크 | e511 첨부 PNG에 넓은 흰 영역. 강화 검사5b9e771/[48956816815](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48956816815) exit10 | aec1e1d/[48957013458](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48957013458) 및 강화7ce2c7f/[48960293979](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48960293979) PASS | 기존 실패 기록 보존. 이후 foreground/custom 검사도 PASS |
| 실제 PCManFM Light/Dark | 같은 SDK에 실제1.0.11 패키지를 설치한 비교 자료를 별도 캡처 | 후보의 실제 프로세스/단일 Kokage 액션/배경·글자 ROI 검사 | 원본은 초기 Light #ffffff 및 Dark #131b2f는 일치했으나 Light 복귀 snapshot에서 #131b2f 잔존(두 DPR). 이는 테마 marker 적용 직후 관측이며 장기 잔존 시간은 측정하지 않았다. 후보는 모든 전환 시 검사 PASS; 자동 렌더 검증과 직접 시각 승인 분리 |
| 창 유지/양방향 전환 | 기존 fixture 검사는 상태 비교 부족 | 새 다크 프로세스, 두 탭/현재 탭/경로/선택행을 유지한20회 전환(10왕복), Sakura 및 Azure 복귀 | PASS(두 DPR; 자동 상태 비교) |
| HiDPI | 기존 offscreen1x776×640/2x752×680: 동등 비교 아님 | 물리1440×900@1 및2880×1800@2 → 양쪽 논리 available1440×900, client960×640 단언 | PASS(실제 geometry/DPR 자동 단언); 전체 KWin/Retina 실기기 아님 |
| 작은 설정 창 | 하단 실제 접근 미검증 | 실제 Control Center sample-data 시스템 페이지700×520에서 PageDown 하단 도달/마우스휠 복귀 | PASS(두 DPR); 다른 페이지/실제 설정 쓰기는 별도 |
| 파일 조작 | 이전 자동 fixture는 실제 파일 I/O가 아님 | 실제 PCManFM 키 입력/URI clipboard/파일 생성 결과로 복사·이동·한글 이름 변경·충돌 취소 검사, 바이트 SHA 비교 | PASS(두 DPR); 휴지통/권한/큰 목록 등은 미검증 |
| 기본 Qt 앱 | QTerminal 빈 intense 색 역할 경고 | QTerminal/LXImage 실제 실행·Light/Dark 캡처, terminal 역할 값 일치 검사 | PASS(실행·캡처 범위); 앱별 전체 기능 승인은 아님 |
| 패키지 | 원본1.0.11 패키지 | `1.0.11+pr23.934adb374317` 후보, payload 차이 검사, 실제 표준 설치 경로 Qt 플러그인 probe, local 업그레이드/복구와 프로필 지문 보존 | PASS(local Debian 격리 범위); 서명 APT/설치 VM 결과 아님 |

### 테스트 준비 실패의 분리

누락된 stage marker/Git 도구/checkout UID 경계, xclip 데몬 출력 파이프, 경로 paste에 의한 파일 clipboard 덮어쓰기, 헤더와 파일 Base 역할 혼동은 QA 준비/호출 오류로 수정하고 재실행했다. 실패 기록을 제품 PASS로 바꾸거나 삭제하지 않았다.

Control Center의 Ctrl+End 실패는 Qt6.8.2의 실제 지원 키와 다른 테스트 가정이었다. [공식 QAbstractScrollArea 구현](https://github.com/qt/qtbase/blob/v6.8.2/src/widgets/widgets/qabstractscrollarea.cpp#L1194)은 PageUp/PageDown 및 방향키를 처리하고 다른 키를 무시한다. 지원 키로 하단 도달을 계속 검사하며 필수 접근성 조건을 없애지 않았다.

패키지 probe의134는 `libqxcb.so` 로드 뒤 X display:99 접속 실패였다. 비특권qa/격리 HOME/별도 인증된Xvfb:147로 통일해 해결했다. `-ac` 등 X 인증 우회는 사용하지 않았다. 실제 탭 보존 검사는 새 탭의 위치를 임의 index1로 가정하지 않고 전환 전 관측한 순서/현재 탭을 비교한다.

## T01~T32 추적

실행/검증 일시 및 SHA: 아래 Debian 행의 공통 근거는 2026-12-12 19:23:18~19:26:55 KST / `934adb374317f8bf046dc658eb6f73782bf60ff5` / run48962858879이다. Ubuntu fixture는 별도 명시한 run48960293979 / 7ce2c7f (2026-12-12 18:57:59 KST 종료)이며 최종 Debian의 설치 경로 probe도 같은 fixture를 다시 실행했다. 역사적 실패 행은 해당 행의 SHA/run을 따른다.

PASS는 아래에 명시한 하위 범위에만 해당한다. 미실행 기능을 N/A나 PASS로 바꾸지 않는다. PNG 수를 테스트 수로 집계하지 않는다. 최종 manifest는 DPR별6개 검사 그룹×2=12개 그룹 PASS이며 서로 여러 T항목을 포함하므로 이를 T01~T32 전체 통과 수로 환산하지 않는다. local 패키지/fixture/성능은 별도 근거다.

| ID | 환경/범위 | 결과 및 한계 |
|---|---|---|
|T01|UbuntuQt6.4.2 + DebianQt6.8.2|native 컴파일/링크/실제 스타일 적용 PASS|
|T02|fixture|공통 UI Kit 기존/반응형 회귀 PASS|
|T03|fixture|액션/모델/선택 모드/단축키/탭 닫기/중복 삽입 보존 PASS|
|T04|수정 전 fixture|강화 배경 검사가 알려진 실패를 탐지함. 원본 실행은 FAIL(exit10), 탐지 검증은 PASS|
|T05|fixture + 실제 앱|배경·전경/텍스트·기대 대비 자동 렌더 PASS. 기존 최신 캡처와 로컬 설치 세션에서 대표 장면 직접 검토|
|T06|Xvfb1x/2x|동등 논리 작업영역/client 크기 PASS. fractional/실기기는 NOT TESTED|
|T07|fixture + PCManFM|반복 show/hide/중복 및20회 테마 전환 상태 보존 PASS(두 DPR; 자동 상태 비교)|
|T08|실제 Control Center, sample-data|실제 프로세스 실행/기존13페이지·상태 캡처/샘플 격리 검사는 PASS 이력. 실제 설정 backend 쓰기/모든 페이지 조작은 NOT TESTED|
|T09|Control Center700×520|시스템 페이지 키보드 하단·휠 PASS. 모든 페이지/모든 초점 대상은 NOT TESTED|
|T10|실제 PCManFM|Light 자동 배경/텍스트/스타일 PASS|
|T11|실제 PCManFM|Dark 자동 배경/텍스트/스타일 PASS. 대표 장면 직접 검토 완료|
|T12|실제 PCManFM|열린 창/새 탭/새 다크 프로세스/반대 테마 복귀 PASS|
|T13|sidebar/북마크|실제 앱 화면에 sidebar 포함. 북마크 추가/제거/재실행 의미 검증 NOT TESTED|
|T14|테스트 볼륨|NOT TESTED — VM 장치 검증 미실행|
|T15|실제 탭/경로|Ctrl+T/W, 한글 경로, 탭/선택 상태 보존 PASS. 탭 순서 변경 등은 NOT TESTED|
|T16|실제 임시 데이터|복사/이동/한글 이름 변경 및 바이트 무결성 PASS|
|T17|실제 충돌 대화상자|Escape 취소 시 양쪽 내용 보존 PASS. 휴지통/복원/권한 거부/진행 취소는 NOT TESTED|
|T18|실제 목록|상세 목록 렌더/선택 범위 PASS. 아이콘/썸네일/1000개 이상 목록 조작은 NOT TESTED|
|T19|메뉴/속성|실제 컨텍스트 메뉴/속성 캡처 실행. 직접 시각 승인/열기·저장·오류 대화상자는 NOT TESTED|
|T20|QTerminal/LXImage|실제 실행 및 테마 캡처 PASS. 두 앱 전체 기능은 NOT TESTED|
|T21|패널/메뉴/트레이|NOT TESTED — 전체 Kokage 세션 아님|
|T22|KWin/창 장식|NOT TESTED — SDK는Openbox, KWin 변경 없음|
|T23|팔레트/테마|대표 Sakura Light/Dark 및 Azure 복귀, 커스텀 팔레트 보호 PASS. 모든 테마×앱 전수 아님|
|T24|한글/IME|한글 파일명/경로/행 렌더 PASS. Qt IME commit 입력 이벤트이며 Fcitx/실기기 IME 전체 검증은 NOT TESTED|
|T25|Debian 패키지|원본 payload 보존·허용 리소스 차이·설치된 표준 경로 플러그인 PASS(local Debian 격리 범위)|
|T26|신규 설치/로그인|NOT TESTED — 새 ISO/설치 VM 미실행|
|T27|버전 간 업데이트|local Debian 패키지 설치·실제QA 프로필/데이터 보존 PASS(local Debian 격리 범위). 설치 VM/서명 업데이트 GUI는 NOT TESTED|
|T28|복구|격리 container의1.0.11 복구/프로필 지문 PASS(local Debian 격리 범위). 실제 VM 세션 복구는 NOT TESTED|
|T29|동일 SDK5회 교차 실행|앱 첫 창 매핑/PSS 측정. 아래 표. 전체 세션/idle CPU/wakeup/장기 메모리 추세는 NOT TESTED|
|T30|base0be 정적diff|열관리·브라우저·부트·커널/패키지 목록·인증·원본 디자인/폰트 변경 없음 PASS(정적 범위). 하드웨어 재검증 아님|
|T31|맥북 Retina/유휴/사용|BLOCKED — 오너 실기기 확인 필요, 이번 작업에서 변경하지 않음|
|T32|서명 업데이트 경로/UI|NOT TESTED — 공개 APT 게시 및 실제 업데이트 GUI 전달 미실행|

## 성능

| 지표 | 원본1.0.11 중앙값 | 후보 중앙값 | 차이 | 반복 수 | 해석 |
|---|---:|---:|---:|---:|---|
| Control 첫 창 매핑 ms |81.39|82.09|+0.70 (+0.86%)|각5|짧은 SDK 표본|
| PCManFM 첫 창 매핑 ms |210.07|208.96|-1.11 (-0.53%)|각5|짧은 SDK 표본|
| Control PSS KiB / MiB |40594 / 39.64|40820 / 39.86|+226KiB / +0.22MiB|각5|창 매핑 뒤1초|
| PCManFM PSS KiB / MiB |41286 / 40.32|39929 / 38.99|-1357KiB / -1.33MiB|각5|전체 OS 절감량 아님|
| 전체 세션 PSS / idle CPU / wakeup |NOT TESTED|NOT TESTED|—|0|전체 Kokage 세션 미실행|
| 전력 / 발열 / 팬 / ISO·설치 크기 |NOT TESTED|NOT TESTED|—|0|이번 UI 후보의 실기기/ISO 측정 없음|

Debian13/Xvfb/Openbox 동일 job에서 각 앱/variant당5회, 순서를 교차했다. warm filesystem의 새 프로세스 첫 관리 창 매핑 시간이며 내용 렌더 완료/완전 조작 가능 시간은 아니다. PSS는 창 매핑 뒤1초 표본, 기본 Qt 팔레트 조건이다. QA observer를 성능 프로세스에 주입하지 않았다. raw는 `package/performance.csv`, 집계/조건은 `package/performance.json`.

서로 다른 job의 절대 시간은 호스트·캐시/SDK 상태 때문에 직접 비교하지 않는다. 초기 Ubuntu3표본에서 약12% 창 매핑 지연 경고가 있었고, 대상 Debian5표본에서는 같은 수준의 악화가 지속 관측되지 않았다. 서로 다른 OS/Qt 환경이므로 이를 동일 조건의 해결률로 계산하지 않는다. 전체 OS 메모리/전력/발열/팬 효과를 주장하지 않는다.

## 후보 패키지와 전달

- 후보: `package/kokage-desktop_1.0.11+pr23.934adb374317_amd64.deb`.
- 원본 package baseline: run48899493535 / source0be095c / version1.0.11.
- 기존 `build-kokage-package.sh`를 사용했다. 원본 payload에 검토한 style/control ELF, 후보 release metadata 및Kokage terminal 색 역할 리소스만 overlay하고 `content-diff.json`에서 허용 밖 차이를 거부한다. QA observer/테스트 타이머는 제품 패키지에 들어가지 않는다.
- `package/SHA256SUMS`, `content-diff.json`, `profiles-before.json`, `plugin-load.log`, `update-report.txt`에 근거를 보존한다. 원본 before 두 프로필과 후보 after 두 프로필, 총4개의 실제 시험 프로필에서 파일 바이트/모드/심볼릭링크 대상을 설치·복구 후 비교했다. 빌드가 성공했지만 ZIP 다운로드가 막혀 여기서는 개별 deb SHA256 값을 직접 전사하지 못했다. 패키지를 사용할 때는 포함된 SHA256SUMS로 확인해야 한다.
- 재설치 없는 기존 `kokage-desktop` 전달 경로를 유지한다. 이것은 **검토용 local 패키지**이고 서명 저장소에 게시하지 않았다. 오너 기기의 업데이트 화면에 아직 전달되지 않는다. 새 스타일 라이브러리는 앱 재실행/재로그인 이후의 새 프로세스로 검증했다.
- 원본 1.0.11에서 local 후보 설치/복구의 범위를 전체 Kokage 설치/부팅/PAM/절전/서명 APT 검증으로 확대해석하지 않는다.

## 오너가 볼 자료와 막힌 부분

설정 화면 전체의 동일 조건 before/after는 아직 NOT TESTED다. 이전 첨부82장 중 설정78장은 수정 전후 비교쌍이 아니며, 현재 ZIP의 설정 자료는 후보700×520 sample-data 접근 검사다. 실제 PCManFM의 before/after는 아래 ZIP에 있으며 동일 논리1x/2x로 구분했다. 실제 파일 대화상자는 충돌/속성/컨텍스트 메뉴 캡처 범위이고 모든 열기·저장 대화상자의 자료는 없다. 남은 결함과 게이트는 이 보고서 및 KNOWN_ISSUES.md를 따른다. 새 디자인 원본 변경 제안/승인 요청은 현재 해당 없음이다.


- [최종 전체 캡처·manifest·패키지·CSV ZIP](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48962858879/artifacts/16612136314). ZIP SHA-256(공식 artifact metadata): `f2da47832b299a9620dbdcd86cacc9c66cc8699bca3ff3c6a9aea9a5a490d9f0`.
- `before/1x`, `before/2x`: 실제 원본 패키지 PCManFM. baseline용 manifest가 folder Base 관측을 담으며 이전 header 디자인 차이는 후보의 회귀로 간주하지 않는다.
- `debian/1x`, `debian/2x`: 실제 후보 PCManFM/대표 앱/Control Center. `comparison-index.md`에서 mode/label별 원본 PNG를 찾는다. `T10-light`, `T11-dark`, `T12-fresh-dark-process`, `T19-dark-context-menu`, `T09-keyboard-end`가 핵심이다. Control Center는 sample-data이며 실제 시스템 설정 성공 증거가 아니다.
- `fixture-*.json` / `files-fixture-*`: 모의 창 부록. 실제 앱/VM과 구분한다.
- 인수인계 전에는 클라우드의 캡처 다운로드가 새 GitHub blob 서버 정책으로 차단됨(이번 실행의 실제 host: productionresultssa6.blob.core.windows.net; gh run download exit1). 로그/API 조회와 캡처 파일 다운로드 성공은 서로 다르다. 캡처를 실제로 읽지 못했으므로 정성 점수·최종 디자인 승인 및 VISUAL VERIFIED는 보류한다. 수동ZIP 첨부 또는 해당 실행의 필요한 도메인 허용 뒤 원본 크기로 검토해야 한다. 인증/네트워크 우회는 하지 않는다.

## 설치 VM 및 로컬 SDK 추가 검증

- 검증 소스 `293f5d27ba259f364214bdd1ff83d301f34ed7ce`. GitHub에서 받은 1.0.11 ISO와 QA ZIP, 기준선 빌드 ZIP의 SHA-256을 재검증했다. 이전 캡처의 대표 장면을 직접 보고 원본 Dark 잔존과 후보 개선을 확인했다. 과거 클라우드 차단은 이 로컬 검증에서 해소됐다.
- Windows 11의 QEMU/WHPX에서 4 vCPU, 8 GiB RAM, 64 GiB 가상 디스크를 사용했다. `0be095c43f5c15585ffc5bc59e9115c44c3f668b` ISO를 설치하고 LightDM 로그인, LXQt/KWin X11, 잠금과 정상 인증 복귀를 확인했다. 1920×1080 @ 1×와 3840×2160 @ 2×에서 패널 예약 높이 34px와 68px를 실측했다. 양쪽 논리 작업영역은 1920×1046이다. 1.0.11에서 Dark 진입 시 목록은 흰색을 유지했고 Light 복귀 시 어두운 목록·도구 모음이 남았다. 후보에서 열린 탭과 양방향 색상 갱신을 직접 확인했다.
- 설치된 이전 후보에서 파일명 입력칸에 포커스가 있는 채 Enter를 누르면 기존 테스트 파일을 덮어쓰는 것을 재현했다. 새 후보는 같은 이름에서 취소가 기본이며 명시적으로 선택한 덮어쓰기와 편집한 이름으로 복사하는 동작을 유지한다. SDK 1×/2×와 설치 VM에서 실제 파일 바이트를 비교했다. SDK에 `libfm-qt-l10n`을 포함해 설치 ISO와 같은 한국어 충돌 대화상자를 검사한다.
- 기존 후보로 실제 설정 기본 12페이지 표시, 탐색기에서 가상 USB 마운트 및 안전한 마운트 해제, Fcitx5 한글 엔진의 QTerminal 입력을 확인했다. LXImage의 빈 캔버스와 로드한 이미지 주변 흰색은 앱이 저장하는 창 모드 배경 기본값이다. 일부 파일 종류 표기는 영문으로 표시된다.
- 같은 고정 Debian13 이미지에서 소스·생성 파일 검사, 네이티브 빌드·UI 검사, 1×/2× 실제 앱과 설치·복구, 원본·후보의 설정 모든 캡처 화면을 실행했다. 13개 화면과 세 창 크기, 두 테마로 총 156장이다. 설정의 실제 백엔드 쓰기는 별도 범위다.
- 새 검토용 패키지 `1.0.11+pr23.293f5d27ba25` SHA-256 `beefecf3bf3f32d1e58c2d6c2c49009c0002f5c3ca2f4c64e90fde9d1e60b468`. 1.0.11로 복구한 VM에 설치하고 로그아웃 상태의 QA 사용자 설정 파일 지문과 표준 경로 Qt 플러그인 로드를 대조했다.
- 별도 컨테이너에서 기존 `update-e2e.sh`의 일회용 키로 테스트 저장소를 검증했다. 1.0.11에서 시험판 1.0.12로 업데이트 후 복구했고 변경된 서명 인덱스를 거부했다. 실제 설치 세션의 업데이트 GUI와 관리자 인증, 실제 맥북 측정은 검증 범위에서 남아 있다.

## 게이트와 다음 통합 순서

기준선·자동 렌더·실제 앱 근거와 대표 시각 검토를 위에 기록했다. 설치 VM과 서명 시험 저장소는 확인한 범위의 결과를 적용한다. 전체 접근성, 설정 변경 전수, 업데이트 GUI 인증 및 실제 맥북 검증은 남아 있다. 오너 검토 전까지 PR의 상태는 draft다.

로컬 검증 뒤에는 북마크 조작, 휴지통·복원, 큰 목록 및 설정 변경 전수, 설치 세션의 서명 업데이트 UI 인증을 이어서 확인한다. 실제 맥북 적용은 오너가 승인한 후보·시점에만 기존 업데이트 경로로 하며 실제 파일 대신 임시 데이터로 테마/탐색/입력/Retina/일상 앱을 확인한다. 현재 오너 기기에 실행할 설치 명령을 제시하지 않는다.

PR23 base를 바꾸지 않았다. 통합 시에는 맥북1.0.11 의존 브랜치의 upstream 여부를 검토하고, 오너 승인 아래 base를 먼저 통합한 뒤 PR23를 검토해야 한다. 최종 통합 SHA로 회귀를 다시 수행하며 main 병합/공식 버전/공개 APT는 별도 승인 전 진행하지 않는다.

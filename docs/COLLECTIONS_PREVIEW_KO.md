# Kokage OS 1.0.12 · Lumen과 Shizuku

## 업데이트 후 처음 사용하기

1. 업데이트에서 새 목록을 확인하고 Kokage 1.0.12를 설치한다. 기존 설정과 기본 파일 연결은 유지된다.
2. 설정 → 개인화에서 Lumen 또는 Shizuku를 선택한다. 모드는 라이트와 다크 중 선택한다. Lumen은 실버와 미드나이트, Shizuku는 펄과 사파이어 배경으로 구성된다.
3. 배경까지 함께 바꾸려면 배경화면에서 ‘테마에 맞추기’를 선택한다. 내 사진을 계속 쓰려면 ‘현재 배경 유지’를 선택한다.
4. 하단 독을 쓰려면 기본 단일 패널에서 ‘하단 독 분리’를 누른다. ‘분리 전 패널 복구’로 되돌릴 수 있다. 패널과 이미 실행 중인 앱까지 새 버전을 사용하도록 로그아웃 후 로그인한다.

## 파일 화면

앱 메뉴의 **Kokage 파일 미리보기**에서 사진과 폴더를 본다. 상단 경로에서 상위 폴더를 누르면 이동하고 마지막 경로를 누르면 주소를 직접 편집한다. 파일명 검색은 현재 폴더에만 적용된다.

| 동작 | 키 |
|---|---|
| 경로 편집 / 검색 | Ctrl+L / Ctrl+F |
| 새 탭 / 현재 탭 닫기 | Ctrl+T / Ctrl+W |
| 뒤로 / 상위 폴더 | Alt+왼쪽 / Alt+위쪽 |
| 미리보기 패널 | Ctrl+I |

쓰기 작업은 왼쪽 아래 ‘파일 관리자 열기’를 눌러 같은 폴더에서 이어간다. 기본 **Kokage 파일**과 바탕화면은 계속 PCManFM-Qt가 담당한다. 새 미리보기 앱은 자동으로 시작하지 않는다.

## 배포 출처

- [소스](https://github.com/SEJIN0523/Kokage-OS/commit/cb9ba6f29b471a6dc088fb1b01294e134d256dae) · [Debian 패키지 빌드](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49001367802) · [서명과 공개 APT 저장소](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49002141383)
- kokage-desktop 1.0.12 amd64 · 21,918,360바이트 · SHA-256 `fa158eb3331a69a3779b9985e3dacb87f6f710cfac2cd4b9df2d304343ddf94c`
- 1.0.11 배포본에 새 설정 앱, 스타일 플러그인과 테마, 미리보기 앱을 합쳐 생성했다. 새 ISO는 포함하지 않는다. 테마, 독, 미리보기는 하나의 kokage-desktop에 들어 있다. 별도 실험 패키지는 설치하지 않는다.
- Debian 컨테이너에서 1.0.11 → 1.0.12 직접 설치 및 롤백을 확인했다. 별도 시험 저장소에서 1.0.12 → 시험용 1.0.13으로 서명 업데이트 후 롤백했다. 공개된 버전은 1.0.12다.
- 개발용 VM에 이전 kokage-files-preview 또는 kokage-collections-preview가 남았다면 해당 실험 패키지와 함께 설치할 수 없다. 독립 평가 환경은 먼저 제공된 복구 기능으로 원래 설정을 복원한다. 기존 사용자 PC에서 CI 전용 설치 스크립트를 실행하지 않는다.

## 재현

CI 작업은 표준 Ubuntu 호스트 안의 Debian 13 컨테이너에서 수행한다. tools/collections/qa.sh는 컨테이너 전용이다. 실제 사용자 환경에서 이 스크립트나 scripts/ui-polish/debian-test.sh를 실행하지 않는다. 아래 명령은 별도로 추출한 검토용 트리와 임시 프로필을 사용한다. 전체 빌드에는 프로젝트의 원본 디자인 자산과 Qt 6 개발 패키지가 필요하다.

```bash
python3 scripts/generate-themes.py --check
python3 scripts/generate-ui-header.py --check
work=$(mktemp -d)
dpkg-deb -x "$BASE_DEB" "$work/base"
python3 tools/collections/build.py "$work/base" "$work/out"
dpkg-deb -x "$work"/out/*.deb "$work/preview"
python3 tools/collections/check.py "$work/preview"
for dpr in 1 2; do
  QT_SCALE_FACTOR=$dpr /usr/bin/python3 tools/collections/check_gui.py "$work/preview" "$work/screens/$dpr"
done
```

실제 설치 VM에서는 전체 패널, 잠금, 절전 복귀, Fcitx, 외부 디스플레이, 배율별 창 최소 크기와 폰트 가독성을 확인한다. 단독 창 캡처나 컨테이너 결과로 이 항목들을 통과 처리하지 않는다. 사용자 프로필은 각 계정에서 먼저 기존 테마와 패널로 복원한다. 자동 복구가 적용 뒤의 별도 편집을 발견하면 중단한다. 필요하면 VM 스냅샷을 사용한다.

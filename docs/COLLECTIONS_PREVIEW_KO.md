# Lumen / Shizuku · 로컬 평가

이 브랜치는 기존 LXQt + KWin 세션에서 디자인을 평가하는 용도다. 로그인 화면, 기존 테마 7종, 기본 파일 연결, 저장소 및 서명 정책을 유지한다. 기존 사용자는 프로필을 바꿀 때까지 새 디자인을 강제로 적용받지 않는다.

## 두 가지 설치 경로

- **통합 후보**는 CI의 package 폴더에 있는 같은 버전의 kokage-desktop, kokage-files-preview 두 패키지를 사용한다. 임시 VM에서 이전 패키지와 스냅샷을 보관한 후 두 deb를 한 번의 APT 트랜잭션으로 설치한다. 다시 로그인하면 설정 → 개인화에서 Lumen과 Shizuku를 바로 선택할 수 있다. 선택 사항인 파일 미리보기를 제거해도 기본 탐색기는 유지된다.
- **독립 평가**는 1.0.11에 collections 폴더의 kokage-collections-preview만 추가한다. ‘Kokage 테마 미리보기’에서 사용자 설정을 적용하거나 한 단계씩 복구한다. 구버전 설정 앱과 잠금 화면은 새 테마를 제대로 인식하지 못할 수 있다. 독립 평가 중에는 구버전의 테마 변경을 섞지 않는다. 독립 평가를 완전히 되돌린 다음에 통합 후보를 시험한다. 동일한 테마 파일을 설치하므로 두 경로를 혼합하지 않는다.

## 평가할 동작

테마와 라이트·다크 모드는 따로 바꾼다. 배경이 바뀌지 않으면 ‘현재 배경 유지’ 또는 고정 이미지 선택 여부를 확인한다. 하단 독은 기본 단일 패널에서 선택한 경우에만 빠른 실행과 작업 표시줄을 이동한다. 패널과 기존 앱은 재로그인 후 확인한다. 파일 미리보기에서 Ctrl+T, Ctrl+W, 목록·격자 전환, 한글 파일 이름 필터, 사진 선택을 확인한다. 이름 충돌과 데이터 쓰기는 PCManFM-Qt에 맡긴다.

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

# Kokage Azure Alpha

## 구현과 사용

Phase 3 기준선은 `phase3-baseline` 태그와 `.ci/phase3-results.json`에 보존한다.
이번 순서는 Phase 4A 읽기 전용 진단 → Azure 디자인 → 최초 개발 Alpha ISO → 별도 실기기 전력 최적화다.
진단 도구는 [PHASE4A_DIAGNOSTICS.md](PHASE4A_DIAGNOSTICS.md)를 참조한다.

기본 외형은 Azure Dark다. 시작 메뉴의 **Azure Light 테마 / Azure Dark 테마** 또는 다음 명령을 사용한다.

```sh
kokage-azure light
kokage-azure dark
kokage-azure dark --scale 2
kokage-azure restore
```

배율을 지정하면 현재 사용자 LXQt 세션 환경에 QT_SCALE_FACTOR/GDK_SCALE을 저장하며 전체 적용은 다시 로그인해야 한다.
기존 LXQt DPI 설정과 중복으로 배율을 적용하지 않는다. 2x는 확대된 Openbox 제목 글꼴·14px 창 버튼·패딩을 사용한다.
Qt/GTK의 벡터 아이콘과 Noto CJK를 사용하며 X11 단일 화면 1x/2x를 검증한다. 실기기 다중 모니터·분수 배율은 별도 검증 대상이다.

테마 도구는 현재 사용자 설정만 바꾸고 `.local/state/kokage/azure-backup` 아래에 원래 설정을 보존한다.
이후 설정이 수정되면 자동 복구를 거부해 사용자 변경을 덮어쓰지 않는다. LXQt/PCManFM 자체의 설정 재저장도 이 보수적인 검사에 걸릴 수 있으므로 이때는 백업을 확인해 수동으로 복구한다.
로그아웃·프로세스 강제 종료·LightDM 재시작을 자동 수행하지 않는다. 일부 GTK 앱은 재실행이 필요하다.
새 상주 서비스, compositor, 테마 감시 프로세스 또는 전력 정책은 추가하지 않는다.

## 디자인 범위

- 마스터 팔레트: Light `#F3F7FC/#FFFFFF/#192B4B`, Dark `#0B1020/#141D30/#EAF2FC`, 브랜드 `#5195E1`와 `#A8D0EF`.
- 텍스트/선택/링크/포커스 대비를 검사한다. Light의 브랜드 파랑을 작은 ANSI 글자로 그대로 쓰지 않고 더 진한 텍스트 색을 사용한다.
- 원본 추상 벡터 배경을 빌드 시 3840×2160 PNG로 렌더링한다. 인물·캐릭터·제3자 로고/그림을 넣지 않는다.
- 폴더·홈·컴퓨터·터미널·휴지통·시작 아이콘은 원본 SVG, 나머지는 기존 Breeze/hicolor로 fallback한다.
- LXQt/Fusion 팔레트·패널 QSS, Openbox 창 장식, GTK3 CSS, QTerminal 색을 정적으로 구성한다. Qt/GTK 엔진 자체는 재작성하지 않는다.
- 명시적인 Kokage 시작 버튼·검색 가능한 기존 Fancy Menu, 40px 패널·24px 아이콘, 기존 트레이·볼륨·시계·데스크톱 전환을 유지한다. 빈 quicklaunch 영역은 없다.
- libfm-qt/liblxqt 번역 데이터를 추가해 파일 관리자/공통 설정의 한국어를 보완한다. Fcitx5 입력 구성과 잠금·권한·네트워크·오디오는 유지한다.

로그인 화면은 시스템 소유 LightDM GTK greeter에 기본 Dark 배경·로고·글꼴을 적용한다. 사용자 테마 전환이 인증 화면의 시스템 설정을 무단 변경하지 않는다.
관리자가 Light 로그인 화면을 선택할 때는 기존 `/etc/lightdm/lightdm-gtk-greeter.conf`의 greeter 섹션에
`theme-name=Kokage-Azure-Light`, `background=/usr/share/backgrounds/kokage-azure/azure-light.png`,
`icon-theme-name=Kokage-Azure`, `font-name=Noto Sans CJK KR 11`을 설정할 수 있다. 적용은 다음 greeter 시작 시점이며 사용 중인 세션을 자동 재시작하지 않는다.
Light/Dark 인증 경로는 CI 전용 테스트 디스크에서 실제 사용자명/비밀번호로 검증한다. 배포 ISO에는 테스트 계정·자동 파티션·CI probe를 넣지 않는다.

## 검증과 비용 분리

1. Phase 3 원본 ISO와 Alpha ISO를 펌웨어별 동일 러너에서 순차 실행해 전체 추가 비용과 BIOS/UEFI Live·설치·실제 로그인 회귀를 확인한다.
2. 같은 Alpha ISO/패키지/진단 도구를 사용해 기본 외형 → Dark → Light를 같은 러너에서 비교한다. 이 비교가 디자인 자체의 비용이다.
3. Light/Dark × 1x/2x에서 실제 Qt/GTK 팔레트·한글 입력·배율과 VM 화면을 확인한다. 2x는 1920×1200 가상 화면을 사용한다.
4. RAM/PSS/CPU/idle-exit/서비스 수·게스트 세션 준비·앱 창 생성은 Phase 3 방법을 유지한다. 단일 부팅 쌍·짧은 표본은 통계적 속도/전력 개선을 증명하지 않는다.

빌드 및 VM 결과는 완료 후 BENCHMARKS.md와 요약 JSON에 기록한다. 실제 AMD/Lenovo 배터리·EPP·절전·전력은 아직 검증하지 않았다.
하드웨어 도구가 VM에서 미지원 상태를 정확히 보고하는 것과 실기기 지원 합격을 구분한다.

개발 Alpha는 Actions 단기 아티팩트이며 자동 공개 Release가 아니다. 브랜드명·원본 자산 공개 라이선스·공식 패키지 재배포 고지·Secure Boot 및 실기기 검증은 출시 전 별도 확인한다.

# Hiyori 참고 범위

읽기 전용 검토: [Hiyori OS](https://github.com/SEJIN0523/Hiyori-OS/tree/db4f726960f0bb6095bb13b74ef757ffd303fd03), 2026-12-07. README, docs/PROJECT_STATUS.md, docs/DEVELOPMENT_LOG.md와 아래 실제 소스를 확인했다. 저장소 API license=null, LICENSE/COPYING 부재라 코드/자산을 복사하거나 재배포하지 않았다. 향후 직접 재사용은 명시적 라이선스 확보 후 검토한다.

| 참고 | Kokage 반영 |
|---|---|
| tools/gen-decorations.py | 9조각 경계 밖 stroke/그림자 bounding box 문제를 확인. 현재는 Debian native Breeze를 선택해 SVG 장식 포크 없이 KWin 작은 그림자/큰 버튼 사용 |
| tools/gen-icons.py · build_files/themes.sh | 토큰 단일 원천/명시적 별칭을 유지. Hiyori의 단색 사각형 아이콘은 가져오지 않고 사용자 Azure 원본 SVG를 바이트 그대로 적용 |
| build_files/layout.js · org.hiyori.control | 패널 중복 방지·장치 유무·화면 높이·모드 선택 상태를 고려. Plasma 위젯/JS를 이식하지 않고 기존 LXQt 패널과 native Control 사용 |
| hiyori-check | 지원·실패·미확인을 구분. GL renderer와 VA-API는 실제 조회 결과로 표시하고 장치 노드만으로 NPU 작업 성공을 주장하지 않음 |
| zram-generator.conf | zstd/RAM 크기의 동적 swap 아이디어만 검토. 기존 swap/사용자 설정과 압축 CPU 비용 측정 없이 기본 정책을 바꾸지 않음 |
| cc-power · battery-set · 개발 이력 | Fedora tuned/Lenovo 충전 제한/저주사율·부스트 정책은 이식하지 않음. CPU/GPU/배터리별 지원 확인과 실기기 검증 이후 선택적으로 적용 |

현황 문서의 8700G 데스크톱 부분 검증과 노트북 미확인을 구분했다. 이력의 최신 노트북 정책 구현은 Kokage의 실기기 검증 근거가 아니다. Chrome·rpm-ostree·bootc·Plasma Workspace·상시 power-ui를 추가하지 않는다. Firefox ESR/Fcitx5와 기존 Linux 읽기 전용 진단/PAM을 보존한다.

# Phase 4A — 읽기 전용 하드웨어·배터리 진단

`kokage-diagnostics`는 실행할 때만 동작하는 Python 표준 라이브러리 도구다. systemd/자동 시작 항목, 네트워크 요청, 자동 sudo, 전력 정책 쓰기를 추가하지 않는다.
시작 메뉴의 **하드웨어 및 배터리 진단**은 기존 QTerminal에서 같은 도구를 실행한다.

```sh
kokage-diagnostics
kokage-diagnostics --output ./kokage-before
kokage-diagnostics --seconds 60 --interval 60 --output ./kokage-discharge
```

JSON/Markdown 보고서 파일은 0600으로 만들고 기존 파일 덮어쓰기를 거부한다. 보고서에는 기종·BIOS 버전과 허용된 sysfs 값만 넣는다.
호스트명, 사용자명, 시리얼, UUID, MAC/IP, 커널 명령줄, 원본 journal은 수집하지 않는다. power_supply 디렉터리 이름도 익명화한다.
공개 전에는 기종·펌웨어·측정 조건도 사용자가 검토한다.

## 지원 상태와 측정

- AVAILABLE: 해당 인터페이스를 읽었음. 실제 호환성/안정성 합격을 뜻하지 않는다.
- NOT_AVAILABLE: 드라이버/장치/커널에서 노출하지 않음. 0과 구분한다.
- PERMISSION_DENIED: 권한 부족. 자동 권한 상승 없이 그대로 기록한다.
- READ_ERROR: 읽기 실패. 추정치를 만들어 채우지 않는다.

AMD pstate/EPP·정책별 governor/범위, CPU Idle state/usage/time, DRM GPU vendor/driver/DPM/사용량/런타임 상태,
Lenovo conservation_mode/platform_profile, DMI 기종/BIOS, 로드된 관련 모듈, 지원 절전 상태를 읽는다.
절전 상태 광고는 suspend/resume 성공이 아니며, 펌웨어 버전 탐지는 업데이트·보안 감사가 아니다.

배터리 energy는 µWh→Wh, power는 µW→W로 변환한다. power_now 미노출 시 µA×µV→W 추정 방법을 명시한다.
health는 full/design 비율이며 설계값 초과를 임의로 잘라내지 않는다. 에너지 카운터 감소와 양 끝 Discharging 상태를 확인한 구간에만 평균 방전 W를 계산한다.
충전/전원 변화, 카운터 reset/wrap 또는 미지원 구간은 임의 보정하지 않는다. 표본 사이의 AC 전환은 별도 통제가 필요하다.
charge×voltage 추정 Wh는 energy_now와 구분하고, CPU 패키지 에너지 W는 시스템 전체 배터리 W와 구분한다.
CPU 사용률과 Idle usage/time 차이, 인터럽트/문맥 전환 대체 지표도 구분한다.

동일 기기에서 밝기·주사율·AC/배터리·건강도·네트워크·작업·온도·커널/펌웨어를 통제하고 전후 표본을 수집한다.
실제 장치 검증 전 EPP/boost/ASPM/절전/충전 한도는 변경하지 않는다. 최초 Alpha ISO 이후 별도 실기기 단계에서 검토한다.

## 검증

단위/상태/음수·0/개인 정보 제외/읽기 전용 fixture 검사를 제공한다. 실제 Debian VM 실행은 ISO 검사에서 수행한다.
VM에 배터리·AMD/Lenovo 인터페이스가 없으면 NOT_AVAILABLE이 정상 결과이며, 실기기 측정 성공으로 보고하지 않는다.

기술 근거: [Linux 6.12 AMD pstate](https://www.kernel.org/doc/html/v6.12/admin-guide/pm/amd-pstate.html),
[CPU Idle](https://www.kernel.org/doc/html/v6.12/admin-guide/pm/cpuidle.html),
[power_supply ABI](https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-class-power).

배터리 연료 게이지는 갱신 주기가 길 수 있으므로 방전 에너지 비교는 위처럼 충분히 긴 구간을 사용한다. 5초 기본 표본은 CPU/Idle 변화 관찰에 유용하지만 짧은 에너지 차이의 W를 정밀 전력계로 해석하지 않는다. 각 구간의 추정치와 원시 값을 보존하며 전체 실험의 합산 평균으로 자동 해석하지 않는다.
진단 실행 중의 CPU/RAM에는 도구 자체 비용도 포함된다. 장시간 조건을 통제하고 같은 표본 간격을 유지한다.

## 완료된 Linux VM 검증

47611203717 BIOS/UEFI × Live/설치 4프로필에서 일반 UID 1000의 CLI, schema 1 및 실제 1초 표본 OBSERVED를 확인했다. 단위 환산·미지원/권한·시리얼/MAC 제외·무변경 fixture도 PASS다. GPU 인터페이스는 AVAILABLE, 시스템 배터리/EPP/패키지 에너지 등은 NOT_AVAILABLE을 숫자 0과 구분했다. .ci/phase4a-results.json에 식별자 없는 상태 요약을 보존한다. AMD/Lenovo 실기기와 배터리·절전/재개 검증은 NOT TESTED이며 공격적인 정책을 적용하지 않는다.

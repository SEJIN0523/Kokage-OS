# Kokage OS Security Hardening 1.0

개발 기준은 Debian 13과 Kokage `feat/v1-system`의 `238e958`입니다. 기존 v1.0.1 검토 ISO는 `artifacts/baseline-v1.0.1/`에 별도로 보관했습니다. 빌드 커밋 `64f1f09`, SHA-256 `ed717dd0a845b9dac91bc01c4356a7902404f3f66a10844cbb0e4d3c4a369c6e`입니다. 기존 검증에서 이 ISO는 BIOS 전체 회귀가 통과했고, UEFI에서는 파일 충돌 대화상자 시험이 실패했습니다. [기존 검증 기록](V1_SYSTEM_PROGRESS.md)

## 사용법과 동작 범위

**설정 → 보안 및 보호** 또는 `kokage-control --page security`에서 시작합니다. 보안 페이지는 요청할 때만 상태를 읽습니다. 검사 버튼을 누르면 일반 계정에서 검사하고, 방화벽 변경·공식 정의 갱신 요청·보호된 AppArmor 상태 조회에는 기존 PolicyKit으로 관리자 인증을 받습니다. 이 과정에서 외부로 전달되는 것은 APT 인덱스·패키지와 ClamAV 정의 갱신에 필요한 네트워크 요청입니다. 검사 파일·경로·결과와 로그인 기록을 업로드하거나 별도 보고서에 저장하지 않습니다.

| 기능 | 적용한 동작 |
| --- | --- |
| 자동 보안 업데이트 | Debian `apt-daily.timer`와 `apt-daily-upgrade.timer`, `unattended-upgrades`를 사용합니다. Debian `trixie-security`만 자동 적용하고 일반 업데이트는 기존 관리 화면과 Store에 둡니다. 두 APT 서비스의 AC 전원 조건을 없앴으며 자동 재부팅은 꺼집니다. 최근 자동 작업 시각과 읽을 수 있는 적용 이력, 이번 부팅의 재부팅 요구 표식을 각각 표시합니다. |
| 방화벽 | 자체 nftables `inet kokage_host` 입력 체인만 관리합니다. 기본 외부 시작 연결은 차단하고 로컬 루프백, 이미 성립했거나 연관된 트래픽, IPv4·IPv6 ICMP와 DHCP 응답을 허용합니다. 외부 DNS 질의 등 일반 송신 연결과 라우팅용 전달 체인은 기존 네트워크 도구가 관리합니다. TCP·UDP 포트 규칙은 IPv4·IPv6에 함께 적용합니다. 다른 서비스의 정책이 더 엄격하면 Kokage 허용 규칙만으로 포트가 열리지 않을 수 있습니다. |
| 수동 검사 | 빠른 검사는 XDG 다운로드·문서 및 사용자 자동 시작 경로, 전체 검사는 현재 사용자 홈, 사용자 지정은 읽을 수 있는 파일·폴더·외장 볼륨을 검사합니다. 심볼릭 링크, 다른 마운트로의 이동, 가상 파일 시스템, 읽기 오류와 크기·재귀 제한을 구분합니다. ClamAV는 요청 시에만 실행하며 `nice`와 `ionice`를 사용합니다. 탐지 파일은 그대로 두고 최신 공식 정의로 재검사할 수 있습니다. |
| 악성코드 정의 | ISO에 정의 데이터베이스를 싣지 않고, 설치 후 일회성 `freshclam`을 예약합니다. 정의를 확인할 수 없으면 검사를 중단합니다. 7일을 넘긴 정의는 경고합니다. 검사 완료는 선택된 범위에서 엔진이 확인한 결과이며 악성코드 부재를 보장하지 않습니다. |
| AppArmor | Debian 공식 프로필을 로드합니다. 커널 활성 여부와 실제 로드 상태를 구분합니다. 관리자 조회에서 Firefox ESR과 Store 프로세스의 `enforce`, `complain`, 미적용·미확인을 확인할 수 있습니다. 자체 상시 강제 프로필은 이번 후보에 포함하지 않습니다. |
| 소프트웨어 신뢰 | Debian 기본 APT 인증과 Kokage 채널의 지정 공개 키를 사용합니다. Control Center와 Store 연동판은 공통으로 운영체제의 서명 우회·만료 확인 정책을 확인합니다. Store 설치는 기존 APT/PackageKit의 네이티브 신뢰 플래그를 사용합니다. 이전 Kokage 자체 패키지 복구는 서명된 APT 색인에 남은 동일 버전의 해시와 파일이 일치하고, 현재 설치 버전과 복구 이력이 일치할 때만 가능합니다. |
| 무결성 및 활동 | `dpkg --verify`와 `dpkg --audit`, 주요 설정 권한, 수신 포트와 현재 서비스, 사용자 자동 시작 항목과 표시 가능한 인증 기록을 요청 시 확인합니다. 배포 패키지 파일 변경은 사용자 설정 변경과 구분해 진단합니다. `dpkg` 검증은 모든 파일·권한의 암호학적 무결성을 증명하지 않습니다. |

공통 APT 정책은 `/usr/bin/kokage-security apt-policy`에서 읽을 수 있습니다. 관리 도구가 지정한 실제 저장소와 패키지 서명을 대신 검증하는 명령은 아닙니다. 시스템에서 신뢰 판단을 바꾸는 관리자 설정은 패키지 관리자의 정책으로 다룹니다. 자체 보안 후보 패키지에는 운영 개인 키나 배포 인증을 넣지 않습니다. [Debian unattended-upgrades](https://manpages.debian.org/trixie/unattended-upgrades/unattended-upgrade.8.en.html) · [Debian APT 서명 검증](https://manpages.debian.org/trixie/apt/apt-secure.8.en.html) · [ClamAV 스캐너 안내](https://docs.clamav.net/manual/Usage/Scanning.html)

## 오류 처리와 복구

- APT가 잠겨 있으면 현재 실행 중인 업데이트가 끝난 후 재조회합니다. 파일 잠금을 지우거나 서명 검사를 우회하는 대신 `systemctl status apt-daily-upgrade.service`, `sudo dpkg --audit` 및 `sudo apt-get check`로 상태를 확인합니다. 중단된 패키지를 실제로 확인한 다음 기존 Debian 복구 절차를 적용합니다. [dpkg 매뉴얼](https://manpages.debian.org/trixie/dpkg/dpkg.1.en.html)
- 방화벽 적용 전 `nft -c`로 검사하고 단일 트랜잭션으로 Kokage 테이블만 교체합니다. 저장값 확인이 실패하면 부팅 시 기본 정책을 적용하고, 화면의 **기본 방화벽 복원**으로 사용자 포트 규칙을 초기화할 수 있습니다. 다른 관리자 방화벽과 함께 쓰는 환경에서는 양쪽 정책을 확인합니다. `sudo nft list table inet kokage_host`가 실제 커널 테이블 확인 명령입니다. [Debian nftables 매뉴얼](https://manpages.debian.org/trixie/nftables/nft.8.en.html)
- 정의 갱신이 실패하면 `systemctl status kokage-signatures.service`로 현재 상태를 확인합니다. 네트워크 또는 공식 미러가 회복되면 **정의 갱신**을 다시 요청합니다. 누락 파일, 부분 검사와 한계 신호는 완료와 구분합니다. 운영용 정의 파일로 재검사하기 전 탐지 파일을 열거나 실행하지 않습니다.

## 호환성과 출시 조건

신규 자체 프로세스는 부팅·예약 시 일회성으로 실행합니다. 새 ISO는 `clamd`를 설치하지 않고 vendor `freshclam` 서비스·타이머와 기본 nftables 전체 규칙 로드 단위를 마스킹하여 예약과 정책 충돌을 방지합니다. 현재 하드웨어 독립 방침과 디스크 설치 선택을 사용하며 TPM·암호화 요구를 추가하지 않습니다. Debian의 `shim-signed`와 `grub-efi-amd64-signed` 연결이 가능한 방식은 확인했습니다. 현재 Live·설치 부트 체인과 멀티부트 호환성은 별도 Secure Boot 검증 대상으로 둡니다. [Debian shim-signed](https://packages.debian.org/trixie/shim-signed) · [Debian Secure Boot](https://wiki.debian.org/SecureBoot)

Debian 13의 운영 정의 다운로드, 정상 파일·EICAR, 정의 누락·읽기 오류와 취소는 격리 컨테이너에서 시험했습니다. Linux 데스크톱 실기기 항목은 배터리·절전, Wi-Fi·유선·테더링·VPN, 외장 장치, Firefox ESR·Store의 실제 보호 표식과 인증, 물리 BIOS/UEFI 및 Secure Boot입니다. 결과와 실측 범위는 [개발 상태](../PROJECT_STATUS.md)와 [벤치마크](../BENCHMARKS.md)에 기록합니다. [공식 ClamAV 정의 시험](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47985689569)

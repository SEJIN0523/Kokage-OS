# Kokage OS Preview 설치·업데이트·복구

Debian 13 Stable / AMD·Intel x86-64 / LXQt + KWin X11 개발 후보용 안내다. 최종 디자인·실기기 사용 승인과 공개 Release는 별도다. 현재 검증 결과는 PR #10과 연결된 Actions 및 ISO의 SHA-256으로 확인한다. 이전 Plasma ISO/소스는 비교·복구용으로 보존한다.

## ISO 확인과 USB

ISO와 같은 빌드의 `SHA256SUMS`를 함께 받는다. Windows PowerShell에서 아래 읽기 전용 명령으로 계산한 값을 비교한다. 파일명과 위치는 실제 다운로드한 경로를 사용한다.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\kokage-amd64.iso
Get-Content -LiteralPath .\SHA256SUMS
```

일치하지 않으면 설치에 사용하지 않는다. SHA-256 일치는 전달받은 파일의 무결성 확인이며, 배포자의 전자서명이나 Secure Boot 검증과는 다르다.

ISO를 USB 전체에 원본 이미지 방식으로 기록할 수 있는 도구를 사용한다. USB 내용은 지워지므로 모델·용량·대상을 확인하고 필요한 파일을 먼저 보관한다. ISO 내부 파일을 복사하거나 임의로 다시 구성하지 않는다. Debian의 [하이브리드 USB 안내](https://www.debian.org/releases/trixie/amd64/ch04s03.en.html)를 따른다. 이 안내를 작성하는 과정에서 사용자의 USB나 파티션은 변경하지 않았다.

펌웨어의 일회성 부팅 메뉴에서 해당 USB를 선택한다. 새 PC에서는 UEFI 경로를 우선 사용한다. 제조사별 부팅 키와 보안 설정은 해당 기기의 안내를 따른다. Windows 암호화 장치에서는 펌웨어·부팅 구성을 바꾸기 전에 복구 키의 보관 위치를 확인한다. Secure Boot 설정을 임의로 변경하지 않는다.

## 설치 전 Live 확인

설치하지 않고 Live 데스크톱에서 화면, 키보드·터치패드, 한국어 입력, 유선·Wi-Fi, 오디오 출력·마이크, 외장 화면을 확인한다. Firefox ESR로 실제 웹 페이지와 다운로드도 확인한다. Bluetooth와 배터리가 없는 기기는 미지원/미감지 표시가 정상이다.

Kokage 설정의 하드웨어·배터리 페이지와 `kokage-diagnostics`는 읽기 전용이다. OpenGL이 `llvmpipe`이면 소프트웨어 렌더링이다. VA-API 디코드 프로필 표시는 드라이버의 API 제공 상태이며 실제 영상 재생·전력 효율을 보증하지 않는다. NPU 장치 감지는 추론 작업 성공을 뜻하지 않는다. Balanced/Performance/Eco/Lite는 현재 화면 효과 중심이며 CPU/GPU·충전 제한을 강제로 바꾸지 않는다.

설치 대상의 데이터 백업과 다른 OS의 복구 경로를 확보한 뒤 설치를 결정한다. 최초 실기기 평가는 별도 SSD 또는 보존할 자료가 없는 테스트 장치를 권장한다. 자동 파티션의 “디스크 전체 사용”은 선택한 디스크를 덮어쓴다. 기존 Windows와 공존하는 파티션 축소·암호화·멀티부팅은 이번 VM 검증 범위가 아니다.

## 설치와 첫 로그인

일반 ISO에는 CI 테스트 계정·암호·자동 파티션 preseed를 넣지 않는다. 설치기에서 사용자 이름과 개인 암호를 직접 정한다. CI는 검증된 영어 설치 경로(`en_US.UTF-8`)를 사용하고 설치 후 한국어 환경을 별도로 확인한다. 설치기의 한국어 선택 경로는 별도 실기기 확인 전까지 보증하지 않는다.

네트워크가 준비된 상태에서 설치한다. Live root에는 폭넓은 펌웨어가 포함되지만, 설치기 단계의 모든 무선 펌웨어 자동 탐색은 검증되지 않았다. 무선이 보이지 않으면 유선 연결 또는 Debian의 [추가 펌웨어 안내](https://www.debian.org/releases/trixie/amd64/ch02s02.en.html)를 따른다. 출처를 모르는 드라이버 스크립트를 실행하지 않는다.

설치 완료 후 USB를 제거하고 설치 디스크로 부팅한다. LightDM에서 본인이 만든 계정으로 로그인한다. 한국어 기본 표시, Fcitx5 한글 입력, Firefox ESR, 파일 복사·휴지통 복원, 오디오, 수동·자동 잠금, 절전 복귀 후 암호 인증을 확인한다. 잠금이 풀리지 않거나 화면이 돌아오지 않으면 실사용 승인을 보류하고 원본 로그를 로컬에 보관한다. 인증을 끄거나 PAM을 바꾸어 우회하지 않는다.

## 보안 업데이트

Kokage 설정 → 소프트웨어 설치·보안 업데이트에서 기존 Synaptic을 연다. 공식 Debian Stable·updates·security 및 필요한 `non-free-firmware` 저장소를 사용한다. 패키지 목록을 새로 읽고 변경 내역을 확인해 적용한다. 관리자 인증은 기존 Polkit/PAM이 담당한다.

터미널을 사용하는 경우 다음은 실제 시스템 변경 명령이다. 설치 후 사용자가 선택해서 실행한다.

```sh
sudo apt update
apt list --upgradable
sudo apt upgrade
```

커널·펌웨어 업데이트 후 재부팅하고 입력·네트워크·오디오·잠금·절전 복귀를 확인한다. Debian APT가 관리하는 프로그램과 별도로, 포함된 고정 버전 i3lock-color의 유지보수 경로는 저장소의 locker 출처·검증 기록을 따른다. 커스텀 빌드가 자동으로 Debian 보안 패치를 받는다고 가정하지 않는다. 기존 Debian `i3lock`과 PAM 정책은 보존하며 전환 검증 없이 잠금 소유자를 바꾸지 않는다.

유지보수 기준은 [고정 소스/해시](../native/locker-source.json), 포함된 BSD-3-Clause 고지와 [업스트림 보안 안내](../native/i3lock-color/SECURITY.md)다. Debian i3lock과 i3lock-color의 보안 공지를 함께 검토해 인증 관련 수정을 추적한다. 갱신 시 소스·라이선스·해시를 고정하고 PIE/RELRO/스택 보호 빌드 및 stock PAM 무변경·잘못된 암호/정상 암호·자동 잠금·절전 복귀를 다시 확인한다. 유지보수나 호환성에 문제가 생기면 Debian i3lock으로의 전환을 검증할 수 있으나, 인증 기능을 끄는 방식은 사용하지 않는다.

## 복구

새 커널 이후 문제가 생기면 GRUB 고급 옵션에 남아 있는 이전 커널을 선택한다. 이전 커널은 새 커널 확인 전에 제거하지 않는다. Live USB로 자료를 먼저 보관할 수 있다. 필요하면 Debian 설치기의 [복구 모드](https://www.debian.org/releases/trixie/amd64/ch08s06.en.html)를 사용하되 대상 root/EFI 파티션과 UEFI·BIOS 방식을 확인한 뒤 수리한다. 다른 디스크의 GRUB을 임의로 덮어쓰는 범용 명령은 이 안내에서 제공하지 않는다.

테마는 변경 전 사용자 설정을 백업한다. `kokage-azure restore`와 설정의 모드 복원은 적용 이후의 수동 변경을 덮어쓰지 않도록 거부할 수 있다. 이 경우 백업과 현재 설정을 비교해 필요한 항목만 복구한다. OS 업데이트의 완전한 원자적 롤백 기능은 제공하지 않는다.

## 지원 범위

| 항목 | 현재 범위 |
|---|---|
| 아키텍처 | AMD/Intel x86-64. ARM 보류 |
| 그래픽 | Debian 커널·Mesa 및 AMD/Intel 펌웨어. NVIDIA 독점 드라이버 자동 설치 없음 |
| 무선·오디오 | iwlwifi/Realtek/Atheros/MediaTek/Broadcom·SOF 펌웨어, NetworkManager, PipeWire/WirePlumber, Blueman 온디맨드 관리 |
| Secure Boot | 기본 개발 VM은 Secure Boot 비활성 펌웨어. EFI/커널 서명 목록과 실제 신뢰 체인 검증은 별도. 지원 완료로 표기하지 않음 |
| 인증 | LightDM 최초 로그인 + i3lock-color/xss-lock + Debian i3lock PAM. 실제 오인증 거부·정상 인증·복귀 결과를 Actions에서 확인 |
| 절전 | 표준 VGA VM 기준선과 실기기 결과를 구분. 기존 VirtIO S3 화면 문제는 알려진 미해결 항목 |
| 하드웨어 전력 | EPP/CPU Idle/GPU/배터리 조회 중심. 강제 부스트·충전 제한·저주사율 자동 정책 없음 |

권장 시작 환경은 RAM 4GiB 이상, 여유 디스크 20GiB 이상과 충분한 크기의 USB다. 제품의 절대 메모리·용량 제한을 뜻하지 않는다. 실제 장치 호환성과 소비전력·HiDPI는 해당 기기에서 확인해야 한다.

### LXQt + KWin X11 배율과 장치 확인

개인 계정에서 현재 테마에 맞춰 `kokage-azure light --scale 1.25` 또는 `kokage-azure dark --scale 1.5`를 실행하고 다시 로그인한다. 1, 1.25, 1.5, 2를 지원한다. X11의 Xft DPI는 세션 전체에 적용된다. 해상도와 픽셀 밀도가 다른 두 모니터에서 각각 독립적인 배율을 보장하지 않는다. 기존 Qt 배율을 지정한 계정은 그 설정을 우선한다. 처음에는 주 모니터 한 대에서 창 제목, 도크, 설정 창과 한글 입력을 확인한다.

빌드의 `hardware-modules.txt`와 `firmware-files.txt`는 ISO에 들어간 드라이버와 펌웨어 목록이다. Live USB에서 Wi-Fi 연결, Bluetooth 페어링, 스피커·마이크, 잠금·절전 복귀와 NVMe 대상의 모델·크기를 확인하고 하드웨어 페이지에서 실제 렌더러를 확인한다. 확인되지 않은 장치가 있으면 Live 세션에서 진단 결과를 먼저 보관한다. 설치를 시작할 필요는 없다.

설치된 시스템의 GRUB 고급 옵션에서 recovery mode를 선택할 수 있다. 루트 계정 정책에 따라 콘솔 인증이 제한될 수 있다. 이 경우 설치기의 복구 모드와 백업을 사용한다. 전원·업데이트 복구 시안의 버튼은 실제 복구 기능을 대신하지 않는다.

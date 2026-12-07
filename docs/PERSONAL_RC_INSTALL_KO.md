# Lenovo IdeaPad Slim 3 15AHP10 개인 RC 설치

## USB에서 먼저 확인

1. 제공된 SHA256SUMS와 ISO를 같은 폴더에 두고 Windows에서 `Get-FileHash .\kokage-amd64.iso -Algorithm SHA256`을 실행한다. 해시가 일치한 ISO만 사용한다. 데이터를 보관하지 않은 USB에 이미지 쓰기 모드로 기록한다.
2. Hiyori의 개인 파일, 부팅 가능한 복구 USB, 기존 파티션 배치와 펌웨어 부팅 순서를 별도 매체에 보관한다. Secure Boot 활성 상태에서의 신뢰 체인은 인증하지 않았다. 펌웨어 보안 설정 변경은 별도로 결정한다.
3. 일회성 UEFI 부팅 메뉴에서 USB의 UEFI 항목을 선택하고 **Live system**으로 들어간다. `test -d /sys/firmware/efi && echo UEFI`로 확인한다. 터미널에서 `lsblk -d -o PATH,MODEL,SIZE,TRAN`, `lsblk -o PATH,SIZE,FSTYPE,LABEL,MOUNTPOINTS`를 실행한다. NVMe 장치 번호는 부팅마다 바뀔 수 있다.
4. 1920×1200, 150%에서 설정·파일·한글 입력, Wi-Fi, Bluetooth, 소리와 마이크, 터치패드, 밝기 키를 확인한다. 수동 잠금, 잘못된 암호 거부, 정상 해제, 절전과 복귀도 확인한다. 설치 전에는 유선 전원에 연결한다.

## 디스크 쓰기 승인 후

| 디스크 | 처리 |
|---|---|
| KIOXIA BG6 256 GB · 기존 Hiyori | 기존 파티션과 EFI 보존 |
| KIOXIA EG7 512 GB · 비어 있다고 확인한 기존 Btrfs | 사용자 승인 후 이 디스크만 재분할 |

가능하면 전원을 완전히 끄고 제조사가 지원하는 방법으로 BG6를 비활성화하거나 장착을 해제한 상태에서 설치한다. 분리가 어렵다면 수동 파티셔닝에서 BG6의 모든 파티션을 **사용하지 않음**으로 지정한다. 대상 모델과 용량, 포맷 대상이 명확히 구분되지 않으면 최종 기록 화면에서 취소한다. 기존 EG7 Btrfs 파티션도 재분할하면 내용이 사라진다. 마운트 해제만으로 빈 디스크임이 보장되지는 않는다.

UEFI로 다시 부팅해 Debian 설치기의 수동 파티셔닝을 선택한다. EG7에 GPT를 사용하고 다음 세 파티션을 구성한다.

| 크기 | 용도 | 설치기 설정 |
|---|---|---|
| 1 GiB | Kokage 전용 ESP | FAT32 · EFI 시스템 파티션 · `/boot/efi` |
| 128 GiB | Kokage 루트 | ext4 · `/` · 포맷 |
| 나머지 | 공용 자료 | Btrfs · 예: 레이블 `SharedData` · 신규 파일시스템 |

GRUB도 EG7의 ESP에 설치한다. 설치기가 어느 ESP에 기록할지 분명히 보여 주지 않으면 진행을 멈춘다. 기존 Hiyori ESP를 포맷하거나 마운트 대상으로 선택하지 않는다. 펌웨어 NVRAM 부팅 순서는 설치기가 바꿀 수 있다. 설치 후 USB를 제거하고 EG7만으로 부팅한 뒤 `findmnt /`, `findmnt /boot/efi`, `lsblk -o PATH,PKNAME,MODEL,FSTYPE,MOUNTPOINTS`, `efibootmgr -v`로 두 마운트가 EG7에 속하는지 확인한다. 이후 BG6를 다시 연결하고 펌웨어 일회성 부팅 메뉴에서 각 OS의 독립 부팅을 확인한다. 공용 자료는 UUID로 식별하고 두 OS에서 같은 사용자 UID 및 접근 권한을 확인한다.

## 하드웨어와 전력 평가

개인 계정으로 아래 명령을 실행한다. 보고서는 로컬에 보관한다. 이름이 같은 파일이 있으면 새 이름을 사용한다.

```sh
kokage-diagnostics --output "$HOME/kokage-live"
glxinfo -B
vainfo
wpctl status
kokage-display status
kokage-input status
kokage-audio status
kokage-power status
kokage-profile status
```

CPU 부스트와 충전 한계는 읽기 전용으로 확인한다. 아래 경로 중 실제로 존재하는 값만 표시된다. Lenovo 펌웨어가 제공하는 보존 모드는 진단 보고서에도 기록된다.

```sh
for f in /sys/devices/system/cpu/cpufreq/boost /sys/devices/system/cpu/cpufreq/policy0/boost /sys/class/power_supply/BAT*/charge_control_*_threshold; do
    if test -r "$f"; then printf '%s ' "$f"; cat "$f"; fi
done
```

Radeon 하드웨어 렌더러, VA-API 프로필과 실제 영상 재생을 각각 확인한다. 마이크는 직접 녹음·재생한다. 덮개를 닫았다 열어 네트워크·터치패드·화면·재인증이 회복되는지 확인한다. 충전 한계 파일, EPP, CPU 부스트가 없는 기기는 미지원으로 기록한다. 배터리 방전 중, 같은 밝기·새로 고침 빈도·Wi-Fi·작업에서 먼저 Balanced를 측정한다.

```sh
kokage-diagnostics --seconds 600 --interval 10 --output "$HOME/kokage-balanced-battery-01"
```

Eco/Lite/Performance도 같은 조건으로 측정하고 밝기·콘텐츠·시작 충전율을 기록한다. OLED 화면 보호는 설정의 화면 꺼짐부터 소규모로 시험한다. 파일 저장, 절전 전후 데이터, VA-API 영상, 전력(W) 및 체감 반응이 함께 확인된 뒤에만 기기별 전원 정책 변경을 검토한다. Secure Boot·충전 제한·실제 배터리 절감은 VM으로 판정하지 않는다.

## 설정 및 복구

- 연결은 기존 네트워크 트레이/연결 설정과 Bluetooth 관리자를 이용한다. 무선 암호는 데스크톱 인증 에이전트에서 입력한다.
- 터미널에서 `kokage-display set 출력이름 1920x1200@주사율`로 현재 출력 목록에 있는 모드를 시험할 수 있다. 15초 안에 `kokage-display confirm`을 실행해야 유지된다. `kokage-display revert`는 즉시 원래 모드로 되돌린다. 세션 설정의 영구 저장은 LXQt 화면 배치 도구를 사용한다.
- 음량·입력·절전은 설정 앱에서 변경한다. 기존 값을 기록하고 한 항목씩 바꾼다. `kokage-power set idle_suspend_s=0`과 `kokage-power set idle_off_s=0`은 추가 유휴 동작만 해제한다. 등급별 시스템 모드는 기존 `kokage-profile restore`를 사용한다.
- 앱 연결은 LXQt 파일 연결 설정 또는 `kokage-default-apps set ROLE DESKTOP_ID`로 바꾼다. 업데이트는 기존 Synaptic의 새로 고침과 적용 단계를 사용한다. 설치에 실패하면 Live USB 및 기존 커널로 복구한다. [기존 설치·복구 안내](PREVIEW_INSTALL_KO.md)

# 맥북 프로 13인치 Early 2015에 Kokage OS 설치

대상: MacBook Pro (Retina, 13-inch, Early 2015) · 모델 식별자 MacBookPro12,1 · A1502 (i5 2.7 GHz, 16 GB, SSD 128 GB).
같은 세대의 인텔 맥북(2013~2015)도 순서는 같다.
상태: **실기기 NOT TESTED**. 아래 맥 전용 설정은 가상 PC에서 동작할 수 없으므로(맥 하드웨어가 없음) 실기기에서 처음 확인한다.

## Kokage에 들어 있는 맥 전용 설정

| 항목 | 내용 | 파일 |
|---|---|---|
| Wi-Fi (Broadcom BCM43602) | 커널 기본 드라이버 brcmfmac + `firmware-brcm80211`. 이 칩에 필요한 `feature_disable=0x82000` 옵션 | `/etc/modprobe.d/kokage-macbook.conf` |
| 키보드 배치 | Command ↔ Option 바꿈. 스페이스 옆이 Alt, **오른쪽 Command = 한/영** (Windows 노트북과 같은 자리) | 같은 파일 (`hid_apple swap_opt_cmd=1`) |
| 팬 제어 | `mbpfan` — 온도에 맞춰 팬을 일찍 돌림. Apple 기기에서만 시작 | `mbpfan.service.d/kokage-apple-only.conf` |
| 키보드 조명 | F5/F6(조명 키) → `kokage-kbd-light down/up` (관리자 권한 없이 logind로) | 전역 단축키 (새 계정) |
| 부팅 | 맥 펌웨어가 NVRAM 부팅 항목을 무시하는 경우를 대비해 기본 경로 `\EFI\BOOT\BOOTX64.EFI`에도 GRUB 설치 (그 경로가 비어 있을 때만) | 설치기 `25kokage-apple-efi` |

안 되는 것: FaceTime HD 카메라(Debian에 드라이버 없음 — 외부 `facetimehd` 필요), 충전 한도(인텔 맥은 Debian 기본 커널에서 지원 안 함 → 배터리 화면에 "지원 안 함").
CPU 전원 정책은 다른 기기와 같이 Debian 기본값(intel_pstate)을 쓴다.

## 1. 준비

| 할 일 | 방법 |
|---|---|
| 백업 | 맥의 파일을 외장 디스크나 클라우드로. **설치하면 macOS가 지워진다**(128 GB에 두 OS를 나누면 둘 다 빠듯함) |
| macOS 복구 방법 | 나중에 macOS로 돌아가려면 전원을 켤 때 `Option + Command + R`(인터넷 복구). 인터넷만 있으면 된다 |
| ISO | 맥 지원이 들어간 빌드의 ISO (아래 "빌드 기록"). `SHA256SUMS`와 값이 같아야 한다 |
| USB | Windows: Rufus **DD 이미지 모드**. 맥: `diskutil list`로 USB 번호 확인 → `diskutil unmountDisk /dev/diskN` → `sudo dd if=kokage-amd64.iso of=/dev/rdiskN bs=4m` (N을 틀리면 다른 디스크가 지워진다) |
| 전원 | 충전기를 연결한 채로 진행 |

## 2. USB로 먼저 써 보기 (디스크를 바꾸지 않음)

1. 맥을 끄고 USB를 꽂는다. 전원을 켜자마자 **Option(⌥) 키**를 누르고 있는다.
2. 시동 디스크 목록에서 노란 **EFI Boot**를 고른다.
3. Kokage 부팅 메뉴에서 Live를 고른다.
4. 확인할 것 (결과를 적어 두면 다음 수정에 쓴다):
   - Wi-Fi 목록이 보이고 연결되는지 (2.4 GHz · 5 GHz 각각)
   - 트랙패드: 이동 · 두 손가락 스크롤 · 클릭
   - 키보드: 오른쪽 Command로 한/영 전환, 왼쪽 Command+Tab이 창 전환(Alt+Tab)으로 동작
   - 화면 밝기 키(F1/F2), 소리 키(F10~F12), 키보드 조명 키(F5/F6)
   - 화면 배율: 설정 → 디스플레이 (2560×1600은 175% 권장, 글자를 키우려면 200%)
   - 소리 · 마이크
   - 덮개를 닫았다 열기(절전 · 복귀), 복귀 후 Wi-Fi
   - 터미널에서 `systemctl status mbpfan` → active (running)
5. 하나라도 크게 안 되면 설치하지 말고 결과만 알려 준다.

## 3. 설치 (macOS가 지워짐 — 직접 확인하며 진행)

1. Live에서 설치를 시작한다(또는 부팅 메뉴의 설치 항목).
2. 디스크 단계에서 **"가이드 - 디스크 전체 사용"**을 고르고, 내장 SSD(약 121 GB, Apple SSD)를 고른다. USB를 고르지 않도록 크기와 이름을 확인한다.
3. 마지막 확인 화면의 "포맷할 파티션" 목록이 내장 SSD 하나뿐인지 확인한 뒤 진행한다.
4. 설치가 끝나면 USB를 뽑고 다시 시작한다. 바로 Kokage가 뜨지 않으면 Option 키를 누른 채 켜서 **EFI Boot**를 고른다.

## 4. 설치 후 확인

- 터미널: `kokage-diagnostics` 결과와 2번의 확인 항목
- `cat /sys/module/hid_apple/parameters/swap_opt_cmd` → 1
- `journalctl -b -k | grep -i brcmfmac` — 펌웨어 오류가 있으면 그 줄을 알려 준다
- 맥 원래 키 배치로 쓰려면: `sudo nano /etc/modprobe.d/kokage-macbook.conf`에서 `options hid_apple ...` 줄 앞에 `#` → 다시 시작
  (이 파일은 Kokage 업데이트 때 다시 바뀔 수 있다. 계속 바꿔 쓰려면 `/etc/modprobe.d/zz-my-keyboard.conf`에 `options hid_apple swap_opt_cmd=0`을 넣는다)

## 빌드 기록

| 실행 | 내용 | 결과 |
|---|---|---|
| [48056529244](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48056529244) | `feat/macbook-support` 7950b33 전체 빌드 + UEFI 라이트 2× 설치 회귀 | 소스 검사 · 빌드 PASS(훅 0470: 펌웨어 · mbpfan 포함 확인). UEFI Live · 설치 · 디스크 부팅 · 로그인 · 오인증 거부 · 기능 묶음 · 서명 APT · v1 시스템 점검 PASS. 맥 전용 동작은 VM에서 실행 안 됨 → 실기기 NOT TESTED |

ISO: Actions 아티팩트 `kokage-iso-7950b334c95981781fe16b638af357e105f159a5`(zip 약 1.8 GB, 2026-12-15 21:20 KST까지). `kokage-amd64.iso` SHA-256 `cad487462973ac8653a4142180321b506fc47e34eb5040acb7bb664801df5611`.

# Kokage OS v1 설치 — Windows · Hiyori를 보존하는 트리플 부팅

대상: Lenovo IdeaPad Slim 3 15AHP10 (NVMe 두 개: KIOXIA BG6 256 GB, KIOXIA EG7 512 GB). 다른 노트북도 순서는 같다.
상태: 절차 문서. **실기기 설치는 NOT TESTED** — 디스크를 바꾸는 단계는 사용자가 직접 확인하며 진행한다.

> 핵심 규칙 세 가지
> 1. 다른 OS의 파티션과 EFI 시스템 파티션(ESP)은 **포맷하지 않는다**.
> 2. 설치기의 마지막 확인 화면에서 "포맷할 파티션" 목록이 예상과 한 글자라도 다르면 **취소**한다.
> 3. Windows가 BitLocker를 쓰면 **복구 키를 먼저 확보**한다(부팅 설정이 바뀌면 복구 키를 물을 수 있다).

---

## 1. 준비 (Windows · Hiyori에서)

| 할 일 | 방법 |
|---|---|
| 중요한 파일 백업 | 외장 디스크나 클라우드. 설치 디스크와 다른 곳 |
| BitLocker 복구 키 | Windows: 설정 → 개인 정보 및 보안 → 장치 암호화(또는 BitLocker 관리) → 복구 키 백업. 키 48자리를 종이나 휴대폰에 보관. 설치 전 **BitLocker 일시 중단** |
| Windows 빠른 시작 끄기 | 제어판 → 전원 옵션 → 전원 단추 작동 설정 → "빠른 시작 켜기" 해제. 켜져 있으면 Windows 디스크가 반쯤 잠긴 상태로 남는다 |
| Windows 시계 | 관리자 PowerShell: `reg add "HKLM\SYSTEM\CurrentControlSet\Control\TimeZoneInformation" /v RealTimeIsUniversal /t REG_DWORD /d 1 /f` — Linux(Kokage · Hiyori)와 시계가 9시간 어긋나는 것을 막는다 |
| ISO 받기 | [빌드 47957117601](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47957117601) 아래 Artifacts의 `kokage-iso-64f1f09…`(약 1.8 GB zip, 2026-12-15 10:03 KST까지, v1.0.1 검토 수정본). 압축을 풀면 ISO와 SHA256SUMS |
| ISO 확인 | `Get-FileHash .\kokage-amd64.iso -Algorithm SHA256` 값이 `ed717dd0a845b9dac91bc01c4356a7902404f3f66a10844cbb0e4d3c4a369c6e`와 같아야 한다 |
| USB 만들기 | Rufus는 **DD 이미지 모드**로 쓴다(ISO 모드 말고). 내용이 없어도 되는 USB |
| Hiyori 복구 | Hiyori 설치 USB를 하나 남겨 둔다 |

Secure Boot: Kokage는 Debian의 서명된 shim · GRUB · 커널을 쓰므로 켜 둔 채 부팅할 수 있게 되어 있다(빌드 감사 `secure-boot.json`). 실기기에서는 NOT TESTED — 부팅이 거부되면 그때만 펌웨어에서 끄고 결과를 기록한다.

## 2. USB로 먼저 써 보기 (디스크를 바꾸지 않음)

1. 전원 케이블을 연결한다.
2. 전원을 켜며 **F12**(또는 노보 버튼 → Boot Menu)로 일회성 부팅 메뉴를 열고 USB의 **UEFI** 항목을 고른다.
3. 메뉴에서 **Kokage OS - Try without installing**을 고른다(10초 뒤 자동 선택). 화면이 깨지면 다시 켜서 *(safe graphics)* 항목.
4. 와이파이 · 소리 · 터치패드 · 밝기 키 · 한/영(오른쪽 Alt) · 절전 복귀를 확인한다.

## 3. 디스크 지도 만들기 (USB 라이브에서, 읽기만 함)

터미널(QTerminal)에서:

```sh
test -d /sys/firmware/efi && echo UEFI
lsblk -d -o PATH,MODEL,SIZE
lsblk -o PATH,SIZE,FSTYPE,PARTTYPENAME,LABEL
```

ESP마다 안에 어떤 OS가 있는지 읽기 전용으로 확인한다(`nvme0n1p1` 자리에 `EFI System`인 파티션을 하나씩):

```sh
sudo mkdir -p /mnt/esp
sudo mount -o ro /dev/nvme0n1p1 /mnt/esp && ls /mnt/esp/EFI; sudo umount /mnt/esp
```

`Microsoft` → Windows, `fedora` → Hiyori. 결과를 아래 표에 적는다. **NVMe 번호(nvme0/nvme1)는 부팅마다 바뀔 수 있으니 모델명(BG6/EG7)과 크기로 구분**한다.

| 디스크(모델 · 크기) | ESP 안 | 다른 파티션 | 이 디스크에 있는 OS |
|---|---|---|---|
| | | | |
| | | | |

## 4. 배치 고르기

**A. Kokage 전용 디스크가 있을 때** (예: Windows · Hiyori가 BG6에, EG7이 비었거나 자료만 있음) — 가장 안전하다.

| 크기 | 용도 | 설치기 설정 |
|---|---|---|
| 1 GiB | Kokage ESP | EFI 시스템 파티션 |
| 128 GiB 이상 | Kokage 루트 | ext4 · `/` · 포맷 |
| 나머지 | 공용 자료 | 아래 "공용 자료" 참고 |

가능하면 설치하는 동안 다른 디스크를 펌웨어에서 끄거나 빼 둔다. 어렵다면 설치기에서 다른 디스크의 모든 파티션을 **사용 안 함**으로 둔다.

**B. Windows와 같은 디스크에 넣을 때** — Windows에서 먼저 자리를 만든다.

1. Windows: 디스크 관리 → Windows(C:) 오른쪽 클릭 → **볼륨 축소** → 128 GB 이상. "할당되지 않음"으로 남겨 둔다.
2. 설치기에서 **그 빈 공간에만** 루트(ext4 `/`)를 만든다.
3. ESP는 새로 만들지 않고 **기존 Windows ESP를 쓰되 포맷하지 않는다**: 해당 파티션 → 다음 용도로 사용: EFI 시스템 파티션 → *포맷: 아니요*. (Windows ESP가 100 MB여도 Kokage 부트로더는 약 10 MB라 들어간다.)

**공용 자료**: Windows에서도 열어야 하면 **exFAT**, Linux끼리만 쓰면 **Btrfs** 또는 ext4. Btrfs · ext4는 Windows가 읽지 못한다.

## 5. 설치 (USB 메뉴의 Install Kokage OS)

| 화면 | 선택 |
|---|---|
| 언어 · 지역 · 키보드 | 한국어 · 대한민국 · 미국 영어 배치(한/영은 Kokage가 오른쪽 Alt로 처리) |
| 네트워크 | 와이파이 연결(업데이트용) |
| 사용자 | 본인 계정. 루트 암호는 비워 두면 본인 계정이 관리자(sudo)가 된다 |
| 디스크 분할 | **수동** → 4절에서 고른 배치대로. 다른 OS 파티션은 손대지 않음 |
| 마지막 확인 화면 | "포맷할 파티션"에 Kokage 루트(와 배치 A의 새 ESP)만 있는지 확인. 다르면 **뒤로/취소** |
| "EFI 이동식 매체 경로에 강제 설치" | **아니요** (다른 OS의 부트로더를 덮지 않음) |

설치가 끝나면 USB를 빼고 다시 시작한다.

## 6. 설치 후 확인

1. Kokage 부팅 메뉴(GRUB)에 **Kokage OS**, **Windows Boot Manager**, **Hiyori OS / Fedora (other disk)** 가 보이는지 본다. 설치 때 다른 디스크를 빼 두었다면 다시 연결하고 Kokage에서 한 번:
   ```sh
   sudo update-grub
   ```
   출력에 `Found Windows Boot Manager`, `Found other UEFI system: Hiyori OS / Fedora`가 나오면 다음 부팅부터 메뉴에 생긴다.
2. 세 OS를 메뉴에서 하나씩 실제로 켜 본다. 메뉴에 없더라도 **F12 일회성 부팅 메뉴**에서 각 OS를 고를 수 있다(가장 확실한 비상구).
3. 마운트 확인:
   ```sh
   findmnt / ; findmnt /boot/efi ; lsblk -o PATH,MODEL,FSTYPE,MOUNTPOINTS
   sudo efibootmgr -v
   ```
   `/`와 `/boot/efi`가 예정한 디스크인지 본다.
4. 기본으로 켤 OS: 펌웨어 설정(F2) → Boot → 순서에서 "debian"(Kokage)을 맨 위로. Windows 업데이트가 순서를 되돌리면 같은 방법으로 다시 바꾸거나 `sudo efibootmgr -o` 로 바꾼다.
5. Windows를 켜서 BitLocker를 다시 켜고(일시 중단 해제), 시계가 맞는지 본다.

## 7. 문제가 생기면

| 증상 | 대처 |
|---|---|
| Windows가 BitLocker 복구 키를 물음 | 1절에서 보관한 키 입력. 한 번 들어가면 BitLocker 일시 중단 → 다시 켜기 |
| Kokage 메뉴가 안 나오고 Windows만 켜짐 | F12 → "debian" 항목. 이후 4번처럼 부팅 순서 변경 |
| Hiyori 항목이 메뉴에 없음 | Kokage에서 `sudo update-grub` 다시. 그래도 없으면 F12에서 Hiyori 선택(펌웨어가 직접 켬) |
| Kokage가 아예 켜지지 않음 | USB → *Try without installing* 으로 들어가 파일을 꺼내고, 다시 설치하거나 기록을 남겨 알린다 |
| 시계가 9시간 어긋남 | 1절의 Windows 시계 설정 |

## 8. 설치 기록 (설치 후 채움)

| 항목 | 결과 |
|---|---|
| 배치(A/B) · 디스크 | |
| Secure Boot 켜진 채 부팅 | PASS / FAIL |
| GRUB에 세 OS 표시 | |
| 세 OS 실제 부팅 | |
| 와이파이 · 소리 · 밝기 · 한/영 · 절전 복귀 | |
| 충전 보호(설정 → 배터리) | |
| 업데이트 확인 · 설치 | |

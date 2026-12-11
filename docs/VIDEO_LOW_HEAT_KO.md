# Kokage Firefox ESR 영상 저발열 프로필 (Preview)

브라우저 교체보다 먼저 VA-API 영상 디코딩을 확인한다. 2015년 Broadwell Intel MacBook은 i965 기준 H.264/VP8 디코딩 지원, VP9/AV1 미지원이 예상되나 실제 기기에서 반드시 확인한다. 일반 PC와 최신 AV1 지원 GPU는 코덱을 무조건 제한하지 않는다.

## 설치된 코카게에서 테스트

기존 배포판을 유지한다. 새 소스 패키지에 포함된 `kokage-video`를 사용한다. 기존 설치에서 i965 드라이버가 없거나 VA-API 확인에 실패한 Intel 구형 기기만 Debian 공식 패키지를 설치한다.

```sh
sudo apt update
sudo apt install vainfo i965-va-driver intel-gpu-tools
kokage-video status
```

- `status`: DRM 렌더 노드 한 개와 실제 VA-API VLD(decode) 프로필 확인. 다중 GPU, 권한 오류, 드라이버 실패, H.264 미지원에는 자동 적용하지 않는다. 기존 Control Center의 시스템 정보 → 영상 디코딩 API도 참고한다.
- `sudo kokage-video low-heat`: 확인된 H.264 지원을 전제로 Firefox ESR 기본값에 VA-API/HW 디코딩 사용을 요청하고, AV1 및 VP9 MediaSource를 지원하지 않을 때만 각각 제한/비선호 설정한다. root 소유의 별도 defaults/pref 파일만 관리한다. Firefox의 자체 차단을 강제 해제하지 않으며 이전 user prefs, user.js, 정책, 인증/보안 설정은 건드리지 않는다.
- `sudo kokage-video balanced`: 관리 파일만 제거. 브라우저 재시작 후 upstream 및 사용자 기본 설정으로 복원한다. 새 버전이나 안전하지 않은 사용자 값을 강제로 덮어쓰지 않는다.
- Firefox를 완전히 종료한 뒤 다시 실행한다. `about:config`에서 기존 사용자값이 기본값보다 우선할 수 있다. AV1 전용 사이트는 영상이 나오지 않을 수 있다. MediaSource VP9 preference는 조건부 힌트로, VP9 완전 차단을 보장하지 않는다. 필요하면 Mozilla Add-ons의 enhanced-h264ify (https://addons.mozilla.org/firefox/addon/enhanced-h264ify/)에서 YouTube에 한해 VP9/AV1 및 선택적으로 60fps를 차단하고 H.264 재생을 확인한다. 확장을 자동 설치하거나 서명 설정을 변경하지 않는다.

## 실재생 검증 (같은 콘텐츠, 두 번 이상)

1. 동일 밝기/해상도/전원 상태/팬·CPU 프로필, 동일 1080p 30fps 영상으로 baseline(balanced)과 low-heat를 각각 비교한다. 영상 재생 탭 이외의 미디어/회의 탭과 앱은 종료한다.
2. YouTube의 전문 통계(Stats for nerds)에서 Codecs 항목을 확인한다. `avc1`=H.264, `vp09`=VP9, `av01`=AV1. dropped frames와 해상도도 기록한다.
3. Firefox 새 탭 `about:support`의 그래픽/미디어 항목에서 WebRender, 하드웨어 영상 디코딩 상태 및 코덱별 지원을 확인한다. 이것만으로 실재생 가속을 판정하지 않는다.
4. 영상이 재생 중인 상태에서 터미널을 열고 실행한다.

```sh
kokage-video verify --seconds 30
# 일반 사용자에서 DRM 카운터 접근이 불가할 때만:
sudo kokage-video verify --seconds 30
# 대체(별도의 인텔 GPU 전체 엔진 관찰):
sudo intel_gpu_top
```

`verify`는 호출 사용자 Firefox/RDD 자식 프로세스의 i915 DRM fdinfo를 조사해 같은 DRM client/video 엔진의 활성 시간 증가만 합산한다. 동일 GPU client의 중복 FD는 제외한다. Video 엔진 증가(OBSERVED)와 플레이어의 실제 코덱, 디코딩 가능 상태를 대조한다. render/VideoEnhance만으로 가속을 주장하지 않는다. 엔진 값은 디코딩/인코딩을 구분하지 않으므로 미디어 하나만 재생해야 한다. 값이 없거나 0이면 INCONCLUSIVE(가속 불가 확정 아님), 권한 제한·드라이버·프로세스 수명 등 확인이 필요하다. 대체 도구의 시스템 전체 Video 수치는 Firefox만의 증거가 아니다. AMD/Xe 엔진별 검증은 별도다.

CPU 사용률(시스템 전체), Intel package 온도, 배터리 방전 전력(센서 노출 시) 평균/최댓값도 함께 확인한다. 방전 중이 아니거나 센서 미지원이면 UNAVAILABLE. 결과에 PID/경로/시리얼 등 개인정보를 출력하지 않는다. 열 안정화에 시간이 걸리므로 30초 표본 하나로 발열/배터리 개선을 확정하지 않는다. 필요시 120초 표본을 반복한다. 성능/발열이 나빠지거나 영상이 재생되지 않으면 balanced로 복원.

## 검증 범위

- 정적/fixture: VA-API VLD 전용 파싱, AV1/VP9 적응 분기, H.264 미확인 차단, 파일 소유 경계 및 복원, Intel DRM client 중복 제거 및 Firefox 계정/프로세스 트리 분리.
- 실기기 Firefox 가속, 실제 H.264 재생/온도/전력과 ISO 및 서명 APT 업데이트는 별도 검증 필요. 수치를 추정해 PASS로 기록하지 않는다.
- 새 daemon, 브라우저 포크, 메모리 자동 폴링, Firefox 강제 가속/샌드박스 변경은 없다. 저발열은 사용자 선택으로 유지한다.

근거: Debian Firefox Wiki https://wiki.debian.org/Firefox, Intel VA-API https://github.com/intel/intel-vaapi-driver/blob/master/README, Linux DRM https://docs.kernel.org/gpu/i915.html, Mozilla VP9 MediaSource 조건 https://bugzilla.mozilla.org/show_bug.cgi?id=1614958.

1.0.8은 이 브랜치의 후보 버전이며 검증된 서명 APT 릴리스가 아니다. 이전 코카게 버전으로 되돌리기 전에 `sudo kokage-video balanced`를 실행해 관리 기본값을 제거한다. 브라우저에 사용자값을 직접 변경했다면 Firefox의 about:config에서 그 값도 직접 되돌려야 한다.

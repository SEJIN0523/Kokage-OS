# Intel MacBook 저발열 프로필

Kokage 1.0.10은 Intel CPU가 들어간 Apple MacBook에서만 저발열 CPU 프로필을 자동으로 켭니다. Turbo Boost를 끄고, Intel P-state에서 지원할 때 최대 CPU 성능을 55%로 제한합니다. 다른 PC에는 CPU 전력 설정을 적용하지 않습니다.

확인:

```sh
sudo kokage-thermal status
```

복구하려면:

```sh
sudo kokage-thermal balanced
```

저발열 프로필을 다시 적용하려면:

```sh
sudo kokage-thermal low-heat
```

부팅과 절전 복귀 후에도 현재 프로필을 적용합니다. 팬 곡선과 GPU 전력은 바꾸지 않습니다. 실제 발열·팬 소음·배터리 효과는 맥북에서 같은 작업으로 비교 측정해야 합니다. CPU 성능 상한은 사무 작업의 처리 속도를 낮출 수 있습니다.

# 명도 대비 검사 (WCAG 2.2)

`design/tools/build_assets.py`가 `design/tokens/kokage-tokens.json`에서 자동 생성한다. 손으로 고치지 않는다.

기준: 본문 글자 4.5:1, 큰 글자·필수 UI 요소(아이콘, 포커스 링, 단추 경계) 3:1. 비활성 요소와 장식선은 기준 대상이 아니다.

| 테마 | 모드 | 쌍 | 앞 | 뒤 | 대비 | 기준 | 결과 |
|---|---|---|---|---|---:|---:|---|
| Kokage Azure | light | 본문 / 창 바탕 | `#15171C` | `#F4F8FD` | 16.81 | 4.5 | PASS |
| Kokage Azure | light | 본문 / 표면 | `#15171C` | `#FFFFFF` | 17.93 | 4.5 | PASS |
| Kokage Azure | light | 보조 글자 / 창 바탕 | `#55637A` | `#F4F8FD` | 5.70 | 4.5 | PASS |
| Kokage Azure | light | 보조 글자 / 표면 | `#55637A` | `#FFFFFF` | 6.08 | 4.5 | PASS |
| Kokage Azure | light | 보조 글자 / 위쪽 띠 | `#55637A` | `#FBFCFE` | 5.93 | 4.5 | PASS |
| Kokage Azure | light | 본문 / 선택 줄 | `#15171C` | `#E4F3FD` | 15.83 | 4.5 | PASS |
| Kokage Azure | light | 링크 / 표면 | `#2F6DB8` | `#FFFFFF` | 5.25 | 4.5 | PASS |
| Kokage Azure | light | 채움 단추 글자 / 강조 | `#FFFFFF` | `#2F6DB8` | 5.25 | 4.5 | PASS |
| Kokage Azure | light | 강조(UI 요소) / 표면 | `#2F6DB8` | `#FFFFFF` | 5.25 | 3.0 | PASS |
| Kokage Azure | light | 포커스 링 / 표면 | `#2F6DB8` | `#FFFFFF` | 5.25 | 3.0 | PASS |
| Kokage Azure | light | 작업 표시줄 밑줄 / 위쪽 띠 | `#5195E1` | `#FBFCFE` | 3.04 | 3.0 | PASS |
| Kokage Azure | light | 테두리 / 표면 (장식, 기준 없음) | `#DCE5F1` | `#FFFFFF` | 1.27 | - | 참고 |
| Kokage Azure | light | 아이콘 기본 선 / 타일 | `#1C2747` | `#FFFFFF` | 14.68 | 3.0 | PASS |
| Kokage Azure | light | 아이콘 강조 선 / 타일 | `#2F6DB8` | `#FFFFFF` | 5.25 | 3.0 | PASS |
| Kokage Azure | light | 성공 / 표면 | `#1E7A4C` | `#FFFFFF` | 5.33 | 4.5 | PASS |
| Kokage Azure | light | 경고 / 표면 | `#8A5A00` | `#FFFFFF` | 5.93 | 4.5 | PASS |
| Kokage Azure | light | 위험 / 표면 | `#B3261E` | `#FFFFFF` | 6.54 | 4.5 | PASS |
| Kokage Azure | light | 메모 글자 / 메모 바탕 | `#0F2230` | `#DDF0FC` | 13.89 | 4.5 | PASS |
| Kokage Azure | light | 입력 경계 strokeStrong / 표면 | `#768AA6` | `#FFFFFF` | 3.53 | 3.0 | PASS |
| Kokage Azure | light | 입력 경계 strokeStrong / 창 바탕 | `#768AA6` | `#F4F8FD` | 3.31 | 3.0 | PASS |
| Kokage Azure | light | 포커스 링 / 창 바탕 | `#2F6DB8` | `#F4F8FD` | 4.92 | 3.0 | PASS |
| Kokage Azure | light | 채움 단추 글자 / 강조 hover | `#FFFFFF` | `#2A62A6` | 6.18 | 4.5 | PASS |
| Kokage Azure | light | 채움 단추 글자 / 강조 pressed | `#FFFFFF` | `#245693` | 7.43 | 4.5 | PASS |
| Kokage Azure | light | 위험 단추 글자 / 위험 채움 | `#FFFFFF` | `#B3261E` | 6.54 | 4.5 | PASS |
| Kokage Azure | light | 위험 단추 글자 / 위험 hover | `#FFFFFF` | `#9C211A` | 7.94 | 4.5 | PASS |
| Kokage Azure | light | 툴팁 글자 / 툴팁 | `#FFFFFF` | `#1C2747` | 14.68 | 4.5 | PASS |
| Kokage Azure | light | 보조 글자 / 행 hover | `#55637A` | `#F0F5FB` | 5.55 | 4.5 | PASS |
| Kokage Azure | light | 보조 글자 / 메뉴 · 팝업 | `#55637A` | `#FFFFFF` | 6.08 | 4.5 | PASS |
| Kokage Azure | light | 보조 글자 / 선택 줄 | `#55637A` | `#E4F3FD` | 5.37 | 4.5 | PASS |
| Kokage Azure | light | 보조 글자 / 태그(neutral) | `#55637A` | `#DCE5F1` | 4.79 | 4.5 | PASS |
| Kokage Azure | light | 본문 / 정보 바탕 | `#15171C` | `#E4F3FD` | 15.83 | 4.5 | PASS |
| Kokage Azure | light | 성공 글자 / 성공 바탕 | `#1E7A4C` | `#E3F4EA` | 4.66 | 4.5 | PASS |
| Kokage Azure | light | 경고 글자 / 경고 바탕 | `#8A5A00` | `#FBF0D9` | 5.24 | 4.5 | PASS |
| Kokage Azure | light | 위험 글자 / 위험 바탕 | `#B3261E` | `#FBE4E2` | 5.38 | 4.5 | PASS |
| Kokage Azure | light | 스위치 끔 트랙 / 표면 | `#768AA6` | `#FFFFFF` | 3.53 | 3.0 | PASS |
| Kokage Azure | light | 스위치 손잡이 / 켬 트랙 | `#FFFFFF` | `#2F6DB8` | 5.25 | 3.0 | PASS |
| Kokage Azure | light | 차트 계열 1 / 표면 | `#2F7AD3` | `#FFFFFF` | 4.33 | 3.0 | PASS |
| Kokage Azure | light | 차트 계열 2 / 표면 | `#E2762C` | `#FFFFFF` | 3.06 | 3.0 | PASS |
| Kokage Azure | light | 차트 계열 3 / 표면 | `#11A386` | `#FFFFFF` | 3.18 | 3.0 | PASS |
| Kokage Azure | light | 차트 계열 4 / 표면 | `#7B5FD9` | `#FFFFFF` | 4.69 | 3.0 | PASS |
| Kokage Azure | dark | 본문 / 창 바탕 | `#E8EEF8` | `#0C1222` | 16.01 | 4.5 | PASS |
| Kokage Azure | dark | 본문 / 표면 | `#E8EEF8` | `#131B2F` | 14.70 | 4.5 | PASS |
| Kokage Azure | dark | 보조 글자 / 창 바탕 | `#9FB0CC` | `#0C1222` | 8.49 | 4.5 | PASS |
| Kokage Azure | dark | 보조 글자 / 표면 | `#9FB0CC` | `#131B2F` | 7.80 | 4.5 | PASS |
| Kokage Azure | dark | 보조 글자 / 위쪽 띠 | `#9FB0CC` | `#0D1428` | 8.33 | 4.5 | PASS |
| Kokage Azure | dark | 본문 / 선택 줄 | `#E8EEF8` | `#1A2A4D` | 12.15 | 4.5 | PASS |
| Kokage Azure | dark | 링크 / 표면 | `#82B9F4` | `#131B2F` | 8.32 | 4.5 | PASS |
| Kokage Azure | dark | 채움 단추 글자 / 강조 | `#0C1222` | `#5195E1` | 5.99 | 4.5 | PASS |
| Kokage Azure | dark | 강조(UI 요소) / 표면 | `#5195E1` | `#131B2F` | 5.50 | 3.0 | PASS |
| Kokage Azure | dark | 포커스 링 / 표면 | `#82B9F4` | `#131B2F` | 8.32 | 3.0 | PASS |
| Kokage Azure | dark | 작업 표시줄 밑줄 / 위쪽 띠 | `#5195E1` | `#0D1428` | 5.87 | 3.0 | PASS |
| Kokage Azure | dark | 테두리 / 표면 (장식, 기준 없음) | `#263354` | `#131B2F` | 1.37 | - | 참고 |
| Kokage Azure | dark | 아이콘 기본 선 / 타일 | `#C9D6EA` | `#151E35` | 11.26 | 3.0 | PASS |
| Kokage Azure | dark | 아이콘 강조 선 / 타일 | `#5195E1` | `#151E35` | 5.31 | 3.0 | PASS |
| Kokage Azure | dark | 성공 / 표면 | `#6FD39B` | `#131B2F` | 9.36 | 4.5 | PASS |
| Kokage Azure | dark | 경고 / 표면 | `#F2C14E` | `#131B2F` | 10.21 | 4.5 | PASS |
| Kokage Azure | dark | 위험 / 표면 | `#FF8A80` | `#131B2F` | 7.51 | 4.5 | PASS |
| Kokage Azure | dark | 메모 글자 / 메모 바탕 | `#DCE8F8` | `#14274A` | 11.94 | 4.5 | PASS |
| Kokage Azure | dark | 입력 경계 strokeStrong / 표면 | `#6B7DA0` | `#131B2F` | 4.13 | 3.0 | PASS |
| Kokage Azure | dark | 입력 경계 strokeStrong / 창 바탕 | `#6B7DA0` | `#0C1222` | 4.50 | 3.0 | PASS |
| Kokage Azure | dark | 포커스 링 / 창 바탕 | `#82B9F4` | `#0C1222` | 9.06 | 3.0 | PASS |
| Kokage Azure | dark | 채움 단추 글자 / 강조 hover | `#0C1222` | `#6AA6EA` | 7.34 | 4.5 | PASS |
| Kokage Azure | dark | 채움 단추 글자 / 강조 pressed | `#0C1222` | `#4589D8` | 5.17 | 4.5 | PASS |
| Kokage Azure | dark | 위험 단추 글자 / 위험 채움 | `#0C1222` | `#F47A70` | 6.99 | 4.5 | PASS |
| Kokage Azure | dark | 위험 단추 글자 / 위험 hover | `#0C1222` | `#FF8A80` | 8.18 | 4.5 | PASS |
| Kokage Azure | dark | 툴팁 글자 / 툴팁 | `#E8EEF8` | `#1F2A45` | 12.21 | 4.5 | PASS |
| Kokage Azure | dark | 보조 글자 / 행 hover | `#9FB0CC` | `#18233D` | 7.10 | 4.5 | PASS |
| Kokage Azure | dark | 보조 글자 / 메뉴 · 팝업 | `#9FB0CC` | `#18223A` | 7.19 | 4.5 | PASS |
| Kokage Azure | dark | 보조 글자 / 선택 줄 | `#9FB0CC` | `#1A2A4D` | 6.45 | 4.5 | PASS |
| Kokage Azure | dark | 보조 글자 / 태그(neutral) | `#9FB0CC` | `#263354` | 5.67 | 4.5 | PASS |
| Kokage Azure | dark | 본문 / 정보 바탕 | `#E8EEF8` | `#14274A` | 12.70 | 4.5 | PASS |
| Kokage Azure | dark | 성공 글자 / 성공 바탕 | `#6FD39B` | `#10302A` | 7.76 | 4.5 | PASS |
| Kokage Azure | dark | 경고 글자 / 경고 바탕 | `#F2C14E` | `#33290F` | 8.54 | 4.5 | PASS |
| Kokage Azure | dark | 위험 글자 / 위험 바탕 | `#FF8A80` | `#3A1A1E` | 6.83 | 4.5 | PASS |
| Kokage Azure | dark | 스위치 끔 트랙 / 표면 | `#6B7DA0` | `#131B2F` | 4.13 | 3.0 | PASS |
| Kokage Azure | dark | 스위치 손잡이 / 켬 트랙 | `#FFFFFF` | `#5195E1` | 3.12 | 3.0 | PASS |
| Kokage Azure | dark | 차트 계열 1 / 표면 | `#5195E1` | `#131B2F` | 5.50 | 3.0 | PASS |
| Kokage Azure | dark | 차트 계열 2 / 표면 | `#E0803F` | `#131B2F` | 5.98 | 3.0 | PASS |
| Kokage Azure | dark | 차트 계열 3 / 표면 | `#2FB597` | `#131B2F` | 6.67 | 3.0 | PASS |
| Kokage Azure | dark | 차트 계열 4 / 표면 | `#9A86EE` | `#131B2F` | 5.73 | 3.0 | PASS |
| Kokage Droplet | light | 본문 / 표면 | `#0F2230` | `#FFFFFF` | 16.26 | 4.5 | PASS |
| Kokage Droplet | light | 보조 글자 / 창 바탕 | `#4E6B7E` | `#EEF8FE` | 5.23 | 4.5 | PASS |
| Kokage Droplet | light | 채움 단추 글자 / 강조 | `#FFFFFF` | `#1A72A8` | 5.23 | 4.5 | PASS |
| Kokage Droplet | light | 강조(UI 요소) / 표면 | `#1A72A8` | `#FFFFFF` | 5.23 | 3.0 | PASS |
| Kokage Droplet | dark | 본문 / 표면 | `#E6F4FC` | `#0F2230` | 14.48 | 4.5 | PASS |
| Kokage Droplet | dark | 보조 글자 / 창 바탕 | `#9CC0D6` | `#08151E` | 9.61 | 4.5 | PASS |
| Kokage Droplet | dark | 채움 단추 글자 / 강조 | `#08151E` | `#A8D8F6` | 12.16 | 4.5 | PASS |
| Kokage Droplet | dark | 강조(UI 요소) / 표면 | `#A8D8F6` | `#0F2230` | 10.70 | 3.0 | PASS |
| Kokage Deep Night | light | 본문 / 표면 | `#141A2B` | `#FFFFFF` | 17.32 | 4.5 | PASS |
| Kokage Deep Night | light | 보조 글자 / 창 바탕 | `#56627A` | `#F2F4F8` | 5.57 | 4.5 | PASS |
| Kokage Deep Night | light | 채움 단추 글자 / 강조 | `#FFFFFF` | `#1C2747` | 14.68 | 4.5 | PASS |
| Kokage Deep Night | light | 강조(UI 요소) / 표면 | `#1C2747` | `#FFFFFF` | 14.68 | 3.0 | PASS |
| Kokage Deep Night | dark | 본문 / 표면 | `#DCE3EF` | `#0B0F1A` | 14.83 | 4.5 | PASS |
| Kokage Deep Night | dark | 보조 글자 / 창 바탕 | `#8C9AB3` | `#05070D` | 7.09 | 4.5 | PASS |
| Kokage Deep Night | dark | 채움 단추 글자 / 강조 | `#05070D` | `#8BA9CF` | 8.32 | 4.5 | PASS |
| Kokage Deep Night | dark | 강조(UI 요소) / 표면 | `#8BA9CF` | `#0B0F1A` | 7.90 | 3.0 | PASS |
| Kokage White Flower | light | 본문 / 표면 | `#1A1C20` | `#FFFFFF` | 17.06 | 4.5 | PASS |
| Kokage White Flower | light | 보조 글자 / 창 바탕 | `#5D646E` | `#FBFCFE` | 5.82 | 4.5 | PASS |
| Kokage White Flower | light | 채움 단추 글자 / 강조 | `#FFFFFF` | `#3D4654` | 9.53 | 4.5 | PASS |
| Kokage White Flower | light | 강조(UI 요소) / 표면 | `#3D4654` | `#FFFFFF` | 9.53 | 3.0 | PASS |
| Kokage White Flower | dark | 본문 / 표면 | `#ECEEF1` | `#1A1C20` | 14.68 | 4.5 | PASS |
| Kokage White Flower | dark | 보조 글자 / 창 바탕 | `#9CA2AB` | `#121316` | 7.23 | 4.5 | PASS |
| Kokage White Flower | dark | 채움 단추 글자 / 강조 | `#121316` | `#C9CED6` | 11.75 | 4.5 | PASS |
| Kokage White Flower | dark | 강조(UI 요소) / 표면 | `#C9CED6` | `#1A1C20` | 10.79 | 3.0 | PASS |
| Kokage Ribbon | light | 본문 / 표면 | `#15171C` | `#FFFFFF` | 17.93 | 4.5 | PASS |
| Kokage Ribbon | light | 보조 글자 / 창 바탕 | `#3A3F47` | `#FFFFFF` | 10.60 | 4.5 | PASS |
| Kokage Ribbon | light | 채움 단추 글자 / 강조 | `#FFFFFF` | `#15171C` | 17.93 | 4.5 | PASS |
| Kokage Ribbon | light | 강조(UI 요소) / 표면 | `#15171C` | `#FFFFFF` | 17.93 | 3.0 | PASS |
| Kokage Ribbon | dark | 본문 / 표면 | `#FFFFFF` | `#000000` | 21.00 | 4.5 | PASS |
| Kokage Ribbon | dark | 보조 글자 / 창 바탕 | `#C9D6EA` | `#000000` | 14.29 | 4.5 | PASS |
| Kokage Ribbon | dark | 채움 단추 글자 / 강조 | `#000000` | `#5195E1` | 6.74 | 4.5 | PASS |
| Kokage Ribbon | dark | 강조(UI 요소) / 표면 | `#5195E1` | `#000000` | 6.74 | 3.0 | PASS |
| 브랜드 | - | 로고 #5195E1 / 흰 바탕 | `#5195E1` | `#FFFFFF` | 3.12 | 3.0 | PASS |
| 브랜드 | - | 로고 #5195E1 / 밤 #0C1222 | `#5195E1` | `#0C1222` | 5.99 | 3.0 | PASS |
| 브랜드 | - | 작은 로고 물빛 / 다크 위쪽 띠 | `#A8D8F6` | `#0D1428` | 12.04 | 3.0 | PASS |
| 브랜드 | - | 흰 로고 / 블루 타일 아래쪽 | `#FFFFFF` | `#3F82D2` | 3.94 | 3.0 | PASS |
| 브랜드 | - | 진한 블루 로고 / 하늘색 타일 | `#2F6DB8` | `#E4F3FD` | 4.63 | 3.0 | PASS |
| 브랜드 | - | #5195E1 작은 글자 / 흰 바탕 (금지 사례) | `#5195E1` | `#FFFFFF` | 3.12 | 4.5 | FAIL (의도된 금지 사례) |

OLED 효과, HiDPI, 실제 Qt/GTK 앱 화면 대비는 이 표로 대신하지 않는다. VM 스크린샷과 실기기 확인은 NOT TESTED.

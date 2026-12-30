# 같은 파일은 어느 버전에 들어 있을까요?

[English](release-match.md) · [HTML 예제](../examples/release-match.html) · [Python 예제](../examples/release_match.py)

두 사람에게서 `official-plugins.json`을 하나씩 받았습니다. 이름이 같고 크기도 모두 **37,640바이트**입니다. 같은 버전에서 받은 두 사본일까요?

이 저장소의 [release-match.html](../examples/release-match.html)을 열고 **Download raw file**로 저장하세요. 저장한 파일을 브라우저에서 열어 아래 세 가지를 차례로 눌러 보세요. 앱, 플러그인, 설치 파일이 필요 없습니다.

| 버튼 | 비교 대상 | 확인할 결과 |
| --- | --- | --- |
| 크기가 같은 두 명세 | 두 명세와 Agents.zip | 두 명세의 SHA-256이 다릅니다. 하나는 0.14.1, 다른 하나는 0.14.0에만 있어 공통 후보가 없습니다. |
| 네 버전에 든 두 도구 | Agents.zip과 Studio.zip | 두 파일 모두 네 버전에 그대로 들어 있습니다. |
| 단서를 하나 더하면 | 위 두 파일과 Input.zip | 이 예제의 Input.zip과 일치하는 기록은 0.15.0뿐입니다. |

## 이미 받은 파일이나 확인표로 대조하기

- **받은 파일 선택**에서 DMG, 도구 ZIP, 명세 또는 체크섬 파일을 고르세요. 파일당 1바이트 이상 16MiB 이하, 최대 40개, 합계 64MiB까지입니다. 이름을 바꿔도 크기와 SHA-256이 일치하면 원래 배포 파일명과 일치한 버전을 보여 줍니다. 보기에서 #1은 첫 번째로 전달된 파일입니다. 같은 항목을 다시 고르면 첫 번째 번호를 함께 표시합니다.
- [파일 확인표](file-receipt.ko.md)가 있다면 **확인표 열기**에서 `lazyest.files.v1` JSON 원본을 고릅니다. 확인표 한 장에는 최대 20개, 각 16MiB·총 32MiB 이내인 파일의 크기와 SHA-256이 순서대로 들어 있습니다. 이때 화면은 확인표의 기록만 읽습니다. 실제로 받은 파일이 그 기록과 같은지는 파일 확인표 예제에서 별도로 확인하세요.
- **표에 없음**이 하나라도 있으면 전체 판정을 보류합니다. 버전이 표 밖에 있거나 내용이 다를 수 있습니다. 공통 후보가 하나여도 그 버전의 파일이 전부 모였다는 뜻은 아닙니다.

예제는 파일을 열어 실행하거나 압축을 풀지 않습니다. 파일명이나 내용을 전송하지 않습니다. 비교 결과는 **결과 지우기**로 지울 수 있습니다. 확인표의 값만으로 대상을 짐작할 수 있으므로 필요한 사람과만 공유하세요. 서명, 배포자, 공증, 설치 가능 여부와 안전성은 이 실습에서 판정하지 않습니다.

## 같은 표를 Python으로 읽기

Python 3.9 이상에서 저장소 루트를 기준으로 실행합니다. [file_receipt.py](../examples/file_receipt.py)와 HTML을 예제와 같은 폴더에 두세요. Python은 HTML 안의 기준표만 읽습니다.

```sh
python3 -I -B examples/release_match.py
python3 -I -B examples/release_match.py -- ./official-plugins.json ./Input.zip
python3 -I -B examples/release_match.py --receipt ./lazyest-receipt.json
```

첫 명령은 실습입니다. 나머지 두 명령의 경로는 자신이 관리하는 로컬 파일로 바꾸세요. `common`에 공통 버전 번호, `items`에 파일별 결과가 나옵니다. `one`은 공통 후보 한 개, `several`은 여러 개, `mixed`는 개별 일치는 있지만 공통 후보가 없는 경우, `incomplete`는 미확인 항목이 있는 경우입니다. 종료값 0은 조회 완료, 2는 입력 또는 예제 파일 오류입니다.

## 비교 자료의 기준일

2026년 12월 29일 오후 7시 31분 한국 시간에 [GitHub 공개 배포 목록](https://github.com/lazyest-hyun/lazyest-apps-releases/releases)에서 확인한 메타데이터를 사용했습니다. [배포 파일 정보](https://docs.github.com/en/rest/releases/assets)의 이름·바이트·SHA-256만 버전별로 묶었습니다.

| 버전 | 기록한 배포 태그 | 항목 수 |
| --- | --- | ---: |
| 0.15.0 | v0.15.0 | 29 |
| 0.14.1 | v0.14.1, plugins-0.14.1 | 30 |
| 0.14.0 | v0.14.0, plugins-0.14.0 | 30 |
| 0.13.0 | v0.13.0, plugins-0.13.0 | 30 |

119건은 크기와 SHA-256 조합이 64가지입니다. 12월 31일 [0.15.0 배포 페이지](https://github.com/lazyest-hyun/lazyest-apps-releases/releases/tag/v0.15.0)의 29개 기록을 다시 대조했습니다. 나머지 90건은 당시 첨부파일 목록에서 찾을 수 없어 29일 기록으로만 표시합니다. 과거 버전의 재다운로드나 현재 최신판을 안내하는 표가 아닙니다.

[파일 확인표 실습](file-receipt.ko.md) · [다른 QA 예제](../README.ko.md)

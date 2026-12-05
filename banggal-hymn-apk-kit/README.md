# 방갈교회 찬송가 검색기 — 윈도우에서 GitHub Actions로 APK 빌드하기

윈도우 PC에 리눅스나 안드로이드 SDK를 직접 설치하지 않아도, GitHub에 파일을 올리기만 하면 자동으로 `.apk` 파일을 만들어 내려받을 수 있습니다.

## 1단계: 폴더 준비 및 한글 폰트 넣기
1. 내려받은 압축 파일(`banggal-hymn-apk-kit.zip`)의 압축을 풉니다.
2. 압축을 푼 폴더(`main.py`와 `buildozer.spec`이 있는 위치)에 한글 폰트 파일을 복사해 넣습니다.
   - `NanumGothic.ttf` (기존에 쓰시던 폰트)
   - `NanumGothicBold.ttf` (굵은 글씨 적용을 위해 꼭 함께 넣는 것을 권장합니다)

> 주의: `.github/workflows/build-apk.yml` 폴더와 파일은 숨김 폴더일 수 있으므로 그대로 유지해 주세요.

## 2단계: GitHub에 업로드하기
1. GitHub(https://github.com)에 로그인 후 **New repository**(새 저장소)를 만듭니다. (예: `banggal-hymn-app`)
2. 저장소 화면에서 **uploading an existing file**을 누르고, 1단계 폴더 안의 모든 파일과 `.github` 폴더를 끌어다 놓은 뒤 **Commit changes**를 누릅니다.
   - 또는 Git 명령어를 사용하신다면:
     ```bash
     git init
     git add .
     git commit -m "방갈교회 찬송가 UI 개선"
     git branch -M main
     git remote add origin https://github.com/내아이디/banggal-hymn-app.git
     git push -u origin main
     ```

## 3단계: APK 다운로드 및 갤럭시 탭 설치
1. GitHub 저장소 상단의 **Actions** 탭을 클릭합니다.
2. **Build Android APK** 작업이 초록색 체크 표시로 완료될 때까지 기다립니다. (첫 빌드는 약 15~20분 소요, 이후 캐시 적용 시 더 빠름)
3. 완료된 실행 항목을 클릭한 뒤 화면 하단 **Artifacts** 영역의 **`banggal-hymn-apk`**를 눌러 다운로드합니다.
4. 내려받은 ZIP 안의 `.apk` 파일을 갤럭시 탭으로 옮겨 실행하면 설치됩니다.

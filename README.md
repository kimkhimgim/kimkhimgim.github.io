# 제목 미정 — 블로그 생성기

글(마크다운)과 사진을 넣으면 사진을 두 색으로 디더링하고, 가벼운 정적 웹페이지를 만듭니다.

## 준비 (한 번만)

```
pip install pillow numpy markdown
```

## 글 올리기

1. `posts/` 안에 `날짜-주소` 이름으로 폴더를 만듭니다. 예: `posts/2026-12-10-baeksi/`
2. 그 안에 `index.md`를 쓰고, 쓰는 사진을 같은 폴더에 넣습니다.
3. GitHub Desktop에서 Commit → Push 합니다.
4. 1~2분 뒤 https://kimkhimgim.github.io/ 에 반영됩니다. (디더링과 페이지 생성은 GitHub 서버가 합니다.)

올리기 전에 내 컴퓨터에서 미리 보고 싶다면 `python3 build.py` 실행 후 `site/index.html`을 열면 됩니다.

`index.md` 형식:

```
---
title: 한국어 제목
title_en: English title        (없어도 됨)
date: 2026-12-10
tags: 장치, 인프라스트럭처
draft: true                    (true면 사이트에 안 올라감)
---

본문. 사진은 ![사진 설명](photo.jpg)

<!-- en -->

English body (없어도 됨)
```

글 주소는 `/p/폴더이름에서-날짜를-뺀-부분/`이 됩니다. 한 번 공개한 주소는 바꾸지 마세요.

## NFC 스티커

`stickers.txt`에 스티커 한 장당 한 줄씩 씁니다.

```
cave  | 동굴 | Cave | baeksi
```

스티커에는 `https://kimkhimgim.github.io/n/cave/`를 기록합니다. 마지막 칸(이어질 글)은 스티커를 잠근 뒤에도 바꿀 수 있습니다.
태그 용량을 고려해 코드는 짧은 영문 소문자로 쓰는 것이 좋습니다.

## 바꾸기 쉬운 곳

- 사이트 제목, 설명, 도메인, 디더링 방식, 두 색: `build.py` 위쪽 `설정`
- 화면 색과 글꼴: `static/style.css` 맨 위 `:root`

---
title: "Code Sign error: Provisioning profile XXXX can't be found 해결 방법"
date: 2011-11-21T08:29:39+00:00
draft: false
tags:
  - iOS
slug: fix-code-sign-error-provisioning-profile-cant-be-found
source_hash: 2db7bcde5e698e3c814cf6f5784d8f4c63b771852b3ac49ca86e614f02a287ef
translated_from: zh-cn
review_status: needs-human-review
---
최근 Xcode로 실제 기기에서 앱을 테스트하는데, device를 새로 추가해서 provision을 업데이트해야 했다. 기존 provision을 삭제하고, 새 provision을 내려받아 설치했더니 오류가 났다:
Code Sign error: Provisioning profile XXXX can't be found
google에서 [방법](http://www.cnblogs.com/baryon/archive/2010/05/06/1728968.html)을 하나 찾았지만, 텍스트 편집기를 내려받는 속도가 너무 느려서 직접 이 방법을 찾았다. 효과가 있었다. 아래와 같다:
project 안의 Build Settings로 가서 code signing indentity 항목을 클릭하고, “other...”를 누른 다음, 편집 창에 있는 기존 provision identifier(길게 이어진 번호)를 새 것으로 바꾸면 된다.
참고: provision identifier는 organizer에서 찾을 수 있다.

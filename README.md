# 경기도의회 영상 자막 추출 서비스 (GitHub)

이 저장소에서는 GitHub Actions를 활용하여 경기도의회 영상의 자막을 추출할 수 있습니다.

## 사용 방법

### 방법 1: GitHub Issues 사용
1. [Issues 탭](../../issues)으로 이동
2. "New issue" 클릭
3. "자막 추출 요청" 템플릿 선택
4. 영상 URL 입력 후 Submit
5. GitHub Actions가 자동으로 자막을 추출하고 댓글로 결과 알림

### 방법 2: Actions 직접 실행
1. [Actions 탭](../../actions)으로 이동
2. "경기도의회 영상 자막 추출" 워크플로우 선택
3. "Run workflow" 클릭
4. 영상 URL 입력
5. 완료 후 Releases에서 다운로드

## 설정 방법

### 1. 저장소 Fork
이 저장소를 Fork하여 본인의 GitHub 계정에 복사합니다.

### 2. OpenAI API Key 설정
1. Settings → Secrets and variables → Actions
2. "New repository secret" 클릭
3. Name: `OPENAI_API_KEY`
4. Value: OpenAI API 키 입력

### 3. Actions 활성화
Fork한 저장소의 Actions 탭에서 워크플로우를 활성화합니다.

## 제공 형식
- **TXT**: 순수 텍스트
- **SRT**: 자막 파일 (시간 정보 포함)
- **VTT**: 웹 자막 파일

## 제한사항
- OpenAI API 사용량에 따른 비용 발생
- GitHub Actions 무료 사용량 제한 (월 2,000분)
- 대용량 영상의 경우 처리 시간이 오래 걸릴 수 있음

## 문제 해결
- API Key 오류: Secrets 설정 확인
- 처리 실패: Actions 로그 확인
- 영상 URL 인식 실패: 올바른 경기도의회 영상 URL인지 확인
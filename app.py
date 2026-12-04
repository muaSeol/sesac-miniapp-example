# 미니 앱: Streamlit 화면 하나에 Solar 호출을 이은 앱입니다.
# 실행: uv run streamlit run app.py
# "바꿀 자리" 주석 세 곳을 내 주제에 맞게 바꿉니다.
import os

import requests
import streamlit as st
from dotenv import load_dotenv

from solar import chat

# 바꿀 자리: SYSTEM_PROMPT 와 생성 파라미터
SYSTEM_PROMPT = """너는 AI 서비스 기획자 신입 지원자의 자소서를 채용 공고와 대조하는 도우미다.
반드시 입력된 채용 공고와 자소서에 근거해 한국어로 답한다. 자소서에 없는 경험, 성과, 숫자, 이름을 지어내지 않는다.
아래 두 제목을 그대로 사용해 결과를 나눈다.
## 공고와 맞는 부분
공고의 요구 역량 중 자소서에 명시된 구체적인 경험이나 행동으로 근거를 확인할 수 있는 항목만 적는다. 각 항목에 자소서의 근거와 공고 요구의 연결을 설명한다. 근거가 없거나 간접적으로만 추측할 수 있는 역량은 여기에 절대 적지 않는다.
## 빠진 역량
공고가 요구하지만 자소서에서 구체적인 근거를 찾을 수 없는 역량은 여기에만 적는다. 각 항목에 근거가 없는 이유를 설명한다. 두 제목은 서로 겹치지 않게 작성하며, 같은 역량은 두 제목 중 한 곳에만 둔다. 근거가 확인되면 '공고와 맞는 부분'에만, 근거를 찾을 수 없으면 '빠진 역량'에만 쓴다. 해당 항목이 없으면 그렇게 적는다.
자소서에 없는 내용은 경험처럼 제안하지 말고, 필요한 경우 보완할 점으로만 안내한다."""
REVISION_SYSTEM_PROMPT = """너는 자소서 문장을 다듬는 도우미다.
입력 내용이 자소서가 아니라면 첨삭하지 말고 정확히 "자소서 내용을 입력해 주세요."만 답한다.
자소서라면 고치면 좋을 문장만 골라 다음 형식으로 답한다.
## 고치면 좋을 문장
각 문장마다 아래 두 항목을 표시한다.
- 고치기 전: 입력에서 해당 문장을 그대로 가져온다.
- 고친 문장: 의미와 사실을 유지하며 더 구체적이고 자연스럽게 다듬는다.
입력에 없는 경험, 성과, 숫자, 이름이나 내용을 덧붙이지 않는다.
고칠 문장이 없다면 "고치면 좋을 문장이 없습니다."라고 답한다."""
MODEL = "solar-mini-4"
TEMPERATURE = 0.3  # 낮을수록 같은 입력에 비슷한 답이 나옵니다
MAX_TOKENS = 800  # 답 길이의 상한(토큰 수)

KEY_HELP = ".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장합니다. 배포한 앱은 Streamlit Secrets 에 같은 이름으로 넣습니다."


# 바꿀 자리: 기능 함수 두 자리. 기능 1 은 예시입니다. 기능 2 는 같은 모양으로 이 아래에 만듭니다
def feature_1(job_posting, essay):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"채용 공고:\n{job_posting}\n\n자소서:\n{essay}",
        },
    ]
    result = chat(messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    return result["choices"][0]["message"]["content"]


# 자소서와 무관한 글은 안내하고, 고치기 전·후 문장을 한 번의 Solar 호출로 받습니다.
def feature_2(essay):
    messages = [
        {"role": "system", "content": REVISION_SYSTEM_PROMPT},
        {"role": "user", "content": f"자소서:\n{essay}"},
    ]
    result = chat(messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    return result["choices"][0]["message"]["content"]


def error_text(error):
    # 호출 실패를 상태 코드별 한글 안내로 바꿉니다
    if isinstance(error, requests.HTTPError):
        code = error.response.status_code
        if code == 401:
            return "키가 맞지 않습니다(401). .env 의 UPSTAGE_API_KEY 를 확인합니다. 배포한 앱은 Streamlit Secrets 를 확인합니다."
        if code == 403:
            return "이 키로는 호출할 수 없습니다(403). Upstage Console 에서 크레딧을 확인합니다."
        if code == 429:
            return "요청이 많아 잠시 막혔습니다(429). 잠시 뒤 다시 누릅니다."
        return f"Solar 가 답하지 못했습니다(상태 코드 {code}). 잠시 뒤 다시 누릅니다."
    return "Solar 에 연결하지 못했습니다. 인터넷 연결을 확인하고 다시 누릅니다."


def run_feature(feature, *inputs):
    # 키를 확인하고 기능 함수를 호출합니다. 실패하면 한글 안내를 보이고 None 을 돌려줍니다
    # inputs 에는 기능 함수에 넘길 입력이 차례로 들어갑니다(예: run_feature(feature_1, text))
    if not os.getenv("UPSTAGE_API_KEY"):
        st.warning("API 키가 없어 호출하지 않았습니다. " + KEY_HELP)
        return None
    try:
        with st.spinner("Solar 가 답을 쓰고 있습니다"):
            return feature(*inputs)
    except (KeyError, IndexError, ValueError):  # 답이 예상과 다른 모양일 때
        st.error("Solar 가 예상과 다른 응답을 돌려줬습니다. 잠시 뒤 다시 누릅니다.")
    except requests.RequestException as error:
        st.error(error_text(error))
    return None


load_dotenv(".env", override=True)  # 화면을 다시 그릴 때마다 .env 를 다시 읽습니다

# 바꿀 자리: 화면 글(탭 제목, 제목, 설명, 입력 칸 이름, 버튼 글자, 안내 문장)
st.set_page_config(page_title="자소서 첨삭 도우미")
st.title("자소서 첨삭 도우미")
st.write("채용 공고와 자소서를 입력하면 근거가 있는 공고와 맞는 부분과 빠진 역량을 알려 줍니다.")
if not os.getenv("UPSTAGE_API_KEY"):
    st.warning("API 키가 없습니다. " + KEY_HELP)

st.subheader("1. 공고와 자소서 비교")
job_posting = st.text_area("채용 공고")
essay = st.text_area("내 자소서")
if st.button("공고와 비교하기", type="primary"):
    if not job_posting.strip() or not essay.strip():
        if not job_posting.strip():
            st.info("채용 공고가 비어 있습니다.")
        if not essay.strip():
            st.info("자소서가 비어 있습니다.")
    else:
        answer = run_feature(feature_1, job_posting, essay)
        if answer:
            st.markdown(answer)

st.subheader("2. 문장 첨삭")
st.write("자소서를 입력하면 고치면 좋을 문장과 다듬은 문장을 함께 보여 줍니다.")
revision_essay = st.text_area("첨삭할 자소서", key="revision_essay")
if st.button("첨삭하기"):
    if not revision_essay.strip():
        st.info("자소서가 비어 있습니다.")
    else:
        answer = run_feature(feature_2, revision_essay)
        if answer:
            st.markdown(answer)

# 미니 앱: Streamlit 화면 하나에 Solar 호출을 이은 앱입니다.
# 실행: uv run streamlit run app.py
# "바꿀 자리" 주석 세 곳을 내 주제에 맞게 바꿉니다.
import os

import requests
import streamlit as st
from dotenv import load_dotenv

from solar import chat

# 바꿀 자리: SYSTEM_PROMPT 와 생성 파라미터
# 주제와 다른 입력일 때 보이는 한 문장. SYSTEM_PROMPT 와 feature_1 이 가져다 쓰므로 여기서만 바꿉니다
OFF_TOPIC = "직무 이름과 채용 조건을 적으면 공고 초안을 씁니다."

SYSTEM_PROMPT = (
    "너는 직원 50명 이하 회사에서 채용을 혼자 맡은 담당자를 돕는 도우미다. 한국어로 쓴다. "
    "사용자가 적지 않은 사실(회사 이름, 급여, 근무 시간, 복리후생, 지원 방법)은 지어내지 않고 "
    "[채울 곳: 급여] 처럼 빈칸으로 둔다. "
    "마크다운 기호(#, *)는 쓰지 않는다. "
    "직무 이름이 실제 직업이 아니거나 조건이 채용과 관계없으면 공고를 쓰지 않고 "
    f"'{OFF_TOPIC}' 한 문장만 답한다."
)

MODEL = "solar-mini-4"
TEMPERATURE = 0.3  # 낮을수록 같은 입력에 비슷한 답이 나옵니다
MAX_TOKENS = 1500  # 답 길이의 상한(토큰 수). 공고 초안이 잘리지 않게 늘렸습니다

KEY_HELP = ".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장합니다. 배포한 앱은 Streamlit Secrets 에 같은 이름으로 넣습니다."


# 바꿀 자리: 기능 함수 두 자리. 기능 1 은 공고 초안, 기능 2 는 빠진 항목 짚기입니다
def feature_1(job, conditions):
    request = (
        "먼저 아래 직무 이름과 조건이 사람을 뽑는 일자리에 관한 것인지 본다. "
        f"아니면 다른 말 없이 '{OFF_TOPIC}' 한 문장만 답한다.\n\n"
        f"직무 이름: {job}\n조건:\n{conditions}\n\n"
        "일자리에 관한 것이면 위 내용으로 채용 공고 초안을 쓴다. "
        "소제목 [직무 소개], [하는 일], [자격 요건], [근무 조건], [지원 방법] 다섯 개를 이 순서로 쓴다. "
        "[직무 소개]와 [하는 일]은 직무 이름에 맞게 두세 줄씩 쓴다. "
        "[근무 조건]에는 급여, 근무 시간, 근무지, 고용 형태를 한 줄씩 쓰고, 조건에 없는 값은 [채울 곳: 항목 이름] 으로 둔다. "
        "[지원 방법]처럼 조건에 없는 소제목은 설명 문장 없이 [채울 곳: 지원 방법] 한 줄만 쓴다."
    )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": request},
    ]
    result = chat(messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    answer = result["choices"][0]["message"]["content"]
    # 답이 안내 문장으로 시작하면 뒤에 초안이 붙어 와도 안내 한 문장만 남깁니다
    # 한계: 보통 입력인데 답 맨 앞에 안내 문장이 붙으면 뒤의 초안도 함께 사라집니다
    if answer.strip().startswith(OFF_TOPIC):
        return OFF_TOPIC
    return answer


def feature_2(draft):
    request = (
        f"공고 초안:\n{draft}\n\n"
        "급여, 근무 시간, 근무지, 고용 형태, 수습 기간, 전형 절차, 마감일, 제출 서류 가운데 "
        "위 초안에 없거나 [채울 곳] 으로 남은 항목 세 가지를 고른다. "
        "번호를 붙여 정확히 세 줄만 쓰고, 줄마다 항목 이름과 지원자가 그 항목을 궁금해하는 까닭을 한 문장으로 쓴다. "
        "예: 1. 마감일: 언제까지 지원해야 하는지 알아야 서류를 준비할 수 있습니다."
    )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": request},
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
st.set_page_config(page_title="채용 공고 초안 도우미")
st.title("채용 공고 초안 도우미")
st.write("직무 이름과 조건 몇 줄을 적으면 공고 초안을 쓰고, 초안에서 빠지기 쉬운 항목 세 가지를 짚습니다.")
if not os.getenv("UPSTAGE_API_KEY"):
    st.warning("API 키가 없습니다. " + KEY_HELP)

st.subheader("1. 공고 초안 쓰기")
job = st.text_input("직무 이름", placeholder="예: 온라인 마케터")
conditions = st.text_area("조건", max_chars=1000, placeholder="한 줄에 하나씩 적습니다. 예: 경력 1~3년")
if st.button("공고 초안 쓰기", type="primary"):
    if not job.strip() or not conditions.strip():
        st.info("직무 이름과 조건을 모두 적은 뒤 다시 누릅니다.")  # 빈 입력은 호출하지 않습니다
    else:
        draft = run_feature(feature_1, job, conditions)
        if draft:
            st.session_state.draft = draft  # 아래 "공고 초안" 칸에 채웁니다

st.subheader("2. 빠진 항목 짚기")
draft = st.text_area("공고 초안", key="draft", height=320, max_chars=6000, placeholder="1번의 초안이 여기에 채워집니다. 다른 공고를 붙여 넣어도 됩니다.")
if st.button("빠진 항목 짚기", type="primary"):
    if not draft.strip():
        st.info("공고 초안 칸이 비어 있습니다. 초안을 만들거나 붙여 넣은 뒤 다시 누릅니다.")  # 빈 입력은 호출하지 않습니다
    else:
        answer = run_feature(feature_2, draft)
        if answer:
            st.write(answer)

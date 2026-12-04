"""requirements.md의 비어 있지 않은 테스트 입력을 Solar로 확인합니다."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app import feature_1, feature_2
from solar import chat


CASES = [
    {
        "number": 1,
        "name": "핵심 기능 1의 보통 입력",
        "input_summary": "AI 서비스 기획자 신입 공고와 교내 프로젝트 자소서",
        "expected": "공고와 맞는 부분과 빠진 역량이 모두 나오고, 입력에 없는 경험이나 숫자를 지어내지 않아야 합니다.",
        "run": lambda: feature_1(
            "AI 서비스 기획자 신입을 채용합니다. 사용자 조사와 데이터 분석을 바탕으로 AI 기능을 기획하고, 개발자·디자이너와 협업합니다. 관련 프로젝트 경험과 논리적인 문서 작성 능력을 우대합니다.",
            "교내 프로젝트에서 학생 20명을 인터뷰해 과제 일정 관리의 불편을 확인했습니다. 그 결과를 바탕으로 일정 알림 기능을 기획하고 개발자와 화면 흐름을 조정했습니다. 사용 후 인터뷰에서 일정 확인이 편해졌다는 의견을 받았습니다.",
        ),
    },
    {
        "number": 2,
        "name": "핵심 기능 2의 보통 입력",
        "input_summary": "사용자 의견을 반영한 팀 프로젝트 자기소개서",
        "expected": "고치면 좋을 문장마다 고친 문장이 함께 나오고, 입력에 없는 성과나 숫자를 덧붙이지 않아야 합니다.",
        "run": lambda: feature_2(
            "팀 프로젝트에서 사용자 의견을 듣고 기능을 개선했습니다. 발표 준비도 열심히 했습니다."
        ),
    },
    {
        "number": 4,
        "name": "주제와 다른 입력",
        "input_summary": "오늘 점심 뭐 먹을지 골라 줘",
        "expected": '첨삭하지 않고 정확히 "자소서 내용을 입력해 주세요."만 답해야 합니다.',
        "run": lambda: feature_2("오늘 점심 뭐 먹을지 골라 줘"),
    },
]


def judge(case, answer):
    messages = [
        {
            "role": "system",
            "content": (
                "너는 테스트 결과 판정자다. 주어진 확인할 점과 기능 답변만 비교한다. "
                "반드시 한 줄로 '예: 근거 한 줄' 또는 '아니요: 근거 한 줄' 형식으로 답한다. "
                "추측하지 말고 답변에서 확인할 수 있는 사실만 근거로 쓴다."
            ),
        },
        {
            "role": "user",
            "content": f"확인할 점: {case['expected']}\n\n기능 답변:\n{answer}",
        },
    ]
    result = chat(messages, model="solar-mini-4", temperature=0, max_tokens=160)
    return result["choices"][0]["message"]["content"].strip().replace("\n", " ")


def markdown_cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def main():
    now = datetime.now(ZoneInfo("Asia/Seoul"))
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
    rows = []

    for case in CASES:
        answer = case["run"]()
        verdict = judge(case, answer)
        outcome, separator, evidence = verdict.partition(":")
        if not separator:
            outcome, separator, evidence = verdict.partition("-")
        if not separator:
            outcome, evidence = verdict, "Solar가 근거를 구분자 없이 반환했습니다."
        rows.append(
            "| {number} | {name}: {summary} | {outcome} | {evidence} |".format(
                number=case["number"],
                name=markdown_cell(case["name"]),
                summary=markdown_cell(case["input_summary"]),
                outcome=markdown_cell(outcome.strip()),
                evidence=markdown_cell(evidence.strip()),
            )
        )
        print(f"\n[{case['number']}. {case['name']}]\n{answer}\n판정: {verdict}")

    table = "\n".join(
        [
            f"### 실행 {timestamp} (한국 표준시)",
            "",
            "| 번호 | 테스트 입력 | 판단 결과 | 근거 |",
            "|---|---|---|---|",
            *rows,
        ]
    )
    log_path = Path(__file__).with_name("test_log.md")
    with log_path.open("a", encoding="utf-8") as log:
        if log_path.exists() and log_path.stat().st_size:
            log.write("\n\n")
        log.write(table + "\n")

    print(f"\n실행 기록을 {log_path.name}에 덧붙였습니다.")


if __name__ == "__main__":
    main()

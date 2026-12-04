"""화면을 띄우지 않고 app.py의 기능 함수에 테스트 입력을 전달합니다."""
import ast

from dotenv import load_dotenv

from solar import chat


load_dotenv(".env", override=True)


def load_features():
    with open("app.py", encoding="utf-8") as app_file:
        tree = ast.parse(app_file.read(), filename="app.py")

    needed_names = {
        "SYSTEM_PROMPT",
        "REVISION_SYSTEM_PROMPT",
        "MODEL",
        "TEMPERATURE",
        "MAX_TOKENS",
        "feature_1",
        "feature_2",
    }
    nodes = [
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id in needed_names
            for target in node.targets
        )
    ]
    nodes.extend(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in needed_names
    )
    module = ast.Module(body=nodes, type_ignores=[])
    namespace = {"chat": chat}
    exec(compile(module, "app.py", "exec"), namespace)
    return namespace


def main():
    features = load_features()
    cases = [
        (
            "1. 핵심 기능 1의 보통 입력",
            features["feature_1"],
            (
                "AI 서비스 기획자 신입을 채용합니다. 사용자 조사와 데이터 분석을 "
                "바탕으로 AI 기능을 기획하고, 개발자·디자이너와 협업합니다. "
                "관련 프로젝트 경험과 논리적인 문서 작성 능력을 우대합니다.",
                "교내 프로젝트에서 학생 20명을 인터뷰해 과제 일정 관리의 불편을 "
                "확인했습니다. 그 결과를 바탕으로 일정 알림 기능을 기획하고 "
                "개발자와 화면 흐름을 조정했습니다. 사용 후 인터뷰에서 일정 "
                "확인이 편해졌다는 의견을 받았습니다.",
            ),
        ),
        (
            "2. 핵심 기능 2의 보통 입력",
            features["feature_2"],
            ("팀 프로젝트에서 사용자 의견을 듣고 기능을 개선했습니다. 발표 준비도 열심히 했습니다.",),
        ),
        (
            "4. 핵심 기능 2의 주제와 다른 입력",
            features["feature_2"],
            ("오늘 점심 뭐 먹을지 골라 줘",),
        ),
    ]

    for title, feature, inputs in cases:
        print(f"\n=== {title} ===")
        print(feature(*inputs))


if __name__ == "__main__":
    main()

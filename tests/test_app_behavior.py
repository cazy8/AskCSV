import io
import pandas as pd
import pytest

import core.agent as agent
from core.agent import answer_question
from core.data_loader import load_uploaded_files
from core.sandbox import execute_code, validate_code


class UploadedFile:
    def __init__(self, name, content):
        self.name = name
        self.content = content
        self.size = len(content)

    def getvalue(self):
        return self.content


def test_load_uploaded_files_rejects_csv_under_minimum_rows():
    rows = ["col1,col2\n"] + [f"a,{i}" for i in range(249)]
    content = "\n".join(rows).encode("utf-8")
    uploaded = UploadedFile("small.csv", content)

    with pytest.raises(ValueError, match="at least 250 rows"):
        load_uploaded_files([uploaded])


def test_answer_question_returns_chart_for_chart_requests_without_api_key(monkeypatch):
    df = pd.DataFrame({"category": ["A", "B", "C"], "value": [10, 20, 30]})
    monkeypatch.setattr(agent, "_get_api_key", lambda: "")

    result = answer_question(df, "Sheet1", "make a bar chart of the values")

    assert result["answer_type"] == "chart"
    assert result["chart"] is not None


def test_sandbox_uses_the_uploaded_dataframe_for_titanic_death_count():
    df = pd.DataFrame({"Survived": [0, 1, 0, 0]})

    result = execute_code("result = int((df['Survived'] == 0).sum())", df)

    assert result == 3


def test_sandbox_blocks_file_reads_from_generated_code():
    with pytest.raises(ValueError, match="Disallowed attribute access"):
        validate_code("result = pd.read_csv('titanic.csv')")


def test_sandbox_requires_result_assignment():
    with pytest.raises(ValueError, match="assign its final output to result"):
        validate_code("df['Survived'].value_counts()")


def test_sandbox_blocks_dataframe_mutation():
    with pytest.raises(ValueError, match="cannot modify the loaded dataframe"):
        validate_code("df['Survived'] = 0\nresult = df")

    with pytest.raises(ValueError, match="Disallowed attribute access"):
        validate_code("result = df.drop('Survived', axis=1, inplace=True)")


def test_answer_question_displays_only_the_scalar_answer(monkeypatch):
    class FakeResponse:
        output_text = (
            '{"answer": 577, "answer_type": "integer", '
            '"code": "import pandas as pd\\nprint(577)"}'
        )

    class FakeResponses:
        def create(self, **kwargs):
            return FakeResponse()

    class FakeClient:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setattr(agent, "_get_api_key", lambda: "test-key")
    monkeypatch.setattr(agent, "OpenAI", FakeClient)

    result = answer_question(pd.DataFrame({"Sex": ["male"] * 577}), "Titanic", "How many men were there?")

    assert result == {"answer": "577", "answer_type": "text", "table": None, "chart": None}


def test_answer_question_uses_safe_scalar_code_for_the_final_answer(monkeypatch):
    class FakeResponse:
        output_text = (
            '{"answer": "unknown", "answer_type": "integer", '
            '"code": "result = int((df[\\\"Survived\\\"] == 0).sum())"}'
        )

    class FakeResponses:
        def create(self, **kwargs):
            return FakeResponse()

    class FakeClient:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setattr(agent, "_get_api_key", lambda: "test-key")
    monkeypatch.setattr(agent, "OpenAI", FakeClient)

    result = answer_question(
        pd.DataFrame({"Survived": [0, 1, 0]}),
        "Titanic",
        "How many people died?",
    )

    assert result["answer"] == "2"
    assert result["answer_type"] == "text"

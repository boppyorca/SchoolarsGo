"""AC-27: lọc theo khoảng hạn thì `notes` nhắc số bản chưa rõ hạn bị để ngoài danh sách. Gọi qua stdio."""

import re
from collections.abc import Iterator

import pytest

from tests.acceptance import postgres
from tests.acceptance.seed import CLOSED_NOTE, day, insert, milestone, row, sid

SEARCH = "searchScholarships"
RANGE = {"deadlineFrom": day(20).isoformat(), "deadlineTo": day(60).isoformat()}
# Không bản nào trong dữ liệu có hạn ở khoảng này
EMPTY_RANGE = {"deadlineFrom": day(200).isoformat(), "deadlineTo": day(300).isoformat()}
EXACT, REGION, ANYWHERE = "bản ghi đúng nước", "bản chỉ ghi khu vực", "học bổng"

# Đủ các kiểu `state = "unknown"`: không có mốc nào, chỉ có hạn nộp đơn vào trường (305), đợt trước đã qua
# còn đợt sau chưa công bố ngày (306)
UNDATED = [
    row(301, "Shannon Award", "Ireland"),
    row(302, "Liffey Award", "Ireland", degree="Bachelor, Master", min_gpa=3.0, min_ielts=6.5),
    row(303, "Corrib Award", "Ireland", degree="PhD"),
    row(304, "Boyne Award", "Ireland", degree=None),
    row(305, "Barrow Award", "Ireland", deadlines=[{**milestone(day(30)), "kind": "admission"}]),
    row(306, "Suir Award", "Ireland", deadlines=[milestone(day(-10)), milestone(None)]),
    row(311, "Pan Continental Rolling Award", "Europe", degree="Any", min_gpa=3.5),
    row(312, "Worldwide Rolling Award", "International", min_ielts=7.0),
    # Nhiều hơn số bản tối đa của một danh sách
    *(row(341 + n, f"Tagus Award {n}", "Portugal") for n in range(12)),
]
NOT_COUNTED = [
    # Có hạn: nằm trong RANGE, nằm ngoài EMPTY_RANGE
    row(321, "Erne Award", "Ireland", 40, min_gpa=3.0),
    row(322, "Foyle Award", "Ireland", 25),
    row(323, "Nore Award", "Ireland", -5),
    row(324, "Lee Award", "Ireland", is_active=False),
    # Hai kiểu `reopening`
    row(325, "Moy Award", "Ireland", key_info=f"Học bổng: Moy Award\n{CLOSED_NOTE}"),
    row(326, "Slaney Award", "Ireland", deadlines=[milestone(day(-30))]),
    # Không có link nguồn hợp lệ: công cụ bỏ hẳn, gọi lại không kèm khoảng hạn cũng không thấy
    row(327, "Bann Award", "Ireland", source_url=None),
]
# Chưa rõ hạn có sẵn trong seed: Neckar (bậc Any, GPA 2.5), Marne (Master), Arnhem (Any)
UNDATED_IN_SEED = 3


@pytest.fixture(scope="module", autouse=True)
def undated_rows(database) -> Iterator[None]:
    """Bản khu vực khớp mọi nước châu Âu, để trong seed chung thì đổi kết quả của test khác: xong là xóa."""
    rows = [*UNDATED, *NOT_COUNTED]
    with postgres.admin() as connection, connection.transaction():
        insert(connection, rows)
    yield
    with postgres.admin() as connection:
        ids = [item["id"] for item in rows]
        connection.execute("DELETE FROM v2.scholarships WHERE id = ANY(%s::uuid[])", (ids,))


def ask(country: str | None = "Ireland", **filters) -> tuple[str, dict]:
    return SEARCH, {"limit": 10, **({"country": country} if country else {}), **filters}


def reminders(outcome) -> list[str]:
    assert not outcome.is_error, outcome.text
    notes = outcome.data["notes"]
    return [note for note in notes if "chưa rõ hạn" in note.lower() and "deadlineFrom" in note]


def counts(outcome, *phrases: str) -> tuple[set[int], ...]:
    """Số đứng trước từng cụm trong dòng nhắc. Mỗi cụm chỉ được mang một số."""
    lines = reminders(outcome)
    assert len(lines) == 1, f"phải có đúng một dòng nhắc bản chưa rõ hạn, notes: {outcome.data['notes']}"
    assert "gọi lại" in lines[0].lower(), lines[0]
    return tuple({int(number) for number in re.findall(rf"(\d+) {phrase}", lines[0])} for phrase in phrases)


def assert_left_out(outcome) -> None:
    listed = set(outcome.ids()) & {item["id"] for item in UNDATED}
    assert not listed, f"bản chưa rõ hạn vẫn nằm trong items: {listed}"


def test_ac27_counts_exact_and_region_rows_apart(stdio):
    cases = [
        (ask(**RANGE), 6, 2),
        # Đếm mọi bản khớp, không phải số bản vừa một trang
        (ask(**RANGE, limit=1), 6, 2),
        (ask("Portugal", **RANGE), 12, 2),
        # Không có bản nào ghi đúng nước; nước ngoài châu Âu không kèm bản "Europe"
        (ask("Spain", **RANGE), 0, 2),
        (ask("Japan", **RANGE), 0, 1),
    ]
    outcomes = stdio.run(*(call for call, *_ in cases))
    for ((_, filters), exact, region), outcome in zip(cases, outcomes, strict=True):
        assert counts(outcome, EXACT, REGION) == ({exact}, {region}), filters
        assert_left_out(outcome)


def test_ac27_reminder_is_kept_when_nothing_is_in_range(stdio):
    ireland, spain, anywhere = stdio.run(
        ask(**EMPTY_RANGE), ask("Spain", **EMPTY_RANGE), ask(None, **EMPTY_RANGE)
    )
    for outcome in (ireland, spain, anywhere):
        assert (outcome.data["total"], outcome.data["items"]) == (0, [])
    assert counts(ireland, EXACT, REGION) == ({6}, {2})
    assert counts(spain, EXACT, REGION) == ({0}, {2})
    assert counts(anywhere, ANYWHERE) == ({UNDATED_IN_SEED + len(UNDATED)},)


def test_ac27_without_country_counts_every_scholarship(stdio):
    cases = [
        (ask(None, **RANGE), UNDATED_IN_SEED + len(UNDATED)),
        # Neckar, Arnhem, 303, 304, 311; GPA 2.4 thì thiếu cho Neckar và 311
        (ask(None, **RANGE, degree="PhD"), 5),
        (ask(None, **RANGE, degree="PhD", gpa=2.4), 3),
    ]
    outcomes = stdio.run(*(call for call, _ in cases))
    for ((_, filters), expected), outcome in zip(cases, outcomes, strict=True):
        assert counts(outcome, ANYWHERE) == ({expected},), filters
        # Không hỏi nước thì không có nước nào để mà "đúng"
        assert "đúng nước" not in reminders(outcome)[0], filters
        assert_left_out(outcome)


def test_ac27_one_end_of_the_range_is_enough(stdio):
    for name, outcome in zip(RANGE, stdio.run(*(ask(**{name: RANGE[name]}) for name in RANGE)), strict=True):
        assert counts(outcome, EXACT, REGION) == ({6}, {2}), name
        assert_left_out(outcome)


def test_ac27_count_follows_every_other_filter(stdio):
    """Bị loại vì bậc, GPA, IELTS thì không được đếm; không ghi bậc hay điểm tối thiểu thì vẫn được đếm."""
    cases = [
        ({"degree": "Master"}, 5, 2),
        ({"degree": "Bachelor"}, 2, 1),
        ({"degree": "PhD"}, 2, 1),
        # Ngay dưới và đúng bằng mức tối thiểu của 302, rồi cùng điểm ở thang 10
        ({"gpa": 2.9}, 5, 1),
        ({"gpa": 3.0}, 6, 1),
        ({"gpa": 7.5, "gpaScale": 10}, 6, 1),
        ({"gpa": 3.5}, 6, 2),
        ({"ielts": 6.0}, 5, 1),
        ({"ielts": 6.5}, 6, 1),
        ({"ielts": 7.0}, 6, 2),
        ({"gpa": 2.0, "ielts": 5.0}, 5, 0),
        ({"degree": "PhD", "gpa": 2.0}, 2, 0),
        ({"degree": "Bachelor", "gpa": 3.2, "ielts": 6.0}, 1, 0),
    ]
    outcomes = stdio.run(*(ask(**RANGE, **filters) for filters, *_ in cases))
    for (filters, exact, region), outcome in zip(cases, outcomes, strict=True):
        assert counts(outcome, EXACT, REGION) == ({exact}, {region}), filters
        assert_left_out(outcome)


def test_ac27_no_reminder_without_range_or_undated_rows(stdio):
    weak = {"gpa": 2.0, "ielts": 5.0}
    everyone, doctoral, dated, nothing, no_such_place = stdio.run(
        ask(),
        ask(degree="PhD"),
        # Hỏi Canada thì chỉ còn 312 có thể khớp, mà 312 đòi IELTS 7.0
        ask("Canada", **RANGE, **weak),
        ask("Canada", **EMPTY_RANGE, **weak),
        ask("Zorblaxia", **RANGE),
    )
    for outcome in (everyone, doctoral, dated, nothing, no_such_place):
        assert reminders(outcome) == []
    # Gọi không kèm khoảng hạn thì thấy đúng các bản mà dòng nhắc đã đếm
    unknown = [item["id"] for item in doctoral.data["items"] if item["state"] == "unknown"]
    assert set(unknown) == {sid(303), sid(304), sid(311)}
    assert dated.data["items"]
    assert (nothing.data["total"], nothing.data["items"]) == (0, [])
    assert (no_such_place.data["total"], no_such_place.data["items"]) == (None, [])


def test_ac27_total_items_and_order_are_unchanged(stdio):
    def shown(number: int, match: str, offset: int) -> tuple:
        return sid(number), match, "open", day(offset).isoformat()

    erne, foyle = shown(321, "exact", 40), shown(322, "exact", 25)
    europe, worldwide = shown(131, "region", 35), shown(132, "region", 45)
    cases = [
        (ask(**RANGE), 4, [foyle, erne, europe, worldwide]),
        (ask(**RANGE, limit=3), 4, [foyle, erne, europe]),
        # Có ghi GPA thì đứng trước bản không ghi
        (ask(**RANGE, gpa=3.2), 4, [erne, foyle, europe, worldwide]),
        (ask(**RANGE, gpa=2.5), 3, [foyle, europe, worldwide]),
        (ask(deadlineTo=day(30).isoformat()), 1, [foyle]),
        (ask(deadlineFrom=day(36).isoformat()), 2, [erne, worldwide]),
    ]
    outcomes = stdio.run(*(call for call, *_ in cases))
    for ((_, filters), total, expected), outcome in zip(cases, outcomes, strict=True):
        assert not outcome.is_error, (filters, outcome.text)
        items = [
            (item["id"], item["countryMatch"], item["state"], item["deadline"])
            for item in outcome.data["items"]
        ]
        assert (outcome.data["total"], items) == (total, expected), filters

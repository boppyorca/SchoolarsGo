"""Lọc theo khoảng hạn: bản chưa rõ hạn không nằm trong danh sách nhưng `notes` phải nói còn bao nhiêu bản."""

from datetime import date

import pytest

from chatbot.mcp.places import UNKNOWN_PLACE, read_place
from tests.test_mcp_tools import milestone, row, search

GERMANY = read_place("Đức")
RANGE = (date(2027, 1, 1), date(2027, 4, 30))
DATED = row("dated", deadlines=[milestone("2027-03-01")])
UNDATED = [
    row("nothing"),
    row("admissionOnly", deadlines=[milestone("2027-02-01", kind="admission")]),
    # Đợt trước đã qua, đợt sau chưa công bố ngày
    row("nextRound", deadline=None, deadlines=[milestone("2026-11-01"), milestone(None)]),
    row("europe", country="Europe"),
]


def reminders(found: dict) -> list[str]:
    return [note for note in found["notes"] if "deadlineFrom" in note]


def test_undated_rows_are_counted_but_not_listed():
    found = search(*UNDATED, DATED, limit=1, place=GERMANY, days=RANGE)
    assert (found["total"], [item["id"] for item in found["items"]]) == (1, ["dated"])
    assert reminders(found) == [
        "Còn 3 bản ghi đúng nước, 1 bản chỉ ghi khu vực hoặc quốc tế khớp các điều kiện khác nhưng chưa rõ "
        "hạn nên không nằm trong danh sách này: gọi lại không kèm deadlineFrom, deadlineTo để xem. Khi đó "
        "bản có hạn xếp trước, chưa thấy thì lọc thêm nước hoặc bậc."
    ]


def test_without_country_the_reminder_has_one_number():
    (note,) = reminders(search(*UNDATED, DATED, days=RANGE))
    assert note.startswith("Còn 4 học bổng khớp các điều kiện khác nhưng chưa rõ hạn")
    assert "đúng nước" not in note


def test_reminder_is_kept_when_the_list_is_empty():
    found = search(UNDATED[0], place=GERMANY, days=RANGE)
    assert (found["total"], found["items"]) == (0, [])
    assert found["notes"][0].startswith("Không có học bổng còn mở nào khớp mọi điều kiện")
    assert "1 bản ghi đúng nước, 0 bản chỉ ghi khu vực" in found["notes"][1]


@pytest.mark.parametrize(
    "other",
    [
        # Có hạn, nằm ngoài khoảng được hỏi
        row("tooEarly", deadlines=[milestone("2026-12-30")]),
        row("closed", deadlines=[milestone("2026-12-01")]),
        row("reopening", deadline=None, deadlines=[milestone("2026-12-01")]),
        row("france", country="France"),
        row("doctoral", degree="PhD"),
        row("highGpa", min_gpa=3.9),
        row("highIelts", min_ielts=8.0),
        # Gọi lại cũng không thấy vì công cụ bỏ hẳn bản không có link nguồn
        row("noLink", source_url=None),
    ],
    ids=lambda record: record["id"],
)
def test_other_rows_are_not_counted(other):
    asked = {"place": GERMANY, "degree": "Master", "gpa4": 3.0, "ielts": 6.0, "days": RANGE}
    assert reminders(search(other, **asked)) == []
    (note,) = reminders(search(other, UNDATED[0], **asked))
    assert "1 bản ghi đúng nước, 0 bản chỉ ghi khu vực" in note


def test_no_reminder_when_there_is_nothing_to_remind():
    assert reminders(search(DATED, place=GERMANY, days=RANGE)) == []
    # Không lọc theo hạn thì các bản đó đã nằm trong danh sách
    everything = search(*UNDATED, DATED, place=GERMANY)
    assert everything["total"] == 5 and reminders(everything) == []
    # Chưa tìm gì thì cũng chưa đếm gì
    assert search(*UNDATED, place=read_place("Zorblaxia"), days=RANGE)["notes"] == [UNKNOWN_PLACE]

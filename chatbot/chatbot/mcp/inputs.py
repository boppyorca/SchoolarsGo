"""Kiểu đầu vào của các công cụ: trần độ dài, khoảng giá trị và lời mô tả cho Claude."""

import re
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from chatbot.mcp.eligibility import to_gpa4

MAX_TEXT_CHARS = 200
MAX_CERTIFICATES = 5
# Số học bổng nhiều nhất của một lượt gọi; câu ghi chú trong kết quả cũng đọc từ đây
MAX_LIMIT = 10
SHOWN_ERRORS = 3
ISO_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


class InputError(Exception):
    """Đầu vào sai mà lời báo do code viết, không chứa giá trị người dùng nhập."""


def _iso_day(value):
    # pydantic nhận cả số giây và ngày kèm giờ, dễ hiểu nhầm ngày người dùng muốn hỏi
    if value is None or (isinstance(value, str) and ISO_DAY.fullmatch(value)):
        return value
    raise ValueError("ngày phải viết dạng YYYY-MM-DD")


Text = Annotated[str, Field(max_length=MAX_TEXT_CHARS)]
Degree = Literal["Bachelor", "Master", "PhD"]
Gpa = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]
GpaScale = Annotated[Literal[4, 5, 10, 100], Field(description="Thang của gpa, mặc định 4")]
Ielts = Annotated[float, Field(ge=0, le=9, allow_inf_nan=False)]
Day = Annotated[date | None, BeforeValidator(_iso_day)]
Limit = Annotated[int, Field(ge=1, le=MAX_LIMIT, description="Số học bổng trả về, mặc định 5")]


class Certificate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Annotated[Text, Field(description='Tên chứng chỉ, ví dụ "IELTS", "TOEFL iBT", "TOEIC"')]
    score: Annotated[float, Field(ge=0, le=1000, allow_inf_nan=False)]


Certificates = Annotated[list[Certificate], Field(max_length=MAX_CERTIFICATES)]


class Profile(BaseModel):
    """Chỉ điền điều người dùng đã nói. Thiếu mục nào thì mục đó là chưa rõ."""

    model_config = ConfigDict(extra="forbid")

    gpa: Gpa | None = None
    gpaScale: GpaScale = 4
    certificates: Certificates = []
    targetDegree: Degree | None = None

    def to_columns(self) -> dict:
        """Tên cột như bảng profiles của backend, để đưa vào luật xét điều kiện."""
        return {
            "gpa": gpa4_of(self.gpa, self.gpaScale),
            "certificates": [certificate.model_dump() for certificate in self.certificates],
            "target_degree": self.targetDegree,
        }


def gpa4_of(gpa: float | None, scale: int) -> float | None:
    if gpa is None:
        return None
    if gpa > scale:
        raise InputError("gpa lớn hơn thang điểm gpaScale. Kiểm lại thang điểm.")
    return to_gpa4(gpa, scale)


def input_error_text(error: ValidationError) -> str:
    """Tên tham số và lý do. `msg` của pydantic chỉ nhắc điều kiện của kiểu, không chép giá trị sai."""
    problems = []
    for problem in error.errors(include_input=False, include_url=False, include_context=False)[:SHOWN_ERRORS]:
        # Trường lạ thì phần cuối của `loc` là chữ người gọi tự đặt
        place = problem["loc"][:-1] if problem["type"] == "extra_forbidden" else problem["loc"]
        problems.append(f"{'.'.join(map(str, place)) or 'tham số'}: {problem['msg']}")
    return f"Đầu vào không hợp lệ. {'; '.join(problems)}"

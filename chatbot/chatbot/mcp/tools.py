"""Các công cụ mà Claude nhìn thấy: tên, tham số, lời mô tả. Mỗi công cụ có một file riêng làm việc thật."""

from collections.abc import Callable
from datetime import date
from functools import partial
from typing import Annotated

from mcp.server import MCPServer
from mcp.types import CallToolResult, ToolAnnotations
from pydantic import Field

from chatbot.data.open_filter import vn_today
from chatbot.mcp.detail import get_scholarship
from chatbot.mcp.inputs import (
    Certificates,
    Day,
    Degree,
    Gpa,
    GpaScale,
    Ielts,
    InputError,
    Limit,
    Profile,
    Text,
    gpa4_of,
)
from chatbot.mcp.limits import SqlThreads
from chatbot.mcp.places import read_place
from chatbot.mcp.rank_client import RankClient
from chatbot.mcp.recommend import recommend_scholarships
from chatbot.mcp.result import success
from chatbot.mcp.search import Filters, search_scholarships
from chatbot.mcp.store import Store

READ_ONLY = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)
SEARCH_ABOUT = (
    "Tìm học bổng còn mở trong dữ liệu ScholarsGo (dành cho sinh viên Việt Nam), lọc theo nước, bậc học, "
    "điểm của người hỏi và khoảng hạn nộp. Học bổng không ghi mức điểm tối thiểu vẫn được giữ, xếp sau và "
    "nêu trong unknownCriteria. Lọc theo khoảng hạn thì bản chưa rõ hạn không nằm trong items, notes nêu số "
    "bản đó. Chỉ nói những gì có trong kết quả, kèm sourceUrl."
)
GET_ABOUT = (
    "Xem chi tiết một học bổng theo id (lấy từ kết quả tìm kiếm) hoặc theo tên, đưa đúng một trong hai. Có "
    "profile thì xét thêm điều kiện: pass là đạt, fail là thiếu, unknown là chưa rõ. Kết quả có candidates "
    "nghĩa là tên khớp nhiều học bổng: hỏi lại người dùng, đừng tự chọn."
)
RECOMMEND_ABOUT = (
    "Gợi ý học bổng còn mở theo ngành muốn học, đã bỏ các bản mà người hỏi chắc chắn thiếu điều kiện. "
    "score (0–1) là mức gần giữa ngành và nội dung học bổng, không phải khả năng trúng tuyển. rankedBy = "
    "deadline nghĩa là chưa chấm được, danh sách chỉ xếp theo hạn nộp. checks có unknown thì nói là chưa rõ."
)
FIELD_ABOUT = 'Ngành muốn học, LUÔN dịch sang tiếng Anh, ví dụ "data science", "public health"'


def add_tools(
    server: MCPServer, store: Store, ranker: RankClient, today: Callable[[], date] = vn_today
) -> None:
    threads = SqlThreads()

    @server.tool(description=SEARCH_ABOUT, annotations=READ_ONLY)
    async def searchScholarships(
        country: Annotated[Text | None, Field(description='Nước muốn học, ví dụ "Germany", "Anh"')] = None,
        degree: Annotated[Degree | None, Field(description="Bậc học muốn theo")] = None,
        gpa: Annotated[Gpa | None, Field(description="GPA của người hỏi, theo thang gpaScale")] = None,
        gpaScale: GpaScale = 4,
        ielts: Annotated[Ielts | None, Field(description="Điểm IELTS của người hỏi")] = None,
        deadlineFrom: Annotated[Day, Field(description="Hạn nộp từ ngày này, YYYY-MM-DD")] = None,
        deadlineTo: Annotated[Day, Field(description="Hạn nộp tới hết ngày này, YYYY-MM-DD")] = None,
        limit: Limit = 5,
    ) -> CallToolResult:
        if deadlineFrom and deadlineTo and deadlineFrom > deadlineTo:
            raise InputError("deadlineFrom phải trước hoặc bằng deadlineTo.")
        dated = deadlineFrom or deadlineTo
        filters = Filters(
            place=read_place(country) if country and country.strip() else None,
            degree=degree,
            gpa4=gpa4_of(gpa, gpaScale),
            ielts=ielts,
            days=(deadlineFrom or date.min, deadlineTo or date.max) if dated else None,
        )
        return success(await threads.run(partial(search_scholarships, store, filters, limit, today())))

    @server.tool(description=GET_ABOUT, annotations=READ_ONLY)
    async def getScholarship(
        id: Annotated[Text | None, Field(description="id của học bổng")] = None,
        name: Annotated[Text | None, Field(description="Tên học bổng, không kèm câu hỏi")] = None,
        profile: Annotated[Profile | None, Field(description="Hồ sơ người hỏi để xét điều kiện")] = None,
    ) -> CallToolResult:
        if (id is None) == (name is None):
            raise InputError("Đưa đúng một trong hai: id hoặc name.")
        columns = profile.to_columns() if profile else None
        return success(await threads.run(partial(get_scholarship, store, id, name, columns, today())))

    @server.tool(description=RECOMMEND_ABOUT, annotations=READ_ONLY)
    async def recommendScholarships(
        field: Annotated[Text, Field(description=FIELD_ABOUT)],
        targetDegree: Annotated[Degree | None, Field(description="Bậc học muốn theo")] = None,
        targetCountry: Annotated[
            Text | None, Field(description="Nước muốn học, chỉ lấy đúng nước này")
        ] = None,
        gpa: Annotated[Gpa | None, Field(description="GPA của người hỏi, theo thang gpaScale")] = None,
        gpaScale: GpaScale = 4,
        certificates: Annotated[Certificates | None, Field(description="Chứng chỉ tiếng Anh đã có")] = None,
        limit: Limit = 5,
    ) -> CallToolResult:
        if not field.strip():
            raise InputError("field không được để trống.")
        place = read_place(targetCountry) if targetCountry and targetCountry.strip() else None
        profile = Profile(
            gpa=gpa, gpaScale=gpaScale, certificates=certificates or [], targetDegree=targetDegree
        )
        found = await recommend_scholarships(
            threads, store, ranker, field.strip(), place, profile.to_columns(), limit, today()
        )
        return success(found)

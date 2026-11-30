# AI gợi ý học bổng: Phần 1 (hợp đồng v1 + `ai/` chạy mock) — kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Mục tiêu:** chốt hợp đồng `/v1/rank` + `/v1/similar` + `/health` bằng file mẫu dùng chung, và dựng dịch vụ `ai/` (FastAPI, `RANK_MODEL=mock`) trả đúng các file mẫu đó, có CI bắt buộc. Sau phần này, BE (Phần 3) và AI (Phần 4) làm song song được.

**Kiến trúc:** `contracts/rank/*.json` là nguồn sự thật duy nhất. Pydantic (`ai/app/schemas.py`) đọc request mẫu, ranker `mock` sinh ra đúng response mẫu. Test so khớp từng byte JSON nên file mẫu không thể lệch khỏi code. Ranker `mock` chấm theo cosine trên tập từ: xác định, không tải model, chạy được trong CI.

**Công nghệ:** Python 3.11, uv, FastAPI, Pydantic 2, pytest, ruff, GitHub Actions (`astral-sh/setup-uv`).

**Thiết kế gốc:** `docs/plans/aiRecommend.md` (mục 3, 5, Phần 1).

---

## Điều kiện trước khi bắt đầu (bắt buộc)

1. **K1–K4 của kiểm định 29/11 đã xong:** #74 đã merge vào `dev`, CI 4/4 xanh, ruleset đã sửa, C18–C22 đã chốt, `GEMINI_MODEL` đã ghim. Chưa xong thì **dừng**.
2. Có tài khoản GitHub của từng vai trò để ghi CODEOWNERS (Task 8): `FE_HANDLE`, `BE_HANDLE`, `AI_HANDLE`. Chưa có thì hỏi nhóm trước Task 8. Các task khác vẫn làm được.
3. Máy có `uv` (`uv --version`; chưa có thì `brew install uv`). uv tự tải Python 3.11 nếu máy chưa có.

## Bản đồ file

| File | Việc |
|---|---|
| `contracts/rank/*.json` | 9 file mẫu: `health`, `rankRequest`, `rankResponse`, `similarRequest`, `similarResponse`, 4 file `error*` |
| `ai/pyproject.toml`, `ai/uv.lock`, `ai/.python-version` | dự án uv, khóa phiên bản |
| `ai/app/config.py` | đọc `RANK_KEY`, `RANK_MODEL`; thiếu khóa thì không khởi động |
| `ai/app/schemas.py` | Pydantic cho mọi request / response, `extra="ignore"`, hằng giới hạn |
| `ai/app/text.py` | `tokenize()` dùng chung (giữ dấu tiếng Việt) |
| `ai/app/cache.py` | `VectorCache`: LRU theo `(id, contentHash)` |
| `ai/app/reasons.py` | lý do theo mẫu câu tiếng Việt (`field`, `experience`, `requirement`), tối đa 3 |
| `ai/app/rankers/base.py` | `profile_query()`, `skip_code()`: các ranker sau dùng lại |
| `ai/app/rankers/mock.py` | `MockRanker.rank()` / `.similar()` |
| `ai/app/rankers/__init__.py` | `build_ranker(name)` |
| `ai/app/errors.py` | `ApiError` + định dạng lỗi `{error: {code, message}}` cho mọi lỗi |
| `ai/app/auth.py` | `x-internal-key` (so bằng `hmac.compare_digest` trên bytes) |
| `ai/app/limits.py` | tối đa 200 mục, body tối đa 1 MB |
| `ai/app/main.py` | `create_app(settings)`, `create_app_from_env()` (uvicorn `--factory`), log không chứa nội dung |
| `ai/tests/*` | `conftest`, `test_config`, `test_schemas`, `test_text`, `test_cache`, `test_reasons`, `test_mock`, `test_health`, `test_api` |
| `ai/README.md` | cách chạy, test, quy ước |
| `.github/workflows/ci.yml` | thêm job `ai` "AI (ruff + pytest, mock)" |
| `.github/CODEOWNERS` | `contracts/`, `docs/rankContract.md`, `ai/` |
| `docs/rankContract.md` | viết lại thành hợp đồng v1 đã chốt |
| `.gitignore` | thêm rác Python |

**Quy ước tên:** file / thư mục do dự án đặt dùng camelCase (`rankRequest.json`). Code Python theo PEP 8 (`snake_case`), riêng tên trường Pydantic giữ đúng tên trong JSON (`contentHash`, `minGpa4`), nên ruff không bật nhóm luật `N`. Hook quy ước của repo (`.claude/hooks`) chỉ quét `backend/src` và `frontend/src`, không chạm `ai/`.

---

### Task 0: Nhánh làm việc

- [ ] **Bước 1: Kiểm điều kiện và tạo nhánh từ `dev`**

```bash
cd /Users/hosynguyen/SchoolarsGo
git fetch origin
git merge-base --is-ancestor 341f6ae origin/dev && echo "dev đã có #74"
git switch -c feat/aiContract origin/dev
git status --short
```

Kỳ vọng: in ra `dev đã có #74`; nhánh mới chỉ còn các file chưa track sẵn có của người dùng (ví dụ `docs/plans/input.md`). Không có dòng `dev đã có #74` thì **dừng** (chưa đạt K1).

---

### Task 1: Khung dự án `ai/`, cấu hình, chọn ranker

**Files:**
- Create: `ai/.python-version`, `ai/pyproject.toml`, `ai/uv.lock` (do uv sinh), `ai/app/__init__.py`, `ai/app/config.py`, `ai/app/rankers/__init__.py`, `ai/app/rankers/mock.py`
- Modify: `.gitignore` (thêm cuối file)
- Test: `ai/tests/test_config.py`

- [ ] **Bước 1: Tạo dự án uv**

`ai/.python-version`:
```
3.11
```

`ai/pyproject.toml`:
```toml
[project]
name = "scholarsgo-ai"
version = "0.1.0"
description = "Dịch vụ xếp hạng học bổng /v1/rank của ScholarsGo"
requires-python = ">=3.11,<3.12"
dependencies = [
  "fastapi>=0.115,<1",
  "uvicorn[standard]>=0.30,<1",
  "pydantic>=2.7,<3",
]

[dependency-groups]
dev = [
  "pytest>=8",
  "httpx>=0.27,<1",
  "ruff>=0.6,<1",
]

[tool.uv]
package = false

[tool.ruff]
line-length = 110
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

Thêm vào cuối `.gitignore`:
```
# Python (ai/)
.venv/
__pycache__/
.pytest_cache/
.ruff_cache/
```

`ai/app/__init__.py`: file rỗng.

Chạy:
```bash
cd ai && uv lock && uv sync
```
Kỳ vọng: tạo `ai/uv.lock` và `ai/.venv/`, không lỗi.

- [ ] **Bước 2: Viết test (chưa có code)**

`ai/tests/test_config.py`:
```python
import pytest

from app.config import load_settings
from app.rankers import build_ranker


def test_load_settings_requires_rank_key(monkeypatch):
    monkeypatch.delenv("RANK_KEY", raising=False)
    with pytest.raises(RuntimeError, match="RANK_KEY"):
        load_settings()


def test_load_settings_reads_env(monkeypatch):
    monkeypatch.setenv("RANK_KEY", "k")
    monkeypatch.setenv("RANK_MODEL", "mock")
    settings = load_settings()
    assert settings.rank_key == "k"
    assert settings.rank_model == "mock"


def test_unknown_ranker_stops_startup():
    with pytest.raises(ValueError, match="RANK_MODEL"):
        build_ranker("khongCo")
```

- [ ] **Bước 3: Chạy, kỳ vọng FAIL**

Run: `cd ai && uv run pytest tests/test_config.py -q`
Kỳ vọng: lỗi `ModuleNotFoundError: No module named 'app.config'`.

- [ ] **Bước 4: Viết code**

`ai/app/config.py`:
```python
import os
from dataclasses import dataclass

MAX_BODY_BYTES = 1_000_000


@dataclass(frozen=True)
class Settings:
    rank_key: str
    rank_model: str = "mock"
    max_body_bytes: int = MAX_BODY_BYTES


def load_settings() -> Settings:
    rank_key = os.environ.get("RANK_KEY", "")
    # Space công khai: thiếu khóa thì dừng luôn, không mở route cho ai cũng gọi được
    if not rank_key:
        raise RuntimeError("Thiếu biến môi trường RANK_KEY")
    rank_model = os.environ.get("RANK_MODEL", "mock")
    return Settings(rank_key=rank_key, rank_model=rank_model)
```

`ai/app/rankers/mock.py` (bản khung, Task 5 thay toàn bộ):
```python
class MockRanker:
    """Chấm theo số từ trùng: kết quả xác định, không tải model. Dùng cho dev, CI và file mẫu hợp đồng."""

    name = "mock-1"
    ready = True
```

`ai/app/rankers/__init__.py`:
```python
from app.rankers.mock import MockRanker

RANKERS = {"mock": MockRanker}


def build_ranker(name: str) -> MockRanker:
    ranker_class = RANKERS.get(name)
    # tfidf / embed thêm ở Phần 4; tên lạ thì dừng lúc khởi động thay vì chạy nhầm model
    if ranker_class is None:
        raise ValueError(f"RANK_MODEL không hỗ trợ: {name}")
    return ranker_class()
```

- [ ] **Bước 5: Chạy, kỳ vọng PASS**

Run: `cd ai && uv run pytest tests/test_config.py -q && uv run ruff check . && uv run ruff format --check .`
Kỳ vọng: `3 passed`, ruff `All checks passed!`, `... files already formatted`.

- [ ] **Bước 6: Commit**

```bash
git add .gitignore ai/.python-version ai/pyproject.toml ai/uv.lock ai/app/__init__.py ai/app/config.py ai/app/rankers/__init__.py ai/app/rankers/mock.py ai/tests/test_config.py
git commit -m "feat: khung dịch vụ ai/ (uv, cấu hình RANK_KEY, chọn ranker)"
```

---

### Task 2: Schema Pydantic + file mẫu request

**Files:**
- Create: `ai/app/schemas.py`, `contracts/rank/health.json`, `contracts/rank/rankRequest.json`, `contracts/rank/similarRequest.json`, `ai/tests/conftest.py`
- Test: `ai/tests/test_schemas.py`

- [ ] **Bước 1: Tạo file mẫu request**

`contentHash` là sha256 (hex) của đúng chuỗi `text`. BE (Phần 3) phải dựng ra đúng các giá trị này. Kiểm lại bằng:
`python3 -c "import hashlib;print(hashlib.sha256('<text>'.encode()).hexdigest())"`.

`contracts/rank/health.json`:
```json
{ "ok": true, "model": "mock-1", "ready": true }
```

`contracts/rank/rankRequest.json`:
```json
{
  "profile": {
    "current": { "degree": "bachelor", "field": "computer science" },
    "target": { "degree": "master", "field": "data science", "country": "GB", "intake": "2027-09" },
    "gpa4": 3.4,
    "nationality": "VN",
    "birthYear": 2003,
    "certificates": [{ "type": "ielts", "score": 7.0 }],
    "experience": "2 năm làm backend; phân tích dữ liệu y tế",
    "bio": "Muốn học sâu về khoa học dữ liệu"
  },
  "items": [
    {
      "id": "00000000-0000-4000-8000-000000000001",
      "contentHash": "efddb260167684ccb99ef0ae7175d9efe21e35732044da3ee3114f0e0f2712f2",
      "title": "Chevening Scholarship",
      "text": "Chevening Scholarship · Master in data science and backend engineering · computer science",
      "requirements": { "minGpa4": 3.2, "minIelts": 6.5, "degrees": ["master"] }
    },
    {
      "id": "00000000-0000-4000-8000-000000000002",
      "contentHash": "f440a75d9d0147dfd68cfc703600179c982ff397b791606c4b68da90cd3f5ab9",
      "title": "Erasmus Mundus Joint Master in Public Health",
      "text": "Erasmus Mundus Joint Master in Public Health · public health data",
      "requirements": { "minIelts": 7.5, "degrees": ["master"] }
    },
    {
      "id": "00000000-0000-4000-8000-000000000003",
      "contentHash": "0aad7da77d2ed59c396c99a74e49f3a4524dcdbcb5163251b1433d640247aeb4",
      "title": "Học bổng chưa có mô tả",
      "text": "   ",
      "requirements": {}
    }
  ],
  "options": { "limit": 20, "explain": true }
}
```

`contracts/rank/similarRequest.json`:
```json
{
  "item": {
    "id": "00000000-0000-4000-8000-000000000001",
    "contentHash": "efddb260167684ccb99ef0ae7175d9efe21e35732044da3ee3114f0e0f2712f2",
    "title": "Chevening Scholarship",
    "text": "Chevening Scholarship · Master in data science and backend engineering · computer science"
  },
  "candidates": [
    {
      "id": "00000000-0000-4000-8000-000000000002",
      "contentHash": "f440a75d9d0147dfd68cfc703600179c982ff397b791606c4b68da90cd3f5ab9",
      "title": "Erasmus Mundus Joint Master in Public Health",
      "text": "Erasmus Mundus Joint Master in Public Health · public health data"
    },
    {
      "id": "00000000-0000-4000-8000-000000000004",
      "contentHash": "650efbda8aee66dec98a8aa5ee037e7c0adb1ac288c0f0d44a04c987531ac867",
      "title": "Commonwealth Master in Data Science",
      "text": "Commonwealth Master in Data Science · computer science"
    }
  ],
  "options": { "limit": 6 }
}
```

- [ ] **Bước 2: Viết `conftest.py` và test**

`ai/tests/conftest.py` (Task 6 thêm fixture `client`):
```python
import json
from collections.abc import Callable
from pathlib import Path

import pytest

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts" / "rank"
TEST_KEY = "test-key"


def load_contract(name: str) -> dict:
    path = CONTRACTS / name
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def contract() -> Callable[[str], dict]:
    return load_contract


@pytest.fixture
def headers() -> dict[str, str]:
    return {"x-internal-key": TEST_KEY, "x-request-id": "test-1"}
```

`ai/tests/test_schemas.py`:
```python
import pytest
from pydantic import ValidationError

from app.schemas import RankRequest, SimilarRequest


def test_rank_request_contract_parses(contract):
    request = RankRequest.model_validate(contract("rankRequest.json"))
    assert len(request.items) == 3
    assert request.profile.target.field == "data science"
    assert request.items[0].requirements.minIelts == 6.5


def test_similar_request_contract_parses(contract):
    request = SimilarRequest.model_validate(contract("similarRequest.json"))
    assert request.item.id.endswith("0001")
    assert len(request.candidates) == 2


def test_unknown_fields_are_ignored(contract):
    payload = contract("rankRequest.json")
    payload["profile"]["newSignal"] = 1
    payload["items"][0]["newField"] = "x"
    request = RankRequest.model_validate(payload)
    assert "newSignal" not in request.profile.model_dump()
    assert "newField" not in request.items[0].model_dump()


def test_profile_text_over_limit_is_rejected(contract):
    payload = contract("rankRequest.json")
    payload["profile"]["experience"] = "a" * 1001
    with pytest.raises(ValidationError):
        RankRequest.model_validate(payload)


def test_gpa4_out_of_range_is_rejected(contract):
    payload = contract("rankRequest.json")
    payload["profile"]["gpa4"] = 4.5
    with pytest.raises(ValidationError):
        RankRequest.model_validate(payload)
```

- [ ] **Bước 3: Chạy, kỳ vọng FAIL**

Run: `cd ai && uv run pytest tests/test_schemas.py -q`
Kỳ vọng: `ModuleNotFoundError: No module named 'app.schemas'`.

- [ ] **Bước 4: Viết `ai/app/schemas.py`**

```python
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MAX_ITEMS = 200
MAX_TEXT_CHARS = 2000
MAX_PROFILE_TEXT_CHARS = 1000

ReasonKind = Literal["field", "requirement", "experience"]
SkipCode = Literal["NO_TEXT", "TOO_LONG"]


class ContractModel(BaseModel):
    # Bên nhận bỏ qua trường lạ: thêm trường mới vào hợp đồng không làm vỡ bản cũ
    model_config = ConfigDict(extra="ignore")


class Stage(ContractModel):
    degree: str | None = None
    field: str | None = None


class Target(Stage):
    country: str | None = None
    intake: str | None = None


class Certificate(ContractModel):
    type: str
    score: float


class Profile(ContractModel):
    current: Stage = Field(default_factory=Stage)
    target: Target = Field(default_factory=Target)
    gpa4: float | None = Field(default=None, ge=0, le=4)
    nationality: str | None = None
    birthYear: int | None = None
    certificates: list[Certificate] = Field(default_factory=list)
    experience: str | None = Field(default=None, max_length=MAX_PROFILE_TEXT_CHARS)
    bio: str | None = Field(default=None, max_length=MAX_PROFILE_TEXT_CHARS)


class Requirements(ContractModel):
    minGpa4: float | None = None
    minIelts: float | None = None
    degrees: list[str] = Field(default_factory=list)


class SimilarItem(ContractModel):
    id: str
    contentHash: str
    title: str
    # Không đặt max_length: text quá dài trả về skipped TOO_LONG, không làm hỏng cả request
    text: str


class Item(SimilarItem):
    requirements: Requirements = Field(default_factory=Requirements)


class RankOptions(ContractModel):
    limit: int = Field(default=20, ge=1, le=MAX_ITEMS)
    explain: bool = True


class RankRequest(ContractModel):
    profile: Profile
    items: list[Item]
    options: RankOptions = Field(default_factory=RankOptions)


class Reason(ContractModel):
    kind: ReasonKind
    text: str


class RankResult(ContractModel):
    id: str
    score: float = Field(ge=0, le=1)
    reasons: list[Reason] | None = None


class Skipped(ContractModel):
    id: str
    code: SkipCode


class RankResponse(ContractModel):
    version: Literal["1"] = "1"
    model: str
    results: list[RankResult]
    skipped: list[Skipped] = Field(default_factory=list)


class SimilarOptions(ContractModel):
    limit: int = Field(default=6, ge=1, le=MAX_ITEMS)


class SimilarRequest(ContractModel):
    item: SimilarItem
    candidates: list[SimilarItem]
    options: SimilarOptions = Field(default_factory=SimilarOptions)


class SimilarResult(ContractModel):
    id: str
    score: float = Field(ge=0, le=1)


class SimilarResponse(ContractModel):
    version: Literal["1"] = "1"
    model: str
    results: list[SimilarResult]


class HealthResponse(ContractModel):
    ok: bool
    model: str
    ready: bool
```

- [ ] **Bước 5: Chạy, kỳ vọng PASS**

Run: `cd ai && uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Kỳ vọng: `8 passed`, ruff sạch.

- [ ] **Bước 6: Commit**

```bash
git add ai/app/schemas.py ai/tests/conftest.py ai/tests/test_schemas.py contracts/rank/health.json contracts/rank/rankRequest.json contracts/rank/similarRequest.json
git commit -m "feat: schema hợp đồng /v1/rank và file mẫu request"
```

---

### Task 3: Tách từ và cache vector

**Files:**
- Create: `ai/app/text.py`, `ai/app/cache.py`
- Test: `ai/tests/test_text.py`, `ai/tests/test_cache.py`

- [ ] **Bước 1: Viết test**

`ai/tests/test_text.py`:
```python
from app.text import tokenize


def test_tokenize_keeps_vietnamese_words():
    assert tokenize("Dữ liệu Y tế") == {"dữ", "liệu", "y", "tế"}


def test_tokenize_drops_punctuation():
    assert tokenize("data·science, AI!") == {"data", "science", "ai"}
```

`ai/tests/test_cache.py`:
```python
from app.cache import VectorCache


def test_cache_computes_once_per_key():
    cache = VectorCache(capacity=2)
    calls = []

    def compute():
        calls.append(1)
        return "vector"

    assert cache.get_or_compute(("a", "h1"), compute) == "vector"
    assert cache.get_or_compute(("a", "h1"), compute) == "vector"
    assert len(calls) == 1


def test_cache_recomputes_when_hash_changes():
    cache = VectorCache(capacity=2)
    assert cache.get_or_compute(("a", "h1"), lambda: 1) == 1
    assert cache.get_or_compute(("a", "h2"), lambda: 2) == 2


def test_cache_evicts_least_recently_used():
    cache = VectorCache(capacity=2)
    cache.get_or_compute(("a", "1"), lambda: 1)
    cache.get_or_compute(("b", "1"), lambda: 2)
    cache.get_or_compute(("a", "1"), lambda: 99)
    cache.get_or_compute(("c", "1"), lambda: 3)
    assert len(cache) == 2
    assert cache.get_or_compute(("a", "1"), lambda: 99) == 1
    assert cache.get_or_compute(("b", "1"), lambda: 42) == 42
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd ai && uv run pytest tests/test_text.py tests/test_cache.py -q`
Kỳ vọng: `ModuleNotFoundError` cho `app.text` và `app.cache`.

- [ ] **Bước 3: Viết code**

`ai/app/text.py`:
```python
import re

TOKEN = re.compile(r"\w+")


def tokenize(text: str) -> frozenset[str]:
    lowered = text.lower()
    return frozenset(TOKEN.findall(lowered))
```

`ai/app/cache.py`:
```python
from collections import OrderedDict
from collections.abc import Callable
from typing import TypeVar

Value = TypeVar("Value")
DEFAULT_CAPACITY = 5000


class VectorCache:
    """Vector theo (id, contentHash): hash đổi thì tính lại, đầy thì bỏ mục lâu không dùng nhất."""

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        self._capacity = capacity
        self._entries: OrderedDict[tuple[str, str], object] = OrderedDict()

    def get_or_compute(self, key: tuple[str, str], compute: Callable[[], Value]) -> Value:
        if key in self._entries:
            self._entries.move_to_end(key)
            return self._entries[key]
        value = compute()
        self._entries[key] = value
        if len(self._entries) > self._capacity:
            self._entries.popitem(last=False)
        return value

    def __len__(self) -> int:
        return len(self._entries)
```

- [ ] **Bước 4: Chạy, kỳ vọng PASS**

Run: `cd ai && uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Kỳ vọng: `13 passed`, ruff sạch.

- [ ] **Bước 5: Commit**

```bash
git add ai/app/text.py ai/app/cache.py ai/tests/test_text.py ai/tests/test_cache.py
git commit -m "feat: tách từ và cache vector theo id + contentHash cho ai/"
```

---

### Task 4: Lý do theo mẫu câu

**Files:**
- Create: `ai/app/reasons.py`
- Test: `ai/tests/test_reasons.py`

Quy tắc đã chốt:
- Thứ tự ưu tiên: ngành → kinh nghiệm → điều kiện (IELTS trước GPA). Lấy tối đa 3.
- Câu dùng chữ "đạt" (≥), không dùng "vượt".
- Đoạn kinh nghiệm được trích tối đa 60 ký tự.

- [ ] **Bước 1: Viết test**

`ai/tests/test_reasons.py`:
```python
from app.reasons import build_reasons
from app.schemas import Item, Profile
from app.text import tokenize


def make_profile(**overrides) -> Profile:
    data = {
        "target": {"field": "data science"},
        "experience": "2 năm làm backend; phân tích dữ liệu y tế",
        "gpa4": 3.4,
        "certificates": [{"type": "ielts", "score": 7.0}],
    }
    data.update(overrides)
    return Profile.model_validate(data)


def make_item(text: str, **requirements) -> Item:
    payload = {"id": "i1", "contentHash": "h", "title": "t", "text": text, "requirements": requirements}
    return Item.model_validate(payload)


def reasons_for(profile: Profile, item: Item):
    return build_reasons(profile, item, tokenize(item.text))


def test_field_reason_when_target_field_appears():
    profile = make_profile(experience=None, certificates=[], gpa4=None)
    reasons = reasons_for(profile, make_item("master in data science"))
    expected = {"kind": "field", "text": "Hướng data science của bạn gần với nội dung học bổng"}
    assert [reason.model_dump() for reason in reasons] == [expected]


def test_experience_reason_quotes_best_segment():
    profile = make_profile(target={}, certificates=[], gpa4=None)
    reasons = reasons_for(profile, make_item("backend engineering"))
    assert [reason.text for reason in reasons] == ['Kinh nghiệm "2 năm làm backend" liên quan tới học bổng']


def test_experience_quote_is_capped():
    profile = make_profile(target={}, certificates=[], gpa4=None, experience="backend " * 20)
    reasons = reasons_for(profile, make_item("backend"))
    quote = reasons[0].text.split('"')[1]
    assert len(quote) == 60


def test_requirement_reasons_when_met():
    profile = make_profile(target={}, experience=None)
    reasons = reasons_for(profile, make_item("x", minIelts=6.5, minGpa4=3.2))
    assert [reason.text for reason in reasons] == [
        "IELTS 7.0 của bạn đạt yêu cầu 6.5",
        "GPA 3.4 của bạn đạt yêu cầu 3.2",
    ]


def test_no_requirement_reason_when_below():
    profile = make_profile(target={}, experience=None)
    assert reasons_for(profile, make_item("x", minIelts=7.5)) == []


def test_at_most_three_reasons_in_priority_order():
    profile = make_profile()
    reasons = reasons_for(profile, make_item("data science backend", minIelts=6.5, minGpa4=3.2))
    assert [reason.kind for reason in reasons] == ["field", "experience", "requirement"]
    assert reasons[2].text.startswith("IELTS")
```

- [ ] **Bước 2: Chạy, kỳ vọng FAIL**

Run: `cd ai && uv run pytest tests/test_reasons.py -q`
Kỳ vọng: `ModuleNotFoundError: No module named 'app.reasons'`.

- [ ] **Bước 3: Viết `ai/app/reasons.py`**

```python
import re

from app.schemas import Item, Profile, Reason, Requirements
from app.text import tokenize

MAX_REASONS = 3
QUOTE_MAX_CHARS = 60
SEGMENT_SPLIT = re.compile(r"[.;\n]+")


def _plain_number(value: float) -> str:
    fixed = f"{value:.2f}"
    return fixed.rstrip("0").rstrip(".")


def _field_reason(profile: Profile, item_tokens: frozenset[str]) -> Reason | None:
    field = profile.target.field
    if not field or not tokenize(field) & item_tokens:
        return None
    return Reason(kind="field", text=f"Hướng {field} của bạn gần với nội dung học bổng")


def _experience_reason(profile: Profile, item_tokens: frozenset[str]) -> Reason | None:
    if not profile.experience:
        return None
    pieces = SEGMENT_SPLIT.split(profile.experience)
    segments = [piece.strip() for piece in pieces if piece.strip()]
    scored = [(len(tokenize(segment) & item_tokens), segment) for segment in segments]
    hits, best = max(scored, key=lambda pair: pair[0], default=(0, ""))
    if hits == 0:
        return None
    quote = best[:QUOTE_MAX_CHARS]
    return Reason(kind="experience", text=f'Kinh nghiệm "{quote}" liên quan tới học bổng')


def _ielts_score(profile: Profile) -> float | None:
    scores = [cert.score for cert in profile.certificates if cert.type == "ielts"]
    return scores[0] if scores else None


def _requirement_reasons(profile: Profile, requirements: Requirements) -> list[Reason]:
    reasons = []
    have_ielts = _ielts_score(profile)
    need_ielts = requirements.minIelts
    if have_ielts is not None and need_ielts is not None and have_ielts >= need_ielts:
        text = f"IELTS {have_ielts:.1f} của bạn đạt yêu cầu {need_ielts:.1f}"
        reasons.append(Reason(kind="requirement", text=text))
    have_gpa = profile.gpa4
    need_gpa = requirements.minGpa4
    if have_gpa is not None and need_gpa is not None and have_gpa >= need_gpa:
        text = f"GPA {_plain_number(have_gpa)} của bạn đạt yêu cầu {_plain_number(need_gpa)}"
        reasons.append(Reason(kind="requirement", text=text))
    return reasons


def build_reasons(profile: Profile, item: Item, item_tokens: frozenset[str]) -> list[Reason]:
    # Thứ tự ưu tiên: ngành → kinh nghiệm → điều kiện (IELTS trước GPA); lấy tối đa 3
    candidates = [
        _field_reason(profile, item_tokens),
        _experience_reason(profile, item_tokens),
        *_requirement_reasons(profile, item.requirements),
    ]
    found = [reason for reason in candidates if reason is not None]
    return found[:MAX_REASONS]
```

- [ ] **Bước 4: Chạy, kỳ vọng PASS**

Run: `cd ai && uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Kỳ vọng: `19 passed`, ruff sạch.

- [ ] **Bước 5: Commit**

```bash
git add ai/app/reasons.py ai/tests/test_reasons.py
git commit -m "feat: lý do gợi ý theo mẫu câu tiếng Việt cho ai/"
```

---

### Task 5: Ranker `mock` + file mẫu response

**Files:**
- Create: `ai/app/rankers/base.py`, `contracts/rank/rankResponse.json`, `contracts/rank/similarResponse.json`
- Modify: `ai/app/rankers/mock.py` (thay toàn bộ bản khung của Task 1)
- Test: `ai/tests/test_mock.py`

Cách chấm của `mock`: cosine trên tập từ, `|A∩B| / √(|A|·|B|)`, làm tròn 4 chữ số; bằng điểm thì xếp theo `id`.
- Chuỗi truy vấn hồ sơ gồm `target.field`, `current.field`, `experience`, `bio`. Với hồ sơ mẫu, tập từ có 18 phần tử.
- Ví dụ học bổng `…0001`: 10 từ, trùng 4 từ (`data`, `science`, `backend`, `computer`), nên điểm là 4/√180 = **0.2981**.
- Học bổng `…0002`: 8 từ, trùng 1 từ, điểm là 1/12 = **0.0833**.
- Học bổng `…0003` có `text` chỉ là khoảng trắng nên vào `skipped` với mã `NO_TEXT`.
- Similar so với `…0001`: `…0004` trùng 5 trên 6 từ, điểm **0.6455**; `…0002` trùng 3 trên 8 từ, điểm **0.3354**.

- [ ] **Bước 1: Tạo file mẫu response**

`contracts/rank/rankResponse.json`:
```json
{
  "version": "1",
  "model": "mock-1",
  "results": [
    {
      "id": "00000000-0000-4000-8000-000000000001",
      "score": 0.2981,
      "reasons": [
        { "kind": "field", "text": "Hướng data science của bạn gần với nội dung học bổng" },
        { "kind": "experience", "text": "Kinh nghiệm \"2 năm làm backend\" liên quan tới học bổng" },
        { "kind": "requirement", "text": "IELTS 7.0 của bạn đạt yêu cầu 6.5" }
      ]
    },
    {
      "id": "00000000-0000-4000-8000-000000000002",
      "score": 0.0833,
      "reasons": [{ "kind": "field", "text": "Hướng data science của bạn gần với nội dung học bổng" }]
    }
  ],
  "skipped": [{ "id": "00000000-0000-4000-8000-000000000003", "code": "NO_TEXT" }]
}
```

`contracts/rank/similarResponse.json`:
```json
{
  "version": "1",
  "model": "mock-1",
  "results": [
    { "id": "00000000-0000-4000-8000-000000000004", "score": 0.6455 },
    { "id": "00000000-0000-4000-8000-000000000002", "score": 0.3354 }
  ]
}
```

- [ ] **Bước 2: Viết test**

`ai/tests/test_mock.py`:
```python
from app.cache import VectorCache
from app.rankers.mock import MockRanker
from app.schemas import RankRequest, SimilarRequest


def rank_request(contract, **options) -> RankRequest:
    payload = contract("rankRequest.json")
    payload["options"].update(options)
    return RankRequest.model_validate(payload)


def test_rank_matches_contract_example(contract):
    response = MockRanker().rank(rank_request(contract))
    assert response.model_dump(exclude_none=True) == contract("rankResponse.json")


def test_similar_matches_contract_example(contract):
    request = SimilarRequest.model_validate(contract("similarRequest.json"))
    response = MockRanker().similar(request)
    assert response.model_dump() == contract("similarResponse.json")


def test_explain_false_drops_reasons(contract):
    response = MockRanker().rank(rank_request(contract, explain=False))
    assert all(result.reasons is None for result in response.results)


def test_limit_keeps_top_results(contract):
    response = MockRanker().rank(rank_request(contract, limit=1))
    assert [result.id for result in response.results] == ["00000000-0000-4000-8000-000000000001"]


def test_equal_scores_are_ordered_by_id(contract):
    payload = contract("rankRequest.json")
    first = payload["items"][0]
    payload["items"] = [{**first, "id": "b"}, {**first, "id": "a"}]
    response = MockRanker().rank(RankRequest.model_validate(payload))
    assert [result.id for result in response.results] == ["a", "b"]


def test_too_long_text_is_skipped(contract):
    payload = contract("rankRequest.json")
    payload["items"][0]["text"] = "x" * 2001
    response = MockRanker().rank(RankRequest.model_validate(payload))
    assert {"id": payload["items"][0]["id"], "code": "TOO_LONG"} in [s.model_dump() for s in response.skipped]


def test_cache_reused_across_calls(contract):
    cache = VectorCache()
    ranker = MockRanker(cache=cache)
    ranker.rank(rank_request(contract))
    ranker.rank(rank_request(contract))
    assert len(cache) == 2
```

- [ ] **Bước 3: Chạy, kỳ vọng FAIL**

Run: `cd ai && uv run pytest tests/test_mock.py -q`
Kỳ vọng: lỗi `TypeError: MockRanker() takes no arguments` hoặc `AttributeError: 'MockRanker' object has no attribute 'rank'`.

- [ ] **Bước 4: Viết code**

`ai/app/rankers/base.py`:
```python
from app.schemas import MAX_TEXT_CHARS, Profile, SkipCode


def profile_query(profile: Profile) -> str:
    # Mục tiêu đứng đầu; ranker có trọng số (Phần 4) sẽ nhân trọng số theo vị trí này
    parts = [profile.target.field, profile.current.field, profile.experience, profile.bio]
    return " ".join(part for part in parts if part)


def skip_code(text: str) -> SkipCode | None:
    if not text.strip():
        return "NO_TEXT"
    if len(text) > MAX_TEXT_CHARS:
        return "TOO_LONG"
    return None
```

`ai/app/rankers/mock.py` (thay toàn bộ):
```python
import math

from app.cache import VectorCache
from app.rankers.base import profile_query, skip_code
from app.reasons import build_reasons
from app.schemas import (
    RankRequest,
    RankResponse,
    RankResult,
    SimilarItem,
    SimilarRequest,
    SimilarResponse,
    SimilarResult,
    Skipped,
)
from app.text import tokenize

SCORE_DIGITS = 4


def overlap_score(left: frozenset[str], right: frozenset[str]) -> float:
    # Cosine trên tập từ: luôn trong 0–1, không cần ánh xạ thêm
    if not left or not right:
        return 0.0
    shared = len(left & right)
    return shared / math.sqrt(len(left) * len(right))


class MockRanker:
    """Chấm theo số từ trùng: kết quả xác định, không tải model. Dùng cho dev, CI và file mẫu hợp đồng."""

    name = "mock-1"
    ready = True

    def __init__(self, cache: VectorCache | None = None) -> None:
        self._cache = cache if cache is not None else VectorCache()

    def _item_tokens(self, item: SimilarItem) -> frozenset[str]:
        key = (item.id, item.contentHash)
        return self._cache.get_or_compute(key, lambda: tokenize(item.text))

    def rank(self, request: RankRequest) -> RankResponse:
        query = tokenize(profile_query(request.profile))
        results: list[RankResult] = []
        skipped: list[Skipped] = []
        for item in request.items:
            code = skip_code(item.text)
            if code:
                skipped.append(Skipped(id=item.id, code=code))
                continue
            tokens = self._item_tokens(item)
            score = round(overlap_score(query, tokens), SCORE_DIGITS)
            reasons = build_reasons(request.profile, item, tokens) if request.options.explain else None
            results.append(RankResult(id=item.id, score=score, reasons=reasons))
        ordered = sorted(results, key=lambda result: (-result.score, result.id))
        return RankResponse(model=self.name, results=ordered[: request.options.limit], skipped=skipped)

    def similar(self, request: SimilarRequest) -> SimilarResponse:
        base = self._item_tokens(request.item)
        results = []
        for candidate in request.candidates:
            score = round(overlap_score(base, self._item_tokens(candidate)), SCORE_DIGITS)
            results.append(SimilarResult(id=candidate.id, score=score))
        ordered = sorted(results, key=lambda result: (-result.score, result.id))
        return SimilarResponse(model=self.name, results=ordered[: request.options.limit])
```

- [ ] **Bước 5: Chạy, kỳ vọng PASS**

Run: `cd ai && uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Kỳ vọng: `26 passed`, ruff sạch. Nếu `test_rank_matches_contract_example` fail thì **sửa code, không sửa file mẫu**. File mẫu chỉ được đổi khi hợp đồng đổi (PR có đủ 3 vai trò duyệt).

- [ ] **Bước 6: Commit**

```bash
git add ai/app/rankers/base.py ai/app/rankers/mock.py ai/tests/test_mock.py contracts/rank/rankResponse.json contracts/rank/similarResponse.json
git commit -m "feat: ranker mock cho /v1/rank, /v1/similar và file mẫu response"
```

---

### Task 6: HTTP: route, khóa nội bộ, giới hạn, định dạng lỗi, log

**Files:**
- Create: `ai/app/errors.py`, `ai/app/auth.py`, `ai/app/limits.py`, `ai/app/main.py`, `contracts/rank/errorUnauthorized.json`, `contracts/rank/errorInvalidRequest.json`, `contracts/rank/errorTooManyItems.json`, `contracts/rank/errorPayloadTooLarge.json`
- Modify: `ai/tests/conftest.py` (thêm fixture `client`)
- Test: `ai/tests/test_health.py`, `ai/tests/test_api.py`

- [ ] **Bước 1: Tạo file mẫu lỗi**

`contracts/rank/errorUnauthorized.json`:
```json
{ "error": { "code": "UNAUTHORIZED", "message": "Thiếu hoặc sai x-internal-key" } }
```
`contracts/rank/errorInvalidRequest.json`:
```json
{ "error": { "code": "INVALID_REQUEST", "message": "Request sai định dạng" } }
```
`contracts/rank/errorTooManyItems.json`:
```json
{ "error": { "code": "TOO_MANY_ITEMS", "message": "Tối đa 200 mục mỗi lần gọi" } }
```
`contracts/rank/errorPayloadTooLarge.json`:
```json
{ "error": { "code": "PAYLOAD_TOO_LARGE", "message": "Body vượt quá 1000000 byte" } }
```

- [ ] **Bước 2: Thêm fixture `client` vào `ai/tests/conftest.py`**

Thêm 3 import sau vào nhóm import (giữ thứ tự để ruff `I` không báo lỗi):
```python
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
```

Thêm cuối file:
```python
@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(Settings(rank_key=TEST_KEY)))
```

Sau đó chạy `uv run ruff check --fix . && uv run ruff format .` để xếp import.

- [ ] **Bước 3: Viết test**

`ai/tests/test_health.py`:
```python
def test_health_matches_contract_without_key(client, contract):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == contract("health.json")
```

`ai/tests/test_api.py`:
```python
import logging

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_rank_over_http_matches_contract(client, headers, contract):
    response = client.post("/v1/rank", json=contract("rankRequest.json"), headers=headers)
    assert response.status_code == 200
    assert response.json() == contract("rankResponse.json")


def test_similar_over_http_matches_contract(client, headers, contract):
    response = client.post("/v1/similar", json=contract("similarRequest.json"), headers=headers)
    assert response.status_code == 200
    assert response.json() == contract("similarResponse.json")


def test_explain_false_omits_reasons_key(client, headers, contract):
    payload = contract("rankRequest.json")
    payload["options"]["explain"] = False
    response = client.post("/v1/rank", json=payload, headers=headers)
    assert all("reasons" not in result for result in response.json()["results"])


def test_missing_key_matches_error_contract(client, contract):
    response = client.post("/v1/rank", json=contract("rankRequest.json"))
    assert response.status_code == 401
    assert response.json() == contract("errorUnauthorized.json")


def test_wrong_key_is_rejected(client, contract):
    wrong = {"x-internal-key": "sai"}
    response = client.post("/v1/similar", json=contract("similarRequest.json"), headers=wrong)
    assert response.status_code == 401


def test_non_ascii_key_is_rejected_not_crash(client, contract):
    # Gửi bytes UTF-8 như một client thật; httpx không tự mã hóa header ngoài ASCII
    non_ascii = {"x-internal-key": "khóa".encode()}
    response = client.post("/v1/rank", json=contract("rankRequest.json"), headers=non_ascii)
    assert response.status_code == 401


def test_invalid_body_matches_error_contract(client, headers, contract):
    response = client.post("/v1/rank", json={"items": "x"}, headers=headers)
    assert response.status_code == 400
    assert response.json() == contract("errorInvalidRequest.json")


def test_too_many_items_matches_error_contract(client, headers, contract):
    payload = contract("rankRequest.json")
    first = payload["items"][0]
    payload["items"] = [{**first, "id": f"id-{index}"} for index in range(201)]
    response = client.post("/v1/rank", json=payload, headers=headers)
    assert response.status_code == 413
    assert response.json() == contract("errorTooManyItems.json")


def test_too_many_candidates_is_rejected(client, headers, contract):
    payload = contract("similarRequest.json")
    first = payload["candidates"][0]
    payload["candidates"] = [{**first, "id": f"id-{index}"} for index in range(201)]
    response = client.post("/v1/similar", json=payload, headers=headers)
    assert response.status_code == 413


def test_body_over_limit_is_rejected(headers, contract):
    small = TestClient(create_app(Settings(rank_key="test-key", max_body_bytes=100)))
    json_headers = {**headers, "content-type": "application/json"}
    response = small.post("/v1/rank", content=b"x" * 101, headers=json_headers)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == contract("errorPayloadTooLarge.json")["error"]["code"]


def test_unknown_route_uses_error_format(client):
    response = client.get("/khongCo")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "HTTP_404"


def test_log_has_request_id_but_no_profile_text(client, headers, contract, caplog):
    caplog.set_level(logging.INFO, logger="scholarsgo.ai")
    client.post("/v1/rank", json=contract("rankRequest.json"), headers=headers)
    assert "request_id=test-1" in caplog.text
    assert "backend" not in caplog.text
    assert "dữ liệu" not in caplog.text
```

- [ ] **Bước 4: Chạy, kỳ vọng FAIL**

Run: `cd ai && uv run pytest -q`
Kỳ vọng: lỗi khi nạp `conftest.py`: `ModuleNotFoundError: No module named 'app.main'`.

- [ ] **Bước 5: Viết code**

`ai/app/errors.py`:
```python
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_response(status: int, code: str, message: str) -> JSONResponse:
    body = {"error": {"code": code, "message": message}}
    return JSONResponse(status_code=status, content=body)


async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
    return error_response(exc.status, exc.code, exc.message)


async def _invalid_request(_: Request, __: RequestValidationError) -> JSONResponse:
    return error_response(400, "INVALID_REQUEST", "Request sai định dạng")


async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    return error_response(exc.status_code, f"HTTP_{exc.status_code}", str(exc.detail))


async def _unexpected(_: Request, __: Exception) -> JSONResponse:
    return error_response(500, "INTERNAL_ERROR", "Lỗi phía dịch vụ AI")


def register_errors(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error)
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected)
```

`ai/app/auth.py`:
```python
import hmac
from collections.abc import Callable

from fastapi import Header

from app.errors import ApiError


def require_key(expected: str) -> Callable[[str | None], None]:
    expected_bytes = expected.encode()

    def guard(x_internal_key: str | None = Header(default=None)) -> None:
        # So bằng bytes: compare_digest trên str có ký tự ngoài ASCII sẽ ném TypeError (thành 500)
        given = (x_internal_key or "").encode()
        if not given or not hmac.compare_digest(given, expected_bytes):
            raise ApiError(401, "UNAUTHORIZED", "Thiếu hoặc sai x-internal-key")

    return guard
```

`ai/app/limits.py`:
```python
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from app.errors import ApiError, error_response
from app.schemas import MAX_ITEMS

Handler = Callable[[Request], Awaitable[Response]]


def ensure_item_count(count: int) -> None:
    if count > MAX_ITEMS:
        raise ApiError(413, "TOO_MANY_ITEMS", f"Tối đa {MAX_ITEMS} mục mỗi lần gọi")


def body_limit(max_bytes: int) -> Callable[[Request, Handler], Awaitable[Response]]:
    async def middleware(request: Request, call_next: Handler) -> Response:
        length = request.headers.get("content-length", "")
        if length.isdigit() and int(length) > max_bytes:
            return error_response(413, "PAYLOAD_TOO_LARGE", f"Body vượt quá {max_bytes} byte")
        return await call_next(request)

    return middleware
```

`ai/app/main.py`:
```python
import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import Depends, FastAPI, Request, Response

from app.auth import require_key
from app.config import Settings, load_settings
from app.errors import register_errors
from app.limits import body_limit, ensure_item_count
from app.rankers import build_ranker
from app.schemas import HealthResponse, RankRequest, RankResponse, SimilarRequest, SimilarResponse

logger = logging.getLogger("scholarsgo.ai")


async def log_request(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    request_id = request.headers.get("x-request-id", "-")
    # Chỉ ghi siêu dữ liệu: nội dung hồ sơ không bao giờ vào log
    logger.info(
        "%s %s %s %.0fms request_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
        request_id,
    )
    return response


def create_app(settings: Settings) -> FastAPI:
    ranker = build_ranker(settings.rank_model)
    guard = Depends(require_key(settings.rank_key))
    app = FastAPI(title="ScholarsGo AI", version="1", docs_url=None, redoc_url=None, openapi_url=None)
    register_errors(app)
    # Middleware thêm sau bọc ngoài: log_request ghi được cả response 413 của body_limit
    app.middleware("http")(body_limit(settings.max_body_bytes))
    app.middleware("http")(log_request)

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(ok=True, model=ranker.name, ready=ranker.ready)

    @app.post("/v1/rank", response_model=RankResponse, response_model_exclude_none=True, dependencies=[guard])
    def rank(body: RankRequest) -> RankResponse:
        ensure_item_count(len(body.items))
        logger.info("rank items=%d model=%s", len(body.items), ranker.name)
        return ranker.rank(body)

    @app.post("/v1/similar", response_model=SimilarResponse, dependencies=[guard])
    def similar(body: SimilarRequest) -> SimilarResponse:
        ensure_item_count(len(body.candidates))
        logger.info("similar candidates=%d model=%s", len(body.candidates), ranker.name)
        return ranker.similar(body)

    return app


def create_app_from_env() -> FastAPI:
    # Chạy thật (uvicorn --factory) mới bật log INFO; test giữ cấu hình logging của pytest
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    return create_app(load_settings())
```

- [ ] **Bước 6: Chạy, kỳ vọng PASS**

Run: `cd ai && uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Kỳ vọng: `39 passed`, ruff sạch. Một cảnh báo `StarletteDeprecationWarning` về `httpx` là bình thường với bản Starlette hiện tại, không làm test đỏ.

- [ ] **Bước 7: Chạy server thật**

```bash
cd ai
RANK_KEY=dev-key uv run uvicorn app.main:create_app_from_env --factory --port 8011 &
sleep 3
curl -s localhost:8011/health
curl -s -o /dev/null -w "%{http_code}\n" -X POST localhost:8011/v1/rank -H 'content-type: application/json' --data-binary @../contracts/rank/rankRequest.json
curl -s -X POST localhost:8011/v1/rank -H 'x-internal-key: dev-key' -H 'x-request-id: r1' -H 'content-type: application/json' --data-binary @../contracts/rank/rankRequest.json | head -c 120; echo
kill %1
```
Kỳ vọng:
- `{"ok":true,"model":"mock-1","ready":true}`;
- `401`;
- JSON bắt đầu bằng `{"version":"1","model":"mock-1","results":[{"id":"00000000-0000-4000-8000-000000000001","score":0.2981`;
- log có dòng `scholarsgo.ai POST /v1/rank 200 …ms request_id=r1` và không có chữ nào từ hồ sơ.

Chạy với `RANK_KEY=` rỗng thì process dừng với `RuntimeError: Thiếu biến môi trường RANK_KEY`.

- [ ] **Bước 8: Commit**

```bash
git add ai/app/errors.py ai/app/auth.py ai/app/limits.py ai/app/main.py ai/tests/conftest.py ai/tests/test_health.py ai/tests/test_api.py contracts/rank/errorUnauthorized.json contracts/rank/errorInvalidRequest.json contracts/rank/errorTooManyItems.json contracts/rank/errorPayloadTooLarge.json
git commit -m "feat: route /v1/rank, /v1/similar, /health có khóa nội bộ, giới hạn và định dạng lỗi"
```

---

### Task 7: Job CI "AI (ruff + pytest, mock)"

**Files:**
- Modify: `.github/workflows/ci.yml` (thêm job `ai` sau job `harness`)

Job phải **luôn chạy** và **luôn báo kết quả**, vì nó sẽ thành check bắt buộc. Nếu dùng `paths:` ở cấp workflow, PR không đụng `ai/` sẽ không bao giờ có check này và kẹt mãi. Job tự so với nhánh gốc: không đổi `ai/`, `contracts/` hay `ci.yml` thì báo pass ngay. So không được (ví dụ push nhánh mới có `before` là `000…`) thì coi như có đổi và chạy đủ. Logic này đã được thử trên một repo git mẫu cho cả 3 trường hợp.

- [ ] **Bước 1: Thêm job vào cuối `jobs:` trong `.github/workflows/ci.yml`**

```yaml
  # Check bắt buộc phải luôn báo kết quả: không dùng `paths:` ở cấp workflow (PR không đụng ai/ sẽ kẹt),
  # job tự kiểm ai/, contracts/ có đổi không rồi mới chạy. Chỉ chạy ranker mock, không tải model.
  ai:
    name: AI (ruff + pytest, mock)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0 # cần lịch sử để so với nhánh gốc

      - name: ai/ hoặc contracts/ có đổi không
        id: changes
        env:
          BASE: ${{ github.event_name == 'pull_request' && format('origin/{0}', github.base_ref) || github.event.before }}
        run: |
          if git diff --quiet "$BASE" HEAD -- ai contracts .github/workflows/ci.yml; then
            echo "run=false" >> "$GITHUB_OUTPUT"
            echo "Không đổi ai/, contracts/ hay ci.yml: bỏ qua"
          else
            echo "run=true" >> "$GITHUB_OUTPUT"
          fi

      - if: steps.changes.outputs.run == 'true'
        uses: astral-sh/setup-uv@v6
        with:
          enable-cache: true
          cache-dependency-glob: ai/uv.lock

      - if: steps.changes.outputs.run == 'true'
        working-directory: ai
        run: uv sync --locked

      - if: steps.changes.outputs.run == 'true'
        working-directory: ai
        run: |
          uv run ruff check .
          uv run ruff format --check .

      - if: steps.changes.outputs.run == 'true'
        working-directory: ai
        run: uv run pytest -q
```

Trước khi commit, mở https://github.com/astral-sh/setup-uv/releases kiểm bản major mới nhất. Nếu đã có bản lớn hơn `v6` thì dùng bản đó.

- [ ] **Bước 2: Kiểm cú pháp YAML**

Run: `uv run -q --no-project --with pyyaml python -c 'import yaml; y = yaml.safe_load(open(".github/workflows/ci.yml")); print(",".join(y["jobs"]), "|", y["jobs"]["ai"]["name"])'`
Kỳ vọng: `backend,frontend,integration,harness,ai | AI (ruff + pytest, mock)`. Nếu máy có `actionlint` thì chạy thêm `actionlint .github/workflows/ci.yml`, kỳ vọng không có lỗi.

- [ ] **Bước 3: Kiểm `uv sync --locked` như CI**

Run: `cd ai && rm -rf .venv && uv sync --locked && uv run pytest -q`
Kỳ vọng: cài lại được từ `uv.lock`, `39 passed`.

- [ ] **Bước 4: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: thêm job AI (ruff + pytest, mock), luôn báo kết quả để làm check bắt buộc"
```

Ghi chú cho người giữ repo (thuộc K2): sau khi PR này merge, thêm check `AI (ruff + pytest, mock)` vào danh sách bắt buộc của ruleset `dev` / `main`. Tên check phải khớp đúng từng ký tự. Lệnh ở Phụ lục A, bước A3. Không thêm trước khi merge, vì khi đó mọi PR vào `dev` sẽ bị chặn.

---

### Task 8: Tài liệu hợp đồng, README, CODEOWNERS

**Files:**
- Modify: `docs/rankContract.md` (viết lại toàn bộ)
- Create: `ai/README.md`, `.github/CODEOWNERS`

**Giới hạn của CODEOWNERS:** một dòng ghi nhiều owner thì GitHub chỉ cần **một** owner duyệt là đủ. Muốn PR đổi hợp đồng có đủ FE, BE và AI cùng duyệt thì phải làm hai việc:
1. CODEOWNERS ghi cả 3 người, để GitHub tự mời họ duyệt và chặn merge khi chưa owner nào duyệt (cần bật "Require review from Code Owners" trong ruleset, thuộc K2).
2. `docs/rankContract.md` ghi luật "đủ 3 approve", người merge tự kiểm.

- [ ] **Bước 1: Viết lại `docs/rankContract.md`**

```markdown
# Hợp đồng API `/rank` (BE ↔ AI), v1

Trạng thái: **đã chốt 2026-11-29** (thiết kế: `docs/plans/aiRecommend.md`). Nguồn sự thật là các file mẫu ở `contracts/rank/`; file này giải thích quy ước. Hai nơi lệch nhau thì file mẫu đúng.

## Đổi hợp đồng

1. Sửa file mẫu trong `contracts/rank/` và file này trong cùng một PR, rồi mới sửa code.
2. PR cần **đủ 3 approve: FE, BE, AI**. CODEOWNERS tự mời cả 3 nhưng GitHub chỉ chặn tới khi có 1 người duyệt, nên người merge phải tự kiểm đủ 3.
3. Thêm trường mới thì luôn để tùy chọn. Đổi kiểu, xóa trường, hay đổi nghĩa là thay đổi phá vỡ: ra `/v2`, chạy song song với `/v1`.

## Nguyên tắc

- **AI là hàm thuần:** BE gửi đủ dữ liệu, AI không đọc DB, không biết `user_id`.
- **Riêng tư:** không gửi tên, email, SĐT. `experience` / `bio` đi qua `removeContactInfo` rồi cắt còn 1.000 ký tự.
- **BE chỉ có một chỗ biết AI:** `backend/src/services/rankClient.js` (dựng request, timeout, kiểm response bằng zod, dự phòng phương án 0).
- **Bên nhận bỏ qua trường lạ** (Pydantic `extra="ignore"`, zod `strip`).

## Route

| Route | Khóa | Request mẫu | Response mẫu |
|---|---|---|---|
| `POST /v1/rank` | có | `rankRequest.json` | `rankResponse.json` |
| `POST /v1/similar` | có | `similarRequest.json` | `similarResponse.json` |
| `GET /health` | không | — | `health.json` |

Header: `x-internal-key` (sai hoặc thiếu thì 401), `x-request-id` (BE lấy theo request đang xử lý, AI ghi vào log).

## Quy ước trường

| Trường | Quy ước |
|---|---|
| `profile.current` / `profile.target` | `{ degree, field }` / `{ degree, field, country, intake }`. Mục tiêu nặng hơn hiện tại khi chấm |
| `profile.gpa4`, `certificates` | BE đã quy đổi: GPA thang 4 (0–4), chứng chỉ `{ type, score }` với `type` chữ thường (`ielts`, `toefl`, `toeic`…) |
| `items[].text` | BE ghép `title + summary + field_of_study`, tối đa 2.000 ký tự. Không gửi `description` |
| `items[].contentHash` | sha256 (hex) của đúng `text`. AI chỉ tính lại vector khi hash đổi |
| `items[].requirements` | `{ minGpa4, minIelts, degrees }`, thiếu thì bỏ trường |
| Kích thước | tối đa 200 `items` / `candidates` mỗi lần (vượt thì 413); BE chia lô và gộp theo `score`. Body tối đa 1 MB |
| `options` | `/rank`: `{ limit: 1–200 (20), explain: true }`; `/similar`: `{ limit: 1–200 (6) }` |
| `results[].score` | thang 0–1, sắp giảm dần, bằng điểm thì xếp theo `id`. Mỗi model có ánh xạ cố định về 0–1 nên ngưỡng không đổi theo lô |
| `results[].reasons` | câu tiếng Việt theo mẫu, tối đa 3, `kind` ∈ `field`, `experience`, `requirement` (thứ tự ưu tiên này). `explain=false` thì không có trường này |
| `skipped[].code` | `NO_TEXT` (text rỗng), `TOO_LONG` (quá 2.000 ký tự). BE xếp các mục này xuống cuối |
| `model` | tên model đã chấm (`mock-1`, sau này `tfidf-…`, `embed-…`), để tra khi điểm đổi bất thường |
| `/health.ready` | `false` khi model đang nạp; BE dùng dự phòng |

## Lỗi

Thân lỗi luôn là `{ "error": { "code", "message" } }` (mẫu: `error*.json`).

| HTTP | `code` |
|---|---|
| 400 | `INVALID_REQUEST` |
| 401 | `UNAUTHORIZED` |
| 413 | `TOO_MANY_ITEMS`, `PAYLOAD_TOO_LARGE` |
| 404 / 405 | `HTTP_404`, `HTTP_405` |
| 500 | `INTERNAL_ERROR` |

## Phía BE (Phần 3)

| Biến môi trường | Ý nghĩa |
|---|---|
| `RANK_URL` | gốc dịch vụ AI, ví dụ `https://<space>.hf.space` |
| `RANK_KEY` | khóa nội bộ, giống `RANK_KEY` đặt trong Space |
| `RANK_TIMEOUT_MS` | mặc định 8000 |
| `RANK_ENABLED` | `false` thì không gọi AI, dùng phương án 0 (tắt khẩn cấp) |

`rankClient` trả `null` khi tắt, quá giờ, HTTP lỗi hoặc response sai zod; khi đó BE chấm theo luật, đặt `meta.source = "rules"` và gọi `/health` không chờ để đánh thức Space.

## Kiểm tra hợp đồng

- **AI** (`ai/tests`): Pydantic đọc được mọi request mẫu; ranker `mock` sinh ra **đúng từng byte** các response mẫu; lỗi trả đúng `error*.json`.
- **BE** (Phần 3): zod của `rankClient` parse được các response mẫu; từ một hồ sơ cố định, BE dựng ra đúng `rankRequest.json`.

## Chỗ nối về sau (chưa làm)

- Thông báo mức 2 (một học bổng × nhiều hồ sơ): `/v1/match` hoặc chấm theo lô; `explain=false` đã có sẵn.
- Lý do do LLM viết: thêm trường tùy chọn, không đổi `reasons`.
```

- [ ] **Bước 2: Viết `ai/README.md`**

````markdown
# ai/: dịch vụ xếp hạng học bổng

FastAPI, Python 3.11, quản lý bằng uv. Hợp đồng: `docs/rankContract.md`, file mẫu: `contracts/rank/`.

## Chạy

```bash
cd ai
uv sync
RANK_KEY=dev-key uv run uvicorn app.main:create_app_from_env --factory --port 8001
```

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `RANK_KEY` | (bắt buộc) | khóa nội bộ; thiếu thì không khởi động |
| `RANK_MODEL` | `mock` | `mock` (chấm theo từ trùng, không tải model). `tfidf`, `embed` thêm ở Phần 4 |

## Test

```bash
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
```

## Quy ước

- Python theo PEP 8. Tên trường Pydantic giữ đúng tên JSON của hợp đồng (`contentHash`, `minGpa4`).
- Không ghi nội dung hồ sơ vào log (có test `test_log_has_request_id_but_no_profile_text`).
- Ranker mới: một file trong `app/rankers/`, có `name`, `ready`, `rank()`, `similar()`, đăng ký trong `app/rankers/__init__.py`. Dùng lại `profile_query`, `skip_code`, `build_reasons`, `VectorCache`.
- File mẫu trong `contracts/rank/` chỉ đổi khi hợp đồng đổi (xem `docs/rankContract.md`).
````

- [ ] **Bước 3: Viết `.github/CODEOWNERS`**

Thay `FE_HANDLE`, `BE_HANDLE`, `AI_HANDLE` bằng tài khoản GitHub thật mà nhóm đã cung cấp (điều kiện 2). **Không commit khi chưa thay.**

```
# Hợp đồng BE ↔ AI: GitHub mời cả 3 vai trò; luật "đủ 3 approve" ghi ở docs/rankContract.md
/contracts/            @FE_HANDLE @BE_HANDLE @AI_HANDLE
/docs/rankContract.md  @FE_HANDLE @BE_HANDLE @AI_HANDLE
/ai/                   @AI_HANDLE
```

Kiểm: `grep -c "_HANDLE" .github/CODEOWNERS`, kỳ vọng `0`.

- [ ] **Bước 4: Commit**

```bash
git add docs/rankContract.md ai/README.md .github/CODEOWNERS
git commit -m "docs: chốt hợp đồng /rank v1, README ai/, CODEOWNERS cho hợp đồng"
```

---

### Task 9: Kiểm tra cuối và bàn giao

- [ ] **Bước 1: Toàn bộ test `ai/` từ cài mới**

```bash
cd ai && rm -rf .venv && uv sync --locked && uv run ruff check . && uv run ruff format --check . && uv run pytest -q
```
Kỳ vọng: `39 passed`, ruff sạch.

- [ ] **Bước 2: BE / FE không bị ảnh hưởng**

```bash
git diff --stat origin/dev...HEAD -- backend frontend
```
Kỳ vọng: không có dòng nào. Phần 1 không đụng `backend/` và `frontend/`.

- [ ] **Bước 3: Không có bí mật, không có rác**

```bash
git diff --name-only origin/dev...HEAD
git diff origin/dev...HEAD | grep -nE "RANK_KEY=[^ ]+|hf_[A-Za-z0-9]{20,}" || echo "không có khóa thật"
```
Kỳ vọng:
- danh sách file chỉ gồm `ai/**`, `contracts/rank/**`, `docs/rankContract.md`, `.github/workflows/ci.yml`, `.github/CODEOWNERS`, `.gitignore`;
- không có `.venv`, `__pycache__`;
- lệnh grep chỉ khớp với `dev-key` (khóa giả dùng khi chạy local, ghi trong README và kế hoạch), không khớp khóa thật nào.

- [ ] **Bước 4: Chạy `/verify` và `/review-diff`**

Chạy `/verify`, sau đó chạy `/review-diff dev` (dùng `security-reviewer` cho `ai/app/auth.py`, `limits.py`, `main.py`). Phát hiện nào đúng thì sửa trên nhánh, mỗi lần sửa một commit.

- [ ] **Bước 5: Bàn giao, không tự push**

Báo người dùng:
- danh sách commit (`git log --oneline origin/dev..HEAD`);
- số test;
- 2 việc của người giữ repo: thêm check `AI (ruff + pytest, mock)` vào ruleset, và bật "Require review from Code Owners". Lệnh có sẵn ở Phụ lục A, bước A3.

Chỉ push nhánh và mở PR vào `dev` khi người dùng yêu cầu rõ (CLAUDE.md 1.1, 1.2).

---

## Phụ lục A: Ruleset (K2) và việc sau khi merge Phần 1

Chỉ **admin repo `HoangAnh-ToiChoi/SchoolarsGo`** chạy được các lệnh này. Tài khoản `boppyorca` chỉ có quyền push nên API trả 403 hoặc 404. Tên check là **tên job** trong `ci.yml`, phải khớp từng ký tự. `integration_id: 15368` là GitHub Actions: chỉ kết quả do Actions báo mới được tính, tránh status giả đặt bằng API.

Tình trạng đọc ngày 2026-11-30:
- `dev` chưa có rule nào.
- Ruleset `main` (id `27615030`) đòi `CI / Build Frontend` và `CI / Lint Backen`. Không job nào có tên này, nên PR vào `main` chờ mãi.

**Hệ quả với quy trình:** có `required_status_checks` thì một commit chỉ vào được `dev` khi chính commit đó đã có check xanh. Vì vậy không còn push thẳng commit merge local lên `dev` được: CLAUDE.md 1.1 bước 4 phải đổi thành "mở PR vào `dev`, CI xanh rồi bấm merge (merge commit)". Nhóm đang làm như vậy với #73 và #74.

- [ ] **A1. Tạo ruleset `dev`: 4 check hiện có, cấm xóa và force-push, bắt PR + Code Owners**

```bash
cat > rulesetDev.json <<'JSON'
{
  "name": "Bảo vệ dev",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["refs/heads/dev"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 1,
        "dismiss_stale_reviews_on_push": false,
        "require_code_owner_review": true,
        "require_last_push_approval": false,
        "required_review_thread_resolution": false,
        "allowed_merge_methods": ["merge"]
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": false,
        "do_not_enforce_on_create": false,
        "required_status_checks": [
          { "context": "Backend (lint + test)", "integration_id": 15368 },
          { "context": "Frontend (lint + test + build)", "integration_id": 15368 },
          { "context": "Integration (Supabase local)", "integration_id": 15368 },
          { "context": "Harness (hook test + quy ước)", "integration_id": 15368 }
        ]
      }
    }
  ]
}
JSON
gh api -X POST repos/HoangAnh-ToiChoi/SchoolarsGo/rulesets --input rulesetDev.json --jq '.id'
```

`require_code_owner_review` chưa có tác dụng khi repo chưa có `.github/CODEOWNERS`. Sau khi Phần 1 merge, nó bắt owner duyệt các file trong `contracts/`, `docs/rankContract.md` và `ai/`.

- [ ] **A2. Sửa tên check của ruleset `main` cho khớp 4 job, giữ nguyên các rule khác**

```bash
gh api repos/HoangAnh-ToiChoi/SchoolarsGo/rulesets/27615030 \
  --jq '{name, target, enforcement, conditions, rules: [.rules[] | if .type == "required_status_checks"
        then .parameters.required_status_checks = [
          {context: "Backend (lint + test)", integration_id: 15368},
          {context: "Frontend (lint + test + build)", integration_id: 15368},
          {context: "Integration (Supabase local)", integration_id: 15368},
          {context: "Harness (hook test + quy ước)", integration_id: 15368}]
        else . end]}' > rulesetMain.json
gh api -X PUT repos/HoangAnh-ToiChoi/SchoolarsGo/rulesets/27615030 --input rulesetMain.json --jq '.id'
```

Kiểm K2 đạt:

```bash
gh api repos/HoangAnh-ToiChoi/SchoolarsGo/rules/branches/dev  --jq '[.[] | select(.type=="required_status_checks") | .parameters.required_status_checks[].context]'
gh api repos/HoangAnh-ToiChoi/SchoolarsGo/rules/branches/main --jq '[.[] | select(.type=="required_status_checks") | .parameters.required_status_checks[].context]'
```
Kỳ vọng: cả hai in đúng 4 tên job ở trên.

- [ ] **A3. SAU KHI PR Phần 1 merge vào `dev`: thêm check AI vào cả hai ruleset**

**Chưa được làm trước khi merge.** Trước đó job `AI (ruff + pytest, mock)` chưa có trên `dev`, nên check bắt buộc này không bao giờ được báo và mọi PR vào `dev` bị chặn. Làm sau khi merge thì an toàn: job luôn chạy và tự báo xanh khi PR không đụng `ai/`, `contracts/`, `ci.yml` (Task 7).

Chạy cho từng id: id `dev` lấy từ kết quả A1, id `main` là `27615030`.

```bash
for ID in <id-dev> 27615030; do
  gh api repos/HoangAnh-ToiChoi/SchoolarsGo/rulesets/$ID \
    --jq '{name, target, enforcement, conditions, rules: [.rules[] | if .type == "required_status_checks"
          then .parameters.required_status_checks += [{context: "AI (ruff + pytest, mock)", integration_id: 15368}]
          else . end]}' > ruleset$ID.json
  gh api -X PUT repos/HoangAnh-ToiChoi/SchoolarsGo/rulesets/$ID --input ruleset$ID.json --jq '.id'
done
```

Kiểm: chạy lại 2 lệnh kiểm của A2, kỳ vọng mỗi nhánh in 5 tên. Sau đó mở một PR thử chỉ sửa `docs/` và xem job AI có báo xanh (`run=false`) để PR không bị kẹt.

Ruleset `main` hiện có `pull_request` với `require_code_owner_review: false`. Nếu muốn PR release vào `main` cũng bắt Code Owners thì đổi thành `true` bằng cùng cách.

---

## Tự rà kế hoạch so với thiết kế

| Yêu cầu trong `aiRecommend.md` (Phần 1) | Task |
|---|---|
| Hợp đồng v1, sửa `docs/rankContract.md` | 8 |
| `contracts/rank/*.json` là nguồn sự thật, BE + AI cùng kiểm | 2, 5, 6 (phía AI); phía BE ở Phần 3 |
| `/v1/rank`, `/v1/similar`, `/health`, `ready` | 5, 6 |
| `x-internal-key`, body 1 MB, tối đa 200 mục, định dạng lỗi | 6 |
| `extra="ignore"` | 2 |
| `contentHash` + cache vector | 2, 3, 5 |
| Lý do mẫu câu `field` / `requirement` / `experience`, tối đa 3 | 4 |
| `explain=false` bỏ lý do | 5, 6 |
| `TOO_LONG`, `NO_TEXT` | 5 |
| Log không chứa nội dung hồ sơ | 6 |
| `RANK_MODEL=mock`, không tải model | 1, 5 |
| Job CI luôn chạy, check bắt buộc | 7 |
| CODEOWNERS, FE + BE + AI duyệt | 8 (kèm giới hạn ở trên) |
| Chưa code khi K1–K4 chưa xong | Điều kiện trước khi bắt đầu, Task 0 |

Toàn bộ code Python, file mẫu và test trong kế hoạch này đã được chạy thử ngày 2026-11-29 trong một thư mục nháp ngoài repo: `uv lock` / `sync` (FastAPI 0.165, Pydantic 2.14), 39 test qua, ruff sạch, uvicorn `--factory` chạy được, log không lộ hồ sơ, logic dò thay đổi của CI đúng ở 3 trường hợp.

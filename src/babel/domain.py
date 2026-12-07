"""Pure question parsing and deterministic proportional allocation."""
from dataclasses import dataclass, asdict
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re
import unicodedata

TYPES = ("boolean", "single", "multiple")
TYPE_NAMES = dict(zip(TYPES, ("判断题", "单选题", "多选题")))
HEADERS = ("一层知识归类", "二层知识归类", "题目类型", "题目表述", "答案选项", "正确答案", "题目解析", "备注")
TRUE = {"对", "正确", "是", "true", "t", "√", "1"}
FALSE = {"错", "错误", "否", "false", "f", "×", "0"}


def text(value):
    return "" if value is None else str(value).strip()


def normalize(value):
    return "".join(c for c in unicodedata.normalize("NFKC", value).casefold()
                   if not c.isspace() and not unicodedata.category(c).startswith(("P", "Z")))


@dataclass
class Question:
    category1: str
    category2: str
    type: str
    stem: str
    options: list
    answer: list
    explanation: str = ""
    remark: str = ""

    def to_dict(self):
        return asdict(self)

    @property
    def fingerprint(self):
        opts = {o["id"]: normalize(o["text"]) for o in self.options}
        payload = [normalize(self.stem), sorted(opts.values()), sorted(opts[k] for k in self.answer)]
        return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()


def parse_question(row):
    if len(row) < 7 or len(row) > 8:
        raise ValueError("需要八列（备注允许为空）")
    cat1, cat2, kind, stem, raw_options, raw_answer, explanation, remark = [text(v) for v in list(row) + [None] * (8-len(row))]
    kinds = {**{v:k for k,v in TYPE_NAMES.items()}, **{k:k for k in TYPES}, "判断":"boolean", "单选":"single", "多选":"multiple"}
    kind = kinds.get(kind.lower())
    if not kind or not stem:
        raise ValueError("题型无法识别或题干为空")
    if not raw_answer:
        raise ValueError("正确答案为空")
    lines = [v.strip() for v in raw_options.splitlines() if v.strip()]
    if not lines and kind == "boolean":
        lines = ["A. 正确", "B. 错误"]
    if len(lines) < 2:
        raise ValueError("至少需要两个换行分隔的选项")
    options, labels = [], set()
    for i, line in enumerate(lines):
        if i >= 26:
            raise ValueError("首版最多支持 26 个选项")
        canonical = unicodedata.normalize("NFKC", line)
        match = re.match(r"^(?:\(([A-Za-z]|\d+)\)|([A-Za-z]|\d+)[.)、:：])\s*(.+)$", canonical)
        label = (match[1] or match[2]).upper() if match else chr(65+i)
        body = match[3].strip() if match else line
        if label in labels or not normalize(body):
            raise ValueError("选项标记重复或内容为空")
        labels.add(label)
        options.append({"id": f"o{i+1}", "label":label, "text":body})
    if len({normalize(o["text"]) for o in options}) != len(options):
        raise ValueError("规范化后选项内容冲突，请人工修正")
    answer_text = unicodedata.normalize("NFKC", raw_answer).strip()
    # Boolean meanings take precedence over numeric option labels.
    boolean = answer_text.casefold()
    if kind == "boolean" and boolean in TRUE | FALSE and answer_text.upper() not in labels:
        meanings = TRUE if boolean in TRUE else FALSE
        answer = [o["id"] for o in options if o["text"].casefold() in meanings]
        if len(answer) != 1:
            raise ValueError("判断答案无法对应选项，请使用明确的对/错选项")
    else:
        tokens = [t for t in re.split(r"[\s,，、;；/|]+", answer_text.upper()) if t]
        if len(tokens) == 1 and re.fullmatch(r"[A-Z]{2,}", tokens[0]) and tokens[0] not in labels:
            tokens = list(tokens[0])
        answer = []
        for token in tokens:
            token = token.strip("().")
            found = [o["id"] for o in options if o["label"] == token]
            if not found:
                found = [o["id"] for o in options if o["text"].casefold() == token.casefold()]
            if len(found) != 1 or found[0] in answer:
                raise ValueError(f"答案 {token} 无法唯一对应选项或重复")
            answer.extend(found)
    if len(answer) != 1 and kind in ("single", "boolean"):
        raise ValueError("判断/单选题必须有一个正确答案")
    if kind == "boolean" and len(options) != 2:
        raise ValueError("判断题必须有两个选项")
    if kind == "multiple" and len(answer) < 2:
        raise ValueError("多选题至少需要两个正确答案")
    return Question(cat1,cat2,kind,stem,options,answer,explanation,remark)


def allocate(total, weights):
    if isinstance(total, bool) or not isinstance(total, int) or total <= 0:
        raise ValueError("总题数必须为正整数")
    try:
        values = [Decimal(str(weights.get(k, 0))) for k in TYPES]
    except InvalidOperation as exc:
        raise ValueError("比例必须为数字") from exc
    if any(not x.is_finite() or x < 0 for x in values) or sum(values) <= 0:
        raise ValueError("比例不能为负数且合计必须大于零")
    exact = [total*x/sum(values) for x in values]
    counts = [int(x) for x in exact]
    order = sorted(range(3), key=lambda i: (-(exact[i]-counts[i]), i))
    for i in order[:total-sum(counts)]:
        counts[i] += 1
    return dict(zip(TYPES,counts))

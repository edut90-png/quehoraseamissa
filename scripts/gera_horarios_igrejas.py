#!/usr/bin/env python3
import argparse
import csv
import re
import unicodedata
from pathlib import Path


DAY_TO_INDEX = {
    "domingo": 0,
    "segunda": 1,
    "terca": 2,
    "quarta": 3,
    "quinta": 4,
    "sexta": 5,
    "sabado": 6,
}
DAY_PATTERN = r"(?:segunda|terça|terca|quarta|quinta|sexta|sábado|sabado|domingo)(?:-feira)?s?"
SEGMENT_START_RE = re.compile(
    rf"(?P<label>(?:de\s+|nas\s+|aos\s+|toda\s+|todo\s+)?{DAY_PATTERN}(?:\s*(?:,|e)\s*{DAY_PATTERN})*(?:\s*(?:a|à|as)\s*{DAY_PATTERN})?)\s*:",
    re.IGNORECASE,
)
TIME_RE = re.compile(r"(?<!\d)(\d{1,2})(?:h(?:(\d{2}))?|:(\d{2}))(?!\d)", re.IGNORECASE)
RANGE_RE = re.compile(
    r"(?<!\d)\d{1,2}(?:h\d{0,2}|:\d{2}|\s*h)\s*(?:às|as|a|-)\s*\d{1,2}(?:h\d{0,2}|:\d{2}|\s*h)",
    re.IGNORECASE,
)
DAY_TOKEN_RE = re.compile(DAY_PATTERN, re.IGNORECASE)
NOISE_PATTERNS = [
    re.compile(r"\([^)]*\)"),
    re.compile(r"[●•·▪]"),
    re.compile(r"\s+"),
]
IGNORE_BLOCK_RE = re.compile(
    r"(adora[cç][aã]o|sant[ií]ssimo|todo dia|1ª\s*sexta|1a\s*sexta|primeira\s*sexta|obs\.)",
    re.IGNORECASE,
)
CAPELA_BLOCK_RE = re.compile(
    r"(?i)\bcapela\b\s+(?P<nome>.+?)\s*:\s*(?P<body>.*?)(?=(?:\bcapela\b\s+.+?:)|$)"
)


def slug(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def normalize_spaces(text: str) -> str:
    for pattern in NOISE_PATTERNS:
        text = pattern.sub(" ", text or "")
    return (text or "").strip()


def preprocess_text(text: str) -> str:
    text = normalize_spaces(text or "")
    text = re.sub(
        rf"\btoda\s+({DAY_PATTERN})\s+e\s+aos\s+({DAY_PATTERN})\s*,\s*((?:às\s+)?\d{{1,2}}(?:h\d{{0,2}}|:\d{{2}}))",
        r"\1: \3 \2: \3",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        rf"(?<!:)\b({DAY_PATTERN})\b\s+(?=(?:às\s+)?\d{{1,2}}(?:h|:))",
        r"\1: ",
        text,
        flags=re.IGNORECASE,
    )
    return text


def normalize_day_token(token: str) -> str:
    return slug(token).replace("feira", "").strip().rstrip("s")


def parse_days(label: str) -> list[int]:
    normalized = normalize_spaces(label.lower())
    normalized = (
        normalized.replace("às", "a")
        .replace(" as ", " a ")
        .replace(" à ", " a ")
        .replace(" de ", " ")
        .replace(" nas ", " ")
        .replace(" aos ", " ")
        .replace(" ao ", " ")
        .replace(" toda ", " ")
        .replace(" todo ", " ")
    )
    tokens = [normalize_day_token(token.group()) for token in DAY_TOKEN_RE.finditer(normalized)]
    if not tokens:
        return []

    if " a " in f" {normalized} " and len(tokens) == 2:
        start = DAY_TO_INDEX.get(tokens[0])
        end = DAY_TO_INDEX.get(tokens[1])
        if start is not None and end is not None and start <= end:
            return list(range(start, end + 1))

    deduped = []
    for token in tokens:
        day_index = DAY_TO_INDEX.get(token)
        if day_index is not None and day_index not in deduped:
            deduped.append(day_index)
    return deduped


def split_segments(text: str) -> list[tuple[str, str]]:
    matches = list(SEGMENT_START_RE.finditer(text))
    segments = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        label = match.group("label").strip()
        body = text[start:end].strip(" .;")
        if body:
            segments.append((label, body))
    return segments


def normalize_hour(hour: int, minute: int) -> str:
    return f"{hour:02d}:{minute:02d}"


def extract_times(text: str) -> list[str]:
    clean_text = normalize_spaces(text)
    times = []
    for match in TIME_RE.finditer(clean_text):
        hour = int(match.group(1))
        minute = int(match.group(2) or match.group(3) or "00")
        snippet = clean_text[match.start(): match.end() + 15]
        if RANGE_RE.match(snippet):
            continue
        formatted = normalize_hour(hour, minute)
        if formatted not in times:
            times.append(formatted)
    return times


def trim_body(body: str) -> tuple[str, bool]:
    match = IGNORE_BLOCK_RE.search(body)
    if not match:
        return body.strip(" .;"), False
    prefix = body[: match.start()].strip(" .;,-")
    if prefix and extract_times(prefix):
        return prefix, True
    return "", True


def parse_schedule_text(church_id: str, church_name: str, city: str, raw_text: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    normalized_text = preprocess_text(raw_text or "")
    if not normalized_text:
        return [], []

    rows = []
    review_rows = []

    for label, body in split_segments(normalized_text):
        days = parse_days(label)
        if not days:
            review_rows.append(
                {
                    "igreja_id": church_id,
                    "nome": church_name,
                    "cidade": city,
                    "motivo": "dias_nao_identificados",
                    "trecho": f"{label}: {body}",
                }
            )
            continue

        trimmed_body, changed = trim_body(body)
        if changed and not trimmed_body:
            review_rows.append(
                {
                    "igreja_id": church_id,
                    "nome": church_name,
                    "cidade": city,
                    "motivo": "trecho_ignorado",
                    "trecho": f"{label}: {body}",
                }
            )
            continue
        if trimmed_body:
            body = trimmed_body

        times = extract_times(body)
        if not times:
            review_rows.append(
                {
                    "igreja_id": church_id,
                    "nome": church_name,
                    "cidade": city,
                    "motivo": "horarios_nao_identificados",
                    "trecho": f"{label}: {body}",
                }
            )
            continue

        for day in days:
            for time in times:
                rows.append(
                    {
                        "igreja_id": church_id,
                        "dia_semana": str(day),
                        "horario": time,
                    }
                )

    seen = set()
    deduped = []
    for row in rows:
        key = (row["igreja_id"], row["dia_semana"], row["horario"])
        if key not in seen:
            seen.add(key)
            deduped.append(row)
    deduped.sort(key=lambda item: (int(item["igreja_id"]), int(item["dia_semana"]), item["horario"]))
    return deduped, review_rows


def split_parish_and_capela_blocks(raw_text: str) -> tuple[str, list[tuple[str, str]]]:
    text = normalize_spaces(raw_text or "")
    if not text:
        return "", []

    capela_blocks = []
    for match in CAPELA_BLOCK_RE.finditer(text):
        capela_name = normalize_spaces(match.group("nome"))
        capela_name = re.split(r"\s*[\(\-–—]\s*", capela_name, maxsplit=1)[0].strip(" .;,:")
        capela_body = match.group("body").strip(" .;")
        capela_blocks.append((capela_name, capela_body))

    parish_text = CAPELA_BLOCK_RE.sub("", text).strip(" .;")
    return parish_text, capela_blocks


def read_rows(input_path: Path) -> list[dict[str, str]]:
    with input_path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_rows(output_path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    with output_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def index_rows(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict[str, list[dict[str, str]]]]:
    parishes = []
    capelas_by_parent = {}
    for row in rows:
        row_type = (row.get("tipo") or "").strip().lower()
        if row_type == "paroquia":
            parishes.append(row)
        elif row_type == "capela":
            parent_id = (row.get("paroquia_id_mae") or "").strip()
            capelas_by_parent.setdefault(parent_id, []).append(row)
    return parishes, capelas_by_parent


def match_capela(capela_name: str, parent_id: str, capelas_by_parent: dict[str, list[dict[str, str]]]) -> dict[str, str] | None:
    candidates = capelas_by_parent.get(parent_id, [])
    target = slug(capela_name)
    if not target:
        return None

    for candidate in candidates:
        candidate_slug = slug(candidate.get("nome", ""))
        if candidate_slug == target:
            return candidate

    for candidate in candidates:
        candidate_slug = slug(candidate.get("nome", ""))
        if target in candidate_slug or candidate_slug in target:
            return candidate

    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera uma tabela normalizada com horários de missas.")
    parser.add_argument(
        "-i",
        "--input",
        default="igrejas_unificadas.csv",
        help="CSV bruto unificado com missas_raw.",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="horarios_igrejas.csv",
        help="CSV de saída com os horários normalizados.",
    )
    parser.add_argument(
        "--review-output",
        default="horarios_igrejas_revisao.csv",
        help="CSV com trechos que exigem revisão manual.",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {input_path}")

    rows = read_rows(input_path)
    parishes, capelas_by_parent = index_rows(rows)

    all_schedule_rows = []
    all_review_rows = []

    for parish in parishes:
        parish_id = (parish.get("id") or "").strip()
        parish_name = (parish.get("nome") or "").strip()
        city = (parish.get("cidade") or "").strip()
        parish_text, capela_blocks = split_parish_and_capela_blocks(parish.get("missas_raw", ""))

        schedule_rows, review_rows = parse_schedule_text(parish_id, parish_name, city, parish_text)
        all_schedule_rows.extend(schedule_rows)
        all_review_rows.extend(review_rows)

        for capela_name, capela_text in capela_blocks:
            capela = match_capela(capela_name, parish_id, capelas_by_parent)
            if not capela:
                all_review_rows.append(
                    {
                        "igreja_id": "",
                        "nome": capela_name,
                        "cidade": city,
                        "motivo": "capela_nao_mapeada",
                        "trecho": capela_text,
                    }
                )
                continue

            capela_id = (capela.get("id") or "").strip()
            capela_nome = (capela.get("nome") or capela_name).strip()
            schedule_rows, review_rows = parse_schedule_text(capela_id, capela_nome, city, capela_text)
            all_schedule_rows.extend(schedule_rows)
            all_review_rows.extend(review_rows)

    seen = set()
    deduped = []
    for row in all_schedule_rows:
        key = (row["igreja_id"], row["dia_semana"], row["horario"])
        if key not in seen:
            seen.add(key)
            deduped.append(row)
    deduped.sort(key=lambda item: (int(item["igreja_id"]), int(item["dia_semana"]), item["horario"]))

    write_rows(Path(args.output), deduped, ["igreja_id", "dia_semana", "horario"])
    write_rows(Path(args.review_output), all_review_rows, ["igreja_id", "nome", "cidade", "motivo", "trecho"])

    print(f"CSV gerado: {args.output} ({len(deduped)} linhas)")
    print(f"CSV gerado: {args.review_output} ({len(all_review_rows)} linhas)")


if __name__ == "__main__":
    main()

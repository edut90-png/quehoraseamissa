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
DAY_PATTERN = r"(?:(?:segunda|terça|terca|quarta|quinta|sexta)(?:s)?(?:-feira)?(?:s)?|(?:sábado|sabado|domingo)s?)"
SEGMENT_START_RE = re.compile(
    rf"(?P<label>(?:de\s+|nas\s+|aos\s+|toda\s+|todo\s+)?{DAY_PATTERN}(?:\s*(?:,|e)\s*{DAY_PATTERN})*(?:\s*(?:a|à|as)\s*{DAY_PATTERN})?)\s*:",
    re.IGNORECASE,
)
TIME_RE = re.compile(r"(?<!\d)(\d{1,2})(?:h(?:(\d{2}))?|:(\d{2}))(?!\d)", re.IGNORECASE)
RANGE_PAIR_RE = re.compile(
    r"(?P<start>\d{1,2}(?:h\d{0,2}|:\d{2}|\s*h))\s*(?:às|as|a|-|até)\s*(?P<end>\d{1,2}(?:h\d{0,2}|:\d{2}|\s*h))",
    re.IGNORECASE,
)
DAY_TOKEN_RE = re.compile(DAY_PATTERN, re.IGNORECASE)
NOISE_PATTERNS = [
    re.compile(r"\([^)]*\)"),
    re.compile(r"[●•·▪]"),
    re.compile(r"\s+"),
]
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
        rf"\btoda\s+({DAY_PATTERN})\s+e\s+aos\s+({DAY_PATTERN})\s*,\s*",
        r"\1: \2: ",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        rf"(?<!:)\b({DAY_PATTERN})\b\s+(?=(?:das?|de)\s+\d{{1,2}}|(?:às\s+)?\d{{1,2}}(?:h|:))",
        r"\1: ",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\bdas\s+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bde\s+(?=\d{1,2}(?:h|:))", "", text, flags=re.IGNORECASE)
    return text


def normalize_day_token(token: str) -> str:
    token = token.lower()
    token = token.replace("-feiras", "").replace("-feira", "")
    token = token.replace("feiras", "").replace("feira", "")
    return slug(token).strip().rstrip("s")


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


def split_prefix_and_nested_segments(body: str) -> tuple[str, list[tuple[str, str]]]:
    matches = list(SEGMENT_START_RE.finditer(body))
    if not matches:
        return body, []

    prefix = body[: matches[0].start()].strip(" .;")
    nested_segments = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        nested_label = match.group("label").strip()
        nested_body = body[start:end].strip(" .;")
        if nested_body:
            nested_segments.append((nested_label, nested_body))
    return prefix, nested_segments


def normalize_hour_string(value: str) -> str:
    match = TIME_RE.search(value)
    if not match:
        return ""
    hour = int(match.group(1))
    minute = int(match.group(2) or match.group(3) or "00")
    return f"{hour:02d}:{minute:02d}"


def extract_ranges(text: str) -> list[tuple[str, str]]:
    ranges = []
    for match in RANGE_PAIR_RE.finditer(text):
        start = normalize_hour_string(match.group("start"))
        end = normalize_hour_string(match.group("end"))
        if start and end:
            pair = (start, end)
            if pair not in ranges:
                ranges.append(pair)
    return ranges


def extract_single_times(text: str) -> list[str]:
    values = []
    for match in TIME_RE.finditer(text):
        formatted = normalize_hour_string(match.group(0))
        if formatted and formatted not in values:
            values.append(formatted)
    return values


def strip_non_confession_parts(body: str) -> tuple[str, str]:
    trimmed = body.strip()
    observacoes = []

    for marker in ["adoração:", "adoração ", "adoracao:", "adoracao "]:
        idx = trimmed.lower().find(marker)
        if idx != -1:
            observacoes.append(trimmed[idx:].strip(" .;"))
            trimmed = trimmed[:idx].strip(" .;")
            break

    return trimmed, " | ".join(observacoes)


def parse_confession_text(
    church_id: str,
    church_name: str,
    city: str,
    raw_text: str,
    url_fonte: str,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    normalized_text = preprocess_text(raw_text or "")
    if not normalized_text:
        return [], []

    rows = []
    review_rows = []

    for label, body in split_segments(normalized_text):
        prefix_body, nested_segments = split_prefix_and_nested_segments(body)
        if nested_segments:
            if prefix_body:
                nested_text = f"{label}: {prefix_body}"
                nested_rows, nested_review = parse_confession_text(church_id, church_name, city, nested_text, url_fonte)
                rows.extend(nested_rows)
                review_rows.extend(nested_review)
            for nested_label, nested_body in nested_segments:
                nested_text = f"{nested_label}: {nested_body}"
                nested_rows, nested_review = parse_confession_text(church_id, church_name, city, nested_text, url_fonte)
                rows.extend(nested_rows)
                review_rows.extend(nested_review)
            continue

        days = parse_days(label)
        if not days:
            review_rows.append(
                {
                    "igreja_id": church_id,
                    "nome": church_name,
                    "cidade": city,
                    "motivo": "dias_nao_identificados",
                    "trecho": f"{label}: {body}",
                    "url_fonte": url_fonte,
                }
            )
            continue

        body, stripped_observation = strip_non_confession_parts(body)
        ranges = extract_ranges(body)
        singles = extract_single_times(body) if not ranges else []
        observacao = ""
        lower_body = body.lower()
        if any(term in lower_body for term in ["agendamento", "antes", "depois", "ordem de chegada", "durante", "passio domini"]):
            observacao = body.strip()
        if stripped_observation:
            observacao = f"{observacao} | {stripped_observation}".strip(" |") if observacao else stripped_observation

        if not ranges and not singles and not observacao:
            review_rows.append(
                {
                    "igreja_id": church_id,
                    "nome": church_name,
                    "cidade": city,
                    "motivo": "horarios_nao_identificados",
                    "trecho": f"{label}: {body}",
                    "url_fonte": url_fonte,
                }
            )
            continue

        for day in days:
            if ranges:
                for start, end in ranges:
                    rows.append(
                        {
                            "igreja_id": church_id,
                            "dia_semana": str(day),
                            "hora_inicio": start,
                            "hora_fim": end,
                            "observacao": observacao,
                            "url_fonte": url_fonte,
                        }
                    )
            elif singles:
                for single in singles:
                    rows.append(
                        {
                            "igreja_id": church_id,
                            "dia_semana": str(day),
                            "hora_inicio": single,
                            "hora_fim": "",
                            "observacao": observacao or body.strip(),
                            "url_fonte": url_fonte,
                        }
                    )
            else:
                rows.append(
                    {
                        "igreja_id": church_id,
                        "dia_semana": str(day),
                        "hora_inicio": "",
                        "hora_fim": "",
                        "observacao": body.strip(),
                        "url_fonte": url_fonte,
                    }
                )

    seen = set()
    deduped = []
    for row in rows:
        key = (
            row["igreja_id"],
            row["dia_semana"],
            row["hora_inicio"],
            row["hora_fim"],
            row["observacao"],
            row["url_fonte"],
        )
        if key not in seen:
            seen.add(key)
            deduped.append(row)
    deduped.sort(key=lambda item: (int(item["igreja_id"]), int(item["dia_semana"]), item["hora_inicio"], item["hora_fim"]))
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
    parser = argparse.ArgumentParser(description="Gera uma tabela normalizada com horários de confissões.")
    parser.add_argument(
        "-i",
        "--input",
        default="igrejas_unificadas.csv",
        help="CSV bruto unificado com confissoes_raw.",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="confissoes_igrejas.csv",
        help="CSV de saída com as confissões normalizadas.",
    )
    parser.add_argument(
        "--review-output",
        default="confissoes_igrejas_revisao.csv",
        help="CSV com trechos que exigem revisão manual.",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {input_path}")

    rows = read_rows(input_path)
    parishes, capelas_by_parent = index_rows(rows)

    all_rows = []
    all_review_rows = []

    for parish in parishes:
        parish_id = (parish.get("id") or "").strip()
        parish_name = (parish.get("nome") or "").strip()
        city = (parish.get("cidade") or "").strip()
        url_fonte = (parish.get("url_fonte") or "").strip()
        parish_text, capela_blocks = split_parish_and_capela_blocks(parish.get("confissoes_raw", ""))

        parsed_rows, review_rows = parse_confession_text(parish_id, parish_name, city, parish_text, url_fonte)
        all_rows.extend(parsed_rows)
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
                        "url_fonte": url_fonte,
                    }
                )
                continue

            capela_id = (capela.get("id") or "").strip()
            capela_nome = (capela.get("nome") or capela_name).strip()
            parsed_rows, review_rows = parse_confession_text(capela_id, capela_nome, city, capela_text, url_fonte)
            all_rows.extend(parsed_rows)
            all_review_rows.extend(review_rows)

    seen = set()
    deduped = []
    for row in all_rows:
        key = (
            row["igreja_id"],
            row["dia_semana"],
            row["hora_inicio"],
            row["hora_fim"],
            row["observacao"],
            row["url_fonte"],
        )
        if key not in seen:
            seen.add(key)
            deduped.append(row)
    deduped.sort(key=lambda item: (int(item["igreja_id"]), int(item["dia_semana"]), item["hora_inicio"], item["hora_fim"]))

    write_rows(Path(args.output), deduped, ["igreja_id", "dia_semana", "hora_inicio", "hora_fim", "observacao", "url_fonte"])
    write_rows(Path(args.review_output), all_review_rows, ["igreja_id", "nome", "cidade", "motivo", "trecho", "url_fonte"])

    print(f"CSV gerado: {args.output} ({len(deduped)} linhas)")
    print(f"CSV gerado: {args.review_output} ({len(all_review_rows)} linhas)")


if __name__ == "__main__":
    main()

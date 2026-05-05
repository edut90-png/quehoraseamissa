#!/usr/bin/env python3
import csv
import unicodedata
from pathlib import Path

import requests


API_KEY = "AIzaSyBKLdtz1ctQLQ4En7WqVFj0z-7xIdLX42w"
INPUT_CSV = "igrejas_unificadas.csv"
OUTPUT_CSV = "paroquias_com_dados_geocodificados.csv"
SEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"
REGION_ALIASES = {
    "w/norte": "asa norte",
    "w/sul": "asa sul",
}


def normalize_text(value: str) -> str:
    if not value:
        return ""
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = value.lower()
    return " ".join(
        "".join(char if char.isalnum() or char.isspace() else " " for char in value).split()
    )


def normalize_region(value: str) -> str:
    normalized = normalize_text(value)
    return REGION_ALIASES.get(normalized, normalized)


def normalize_name(row: dict[str, str]) -> str:
    return (
        row.get("nome")
        or row.get("nome_paroquia_pagina")
        or row.get("nome_paroquia_lista")
        or ""
    ).strip()


def normalize_type_label(row: dict[str, str]) -> str:
    raw_type = (row.get("tipo") or "").strip().lower()
    if raw_type == "capela":
        return "capela"
    if raw_type == "paroquia":
        return "paróquia"
    return ""


def load_parishes(path: str) -> list[dict[str, str]]:
    input_path = Path(path)
    with input_path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def build_query(row: dict[str, str]) -> str:
    type_label = normalize_type_label(row)
    name = normalize_name(row)
    region = normalize_region(row.get("cidade", ""))
    return " ".join(part for part in (type_label, name, region) if part)


def search_places(query: str) -> list[dict]:
    params = {
        "query": query,
        "key": API_KEY,
        "language": "pt-BR",
        "region": "br",
    }
    response = requests.get(SEARCH_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    status = data.get("status")
    if status not in {"OK", "ZERO_RESULTS"}:
        raise RuntimeError(f"Erro no Text Search: {status} - {data.get('error_message')}")

    return data.get("results", [])


def fetch_details(place_id: str) -> dict:
    params = {
        "place_id": place_id,
        "fields": "place_id,name,geometry,formatted_address,types,website,url",
        "key": API_KEY,
        "language": "pt-BR",
        "region": "br",
    }

    response = requests.get(DETAILS_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    status = data.get("status")
    if status != "OK":
        raise RuntimeError(f"Erro no Details ({place_id}): {status} - {data.get('error_message')}")

    return data.get("result", {})


def choose_best_candidate(results: list[dict]) -> tuple[dict | None, str]:
    if not results:
        return None, "sem_resultados"
    place_id = results[0].get("place_id")
    if not place_id:
        return None, "sem_place_id"
    return fetch_details(place_id), "ok"


def build_output_row(row: dict[str, str], details: dict | None) -> dict[str, str]:
    output = dict(row)
    location = (details or {}).get("geometry", {}).get("location", {})
    output["place_id"] = (details or {}).get("place_id", "")
    output["latitude"] = location.get("lat", "")
    output["longitude"] = location.get("lng", "")
    return output


def main() -> None:
    parishes = load_parishes(INPUT_CSV)
    output_rows = []
    seen_place_ids = set()

    for parish in parishes:
        parish_name = normalize_name(parish)
        try:
            if not parish_name:
                output_rows.append(build_output_row(parish, None))
                print("REVIEW: <sem nome> -> nome_vazio")
                continue

            query = build_query(parish)
            results = search_places(query)
            details, status = choose_best_candidate(results)

            if not details:
                output_rows.append(build_output_row(parish, None))
                print(f"REVIEW: {parish_name} -> {status}")
                continue

            place_id = details.get("place_id", "")
            if place_id in seen_place_ids:
                output_rows.append(build_output_row(parish, None))
                print(f"REVIEW: {parish_name} -> duplicado ({place_id})")
                continue

            seen_place_ids.add(place_id)
            output_rows.append(build_output_row(parish, details))
            print(f"OK: {parish_name} -> {place_id}")
        except Exception as exc:
            output_rows.append(build_output_row(parish, None))
            print(f"ERRO: {parish_name} -> {exc}")

    fieldnames = list(parishes[0].keys()) + [
        "place_id",
        "latitude",
        "longitude",
    ]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"CSV gerado: {OUTPUT_CSV} ({len(output_rows)} linhas)")


if __name__ == "__main__":
    main()

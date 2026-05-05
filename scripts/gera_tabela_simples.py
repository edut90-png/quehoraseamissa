#!/usr/bin/env python3
import argparse
import csv
from pathlib import Path


def read_rows(input_path: Path) -> list[dict[str, str]]:
    with input_path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def build_simple_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    simple_rows: list[dict[str, str]] = []
    for index, row in enumerate(rows, start=1):
        simple_rows.append(
            {
                "id": (row.get("id") or str(index)).strip(),
                "nome": (row.get("nome") or row.get("nome_paroquia_pagina") or row.get("nome_paroquia_lista") or "").strip(),
                "tipo": (row.get("tipo") or "paroquia").strip(),
                "paroquia_id_mae": (row.get("paroquia_id_mae") or row.get("paroquia_vinculada_id") or "").strip(),
                "cidade": row.get("cidade", "").strip(),
                "latitude": row.get("latitude", "").strip(),
                "longitude": row.get("longitude", "").strip(),
            }
        )
    return simple_rows


def write_rows(output_path: Path, rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "id",
        "nome",
        "tipo",
        "paroquia_id_mae",
        "cidade",
        "latitude",
        "longitude",
    ]
    with output_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera uma tabela para carga no app a partir do CSV geocodificado.")
    parser.add_argument(
        "-i",
        "--input",
        default="paroquias_com_dados_geocodificados.csv",
        help="CSV de entrada com latitude e longitude.",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="igrejas_para_sql.csv",
        help="CSV de saída no schema atual da aplicação.",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    rows = read_rows(input_path)
    simple_rows = build_simple_rows(rows)
    write_rows(output_path, simple_rows)

    print(f"CSV gerado: {output_path} ({len(simple_rows)} linhas)")


if __name__ == "__main__":
    main()

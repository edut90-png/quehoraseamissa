import csv
import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE = "https://arqbrasilia.com.br"
OUTPUT_CSV = "igrejas_unificadas.csv"

VICARIATOS = [
    "https://arqbrasilia.com.br/vicariato-norte/",
    #"https://arqbrasilia.com.br/vicariato-sul/",
    #"https://arqbrasilia.com.br/vicariato-centro/",
    #"https://arqbrasilia.com.br/vicariato-leste/",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def limpar(txt):
    return re.sub(r"\s+", " ", txt or "").strip()


def linhas_do_campo(soup, classe):
    bloco = soup.select_one(f".{classe}")
    if not bloco:
        return []

    linhas = []
    for paragraph in bloco.find_all("p"):
        for br in paragraph.find_all("br"):
            br.replace_with("\n")
        texto = paragraph.get_text("\n", strip=True)
        for linha in texto.splitlines():
            linha = limpar(linha)
            if linha:
                linhas.append(linha)
    return linhas


def extrair_paroquias(url_vicariato):
    r = requests.get(url_vicariato, headers=HEADERS, timeout=20)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")
    resultados = []
    colunas = soup.select("div.elementor-column")

    for coluna in colunas:
        h5 = coluna.find("h5")
        if not h5:
            continue

        setor = limpar(h5.get_text())
        if not setor.lower().startswith("setor"):
            continue

        editor = coluna.select_one("div.elementor-widget-text-editor")
        if not editor:
            continue

        cidade_atual = None

        for p in editor.find_all("p"):
            texto_p = limpar(p.get_text(" ", strip=True))
            if not texto_p:
                continue

            if p.find("strong") or p.find("b"):
                cidade_atual = texto_p
                continue

            for a in p.find_all("a", href=True):
                nome = limpar(a.get_text())
                href = urljoin(BASE, a["href"])
                if nome and cidade_atual:
                    resultados.append(
                        {
                            "cidade": cidade_atual,
                            "nome_paroquia": nome,
                            "url_paroquia": href,
                        }
                    )

    vistos = set()
    unicos = []
    for item in resultados:
        chave = (item["nome_paroquia"], item["url_paroquia"])
        if chave not in vistos:
            vistos.add(chave)
            unicos.append(item)

    return unicos


def texto_do_campo(soup, classe):
    bloco = soup.select_one(f".{classe}")
    if not bloco:
        return ""
    return limpar(bloco.get_text(" ", strip=True))


def link_do_campo(soup, classe):
    bloco = soup.select_one(f".{classe}")
    if not bloco:
        return ""
    a = bloco.find("a", href=True)
    if not a:
        return ""
    return a["href"].strip()


def normalizar_nome_capela(nome):
    nome = limpar(nome)
    nome = re.sub(r"^[\s\-–—:;,.]+", "", nome)
    nome = re.sub(r"[\s\-–—:;,.]+$", "", nome)
    nome = re.sub(r"\s*\([^)]*\)\s*$", "", nome)
    nome = re.sub(r"\s+[–—-]\s+\d.*$", "", nome)
    nome = re.sub(r"\s+(?=\d{1,2}(?:h|:\d{2}))", "", nome)
    return nome.strip()


def extrair_capelas_das_linhas(linhas):
    capelas = []
    for linha in linhas:
        if "capela" not in linha.lower():
            continue

        for match in re.finditer(r"(?i)\bcapela\b\s+(.+?)(?=(?i:\bcapela\b)|$)", linha):
            trecho = match.group(1)
            trecho = re.split(r"\s*:\s*", trecho, maxsplit=1)[0]
            nome = normalizar_nome_capela(trecho)
            if not nome:
                continue
            if any(
                token in nome.lower()
                for token in ["matriz", "domingo", "segunda", "terça", "terca", "quarta", "quinta", "sexta", "sábado", "sabado"]
            ):
                continue
            if nome not in capelas:
                capelas.append(nome)
    return capelas


def extrair_dados_paroquia(url):
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")

    h1 = soup.find("h1")
    nome = limpar(h1.get_text()) if h1 else ""

    dados = {
        "nome_paroquia_pagina": nome,
        "endereco": texto_do_campo(soup, "geodir-field-endereo"),
        "telefone": texto_do_campo(soup, "geodir-field-telefone"),
        "whatsapp": texto_do_campo(soup, "geodir-field-whatsapp"),
        "email": texto_do_campo(soup, "geodir-field-e_mail"),
        "horario_secretaria_raw": texto_do_campo(soup, "geodir-field-horrios_da_secretaria"),
        "site": link_do_campo(soup, "geodir-field-site"),
        "instagram": link_do_campo(soup, "geodir-field-instagram"),
        "facebook": link_do_campo(soup, "geodir-field-facebook"),
        "missas_raw": texto_do_campo(soup, "geodir-field-horrios_de_missa"),
        "confissoes_raw": texto_do_campo(soup, "geodir-field-horrios_de_confisso"),
    }
    dados["capelas"] = extrair_capelas_das_linhas(linhas_do_campo(soup, "geodir-field-horrios_de_missa"))
    return dados


def montar_registro(id_atual, nome, tipo, paroquia_id_mae, cidade, url_fonte, dados):
    return {
        "id": str(id_atual),
        "nome": nome,
        "tipo": tipo,
        "paroquia_id_mae": str(paroquia_id_mae) if paroquia_id_mae else "",
        "cidade": cidade,
        "endereco": dados["endereco"],
        "telefone": dados["telefone"],
        "whatsapp": dados["whatsapp"],
        "instagram": dados["instagram"],
        "facebook": dados["facebook"],
        "website": dados["site"],
        "email": dados["email"],
        "url_fonte": url_fonte,
        "horario_secretaria_raw": dados["horario_secretaria_raw"],
        "missas_raw": dados["missas_raw"],
        "confissoes_raw": dados["confissoes_raw"],
    }


def main():
    todas_paroquias = []

    for url_vicariato in VICARIATOS:
        print(f"Raspando vicariato: {url_vicariato}")
        paroquias = extrair_paroquias(url_vicariato)
        print(f"Encontradas: {len(paroquias)}")
        todas_paroquias.extend(paroquias)

    vistos = set()
    paroquias_unicas = []
    for item in todas_paroquias:
        chave = (item["nome_paroquia"], item["url_paroquia"])
        if chave not in vistos:
            vistos.add(chave)
            paroquias_unicas.append(item)

    print(f"Total de paróquias únicas: {len(paroquias_unicas)}")

    registros = []
    proximo_id = 1

    for i, paroquia in enumerate(paroquias_unicas, start=1):
        print(f"[{i}/{len(paroquias_unicas)}] {paroquia['nome_paroquia']}")

        try:
            dados = extrair_dados_paroquia(paroquia["url_paroquia"])
            nome_paroquia = dados["nome_paroquia_pagina"] or paroquia["nome_paroquia"]
            id_paroquia = proximo_id

            registros.append(
                montar_registro(
                    id_paroquia,
                    nome_paroquia,
                    "paroquia",
                    "",
                    paroquia["cidade"],
                    paroquia["url_paroquia"],
                    dados,
                )
            )
            proximo_id += 1

            for capela in dados["capelas"]:
                registros.append(
                    montar_registro(
                        proximo_id,
                        capela,
                        "capela",
                        id_paroquia,
                        paroquia["cidade"],
                        paroquia["url_paroquia"],
                        dados,
                    )
                )
                proximo_id += 1

        except Exception as exc:
            print(f"Erro em {paroquia['url_paroquia']}: {exc}")

        time.sleep(1)

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "id",
                "nome",
                "tipo",
                "paroquia_id_mae",
                "cidade",
                "endereco",
                "telefone",
                "whatsapp",
                "instagram",
                "facebook",
                "website",
                "email",
                "url_fonte",
                "horario_secretaria_raw",
                "missas_raw",
                "confissoes_raw",
            ],
        )
        writer.writeheader()
        writer.writerows(registros)

    print(f"CSV gerado: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

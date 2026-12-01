"""Bounded XLSX reading. No macro execution, formulas, external links or zip extraction."""

import re
import unicodedata
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from io import BytesIO
from typing import Any
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring  # type: ignore[import-untyped]
from fastapi import HTTPException
from openpyxl import Workbook, load_workbook  # type: ignore[import-untyped]

MAX_UPLOAD = 2 * 1024 * 1024
HEADERS = {
    "PARTIDAS": [
        "ID_PARTIDA",
        "DATA",
        "HORARIO",
        "DURACAO_MINUTOS",
        "TIME_VENCEDOR",
        "PATCH",
        "TEMPORADA",
        "OBSERVACOES",
        "BANS_COMPLETOS",
        "JOGO",
        "MODO",
    ],
    "JOGADORES": [
        "ID_PARTIDA",
        "STEAM_ACCOUNT_ID",
        "JOGADOR",
        "TIME",
        "HEROI",
        "K",
        "D",
        "A",
        "NETWORTH",
        "RESULTADO",
        "POSICAO",
        "GPM",
        "XPM",
        "LAST_HITS",
        "DENIES",
        "HERO_DAMAGE",
        "TOWER_DAMAGE",
        "HERO_HEALING",
    ],
    "DRAFT": ["ID_PARTIDA", "TIPO", "HEROI", "TIME", "ORDEM", "FASE"],
}
ALIASES = {
    "ID_PARTIDA": ["MATCH ID", "MATCH_ID", "ID PARTIDA"],
    "JOGADOR": ["PLAYER", "NICKNAME"],
    "TIME": ["TEAM", "SIDE"],
    "HEROI": ["HERO", "HERÓI"],
    "NETWORTH": ["NET_WORTH", "NET WORTH"],
    "K": ["KILLS"],
    "D": ["DEATHS"],
    "A": ["ASSISTS"],
    "DATA": ["DATE"],
}


def normalized(value: Any) -> str:
    return " ".join(unicodedata.normalize("NFKC", str(value)).casefold().split())


def invalid(message: str) -> HTTPException:
    return HTTPException(422, message)


def read_excel(content: bytes) -> dict[str, list[dict[str, Any]]]:
    if not content or len(content) > MAX_UPLOAD:
        raise HTTPException(413, "A planilha deve ter até 2 MiB.")
    try:
        with ZipFile(BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > 128 or sum(e.file_size for e in entries) > 20 * 1024 * 1024:
                raise invalid("Planilha excede limites de expansão ou de arquivos internos.")
            if any(
                e.flag_bits & 1
                or "vbaproject" in e.filename.casefold()
                or "externallinks/" in e.filename.casefold()
                for e in entries
            ):
                raise invalid(
                    "Planilhas criptografadas, macros e vínculos externos não são aceitos."
                )
            if "xl/workbook.xml" not in archive.namelist():
                raise invalid("Arquivo não é uma planilha XLSX válida.")
            for entry in entries:
                if entry.filename.endswith(".rels"):
                    relationships = fromstring(archive.read(entry))
                    if any(r.attrib.get("TargetMode") == "External" for r in relationships):
                        raise invalid("Remova vínculos externos e hyperlinks da planilha.")
        book = load_workbook(BytesIO(content), read_only=True, data_only=False, keep_links=False)
        result: dict[str, list[dict[str, Any]]] = {}
        try:
            if len(book.worksheets) > 3:
                raise invalid("Use três abas recomendadas ou uma única aba mapeada.")
            cells = 0
            for sheet in book.worksheets:
                sheet.reset_dimensions()
                rows: list[dict[str, Any]] = []
                headers: list[str] | None = None
                for row_number, row in enumerate(sheet.iter_rows(), start=1):
                    if row_number > 3001 or len(row) > 40:
                        raise invalid("Cada aba aceita até 3.000 linhas e 40 colunas.")
                    cells += len(row)
                    if cells > 100000:
                        raise invalid("Planilha excede 100.000 células.")
                    if any(c.data_type == "f" or getattr(c, "hyperlink", None) for c in row):
                        raise invalid("Remova fórmulas e hyperlinks antes de importar.")
                    values = [c.value for c in row]
                    if any(isinstance(v, str) and len(v) > 2000 for v in values):
                        raise invalid("Uma célula excede 2.000 caracteres.")
                    if headers is None:
                        headers = [str(v).strip() if v is not None else "" for v in values]
                        if len({normalized(h) for h in headers}) != len(headers) or any(
                            not h for h in headers
                        ):
                            raise invalid("Cabeçalhos vazios ou repetidos.")
                    elif any(v is not None for v in values):
                        if len(values) > len(headers) and any(
                            v is not None for v in values[len(headers) :]
                        ):
                            raise invalid("Linha possui dados fora dos cabeçalhos.")
                        values = (values + [None] * len(headers))[: len(headers)]
                        rows.append(dict(zip(headers, values, strict=True)))
                if headers is None:
                    raise invalid("Aba sem cabeçalho.")
                result[sheet.title] = rows
            return result
        finally:
            book.close()
    except HTTPException:
        raise
    except Exception as exc:
        # Only this untrusted file boundary translates parser errors; never return exception data.
        raise invalid("Não foi possível ler o XLSX. Verifique o formato e a integridade.") from exc


def canonical_row(row: dict[str, Any], mapping: dict[str, str]) -> dict[str, Any]:
    lookup = {normalized(k): v for k, v in row.items()}
    result: dict[str, Any] = {}
    fields = set(sum(HEADERS.values(), [])) | {"DURACAO_SEGUNDOS", "INICIO_UTC"}
    for name in fields:
        options = [mapping[name]] if name in mapping else [name, *ALIASES.get(name, [])]
        found = [lookup[normalized(option)] for option in options if normalized(option) in lookup]
        if len(found) > 1 and any(value != found[0] for value in found[1:]):
            raise invalid(f"Colunas alternativas apresentam valores conflitantes para {name}.")
        result[name] = found[0] if found else None
    return result


def integer(value: Any) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer()):
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value.strip()):
        return int(value)
    return value


def excel_records(
    sheets: dict[str, list[dict[str, Any]]], mapping: dict[str, str]
) -> list[dict[str, Any]]:
    named = {name.upper(): rows for name, rows in sheets.items()}
    single = len(named) == 1
    if not single and set(named) != set(HEADERS):
        raise invalid("Use as abas PARTIDAS, JOGADORES e DRAFT, ou uma única aba.")
    player_rows = [
        canonical_row(r, mapping)
        for r in (next(iter(named.values())) if single else named["JOGADORES"])
    ]
    metadata = [
        canonical_row(r, mapping)
        for r in (next(iter(named.values())) if single else named["PARTIDAS"])
    ]
    matches: dict[str, dict[str, Any]] = {}
    for row in metadata:
        if row["ID_PARTIDA"] is None:
            raise invalid("ID_PARTIDA é necessário para agrupar as linhas da planilha.")
        key = str(row["ID_PARTIDA"])
        start = row.get("INICIO_UTC")
        if start is None and row["DATA"] is not None and row["HORARIO"] is not None:
            day = row["DATA"]
            day = day.date() if isinstance(day, datetime) else day
            clock = row["HORARIO"]
            if isinstance(day, str):
                try:
                    day = (
                        datetime.strptime(day, "%d/%m/%Y").date()
                        if "/" in day
                        else date.fromisoformat(day)
                    )
                except ValueError:
                    raise invalid(
                        "DATA deve ser uma data Excel, AAAA-MM-DD ou DD/MM/AAAA."
                    ) from None
            if isinstance(clock, str):
                try:
                    clock = time.fromisoformat(clock)
                except ValueError:
                    raise invalid("HORARIO deve usar HH:MM ou HH:MM:SS.") from None
            if isinstance(day, date) and isinstance(clock, time):
                start = datetime.combine(day, clock).isoformat()
        duration = row.get("DURACAO_SEGUNDOS")
        if duration is None and row["DURACAO_MINUTOS"] is not None:
            try:
                seconds = Decimal(str(row["DURACAO_MINUTOS"])) * 60
                duration = (
                    int(seconds)
                    if seconds.is_finite() and seconds == seconds.to_integral_value()
                    else None
                )
            except (InvalidOperation, ValueError, OverflowError):
                duration = None
        raw = {
            "external_id": key,
            "namespace": "nqs",
            "started_at": start.isoformat() if isinstance(start, datetime) else start,
            "duration_seconds": integer(duration),
            "winner": normalized(row["TIME_VENCEDOR"]),
            "patch": str(row["PATCH"]) if row["PATCH"] is not None else None,
            "season": str(row["TEMPORADA"]) if row["TEMPORADA"] is not None else None,
            "notes": str(row["OBSERVACOES"] or ""),
            "bans_complete": row["BANS_COMPLETOS"] is True,
            "participants": [],
            "draft": None,
        }
        if row["JOGO"] is not None and normalized(row["JOGO"]) not in {"dota2", "dota 2"}:
            raise invalid("Somente Dota 2 é aceito nesta fase.")
        if row["MODO"] is not None and normalized(row["MODO"]) not in {"standard-5x5", "5x5"}:
            raise invalid("Somente o modo standard-5x5 é aceito nesta fase.")
        if row["BANS_COMPLETOS"] is not None and not isinstance(row["BANS_COMPLETOS"], bool):
            raise invalid("BANS_COMPLETOS deve ser um booleano Excel ou ficar vazio.")
        if key in matches and (
            not single
            or any(
                matches[key][k] != v for k, v in raw.items() if k not in {"participants", "draft"}
            )
        ):
            raise invalid("Metadados repetidos ou conflitantes para o mesmo ID_PARTIDA.")
        matches.setdefault(key, raw)
    columns = {
        "kills": "K",
        "deaths": "D",
        "assists": "A",
        "net_worth": "NETWORTH",
        "position": "POSICAO",
        "gpm": "GPM",
        "xpm": "XPM",
        "last_hits": "LAST_HITS",
        "denies": "DENIES",
        "hero_damage": "HERO_DAMAGE",
        "tower_damage": "TOWER_DAMAGE",
        "hero_healing": "HERO_HEALING",
    }
    for row in player_rows:
        key = str(row["ID_PARTIDA"])
        if key not in matches:
            raise invalid("Participação referencia partida ausente da aba PARTIDAS.")
        participant = {
            "player": row["JOGADOR"],
            "steam_account_id": integer(row["STEAM_ACCOUNT_ID"]),
            "hero": row["HEROI"],
            "side": normalized(row["TIME"]),
        }
        participant.update({field: integer(row[column]) for field, column in columns.items()})
        if row["RESULTADO"] is not None:
            result = normalized(row["RESULTADO"])
            win = {"vitória", "vitoria", "win", "w", "1"}
            loss = {"derrota", "loss", "l", "0"}
            if result not in win | loss or participant["side"] not in {"radiant", "dire"}:
                raise invalid("RESULTADO deve indicar vitória ou derrota para um lado conhecido.")
            expected_win = participant["side"] == matches[key]["winner"]
            if expected_win != (result in win):
                raise invalid("RESULTADO individual diverge de TIME_VENCEDOR.")
        matches[key]["participants"].append(participant)
    for original in [] if single else named["DRAFT"]:
        row = canonical_row(original, mapping)
        key = str(row["ID_PARTIDA"])
        if key not in matches:
            raise invalid("Draft referencia partida ausente.")
        if matches[key]["draft"] is None:
            matches[key]["draft"] = []
        matches[key]["draft"].append(
            {
                "type": str(row["TIPO"]).upper(),
                "hero": row["HEROI"],
                "side": normalized(row["TIME"]) if row["TIME"] is not None else None,
                "order": integer(row["ORDEM"]),
                "phase": str(row["FASE"]) if row["FASE"] is not None else None,
            }
        )
    return list(matches.values())


def template_bytes() -> bytes:
    book = Workbook()
    book.remove(book.active)
    for name, headers in HEADERS.items():
        sheet = book.create_sheet(name)
        sheet.append(headers)
        sheet.freeze_panes = "A2"
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = 22
    output = BytesIO()
    book.save(output)
    book.close()
    return output.getvalue()

"""Acesso centralizado às configurações: override no SQLite com fallback no .env."""

import os

import aiosqlite

from database import DB_PATH

SETTABLE_KEYS = (
    "LOGS_CHANNEL_ID",
    "WELCOME_CHANNEL_ID",
    "GOODBYE_CHANNEL_ID",
    "TICKET_CATEGORY_ID",
    "CHAT_CATEGORY_ID",
    "VAGAS_CHANNEL_ID",
    "PARCEIROS_CHANNEL_ID",
    "SUGESTOES_CHANNEL_ID",
    "CHANGELOG_CHANNEL_ID",
    "AUTOROLE_ID",
    "STAFF_ROLE_IDS",
    "CHAT_ROLE_IDS",
    "ROLE_TRAFEGO_ID",
    "ROLE_COPY_ID",
    "ROLE_VENDAS_ID",
    "ROLE_DESIGN_DEV_ID",
    "ROLE_AUTOMACAO_IA_ID",
    "ROLE_INICIANTE_ID",
)

LIST_KEYS = {"STAFF_ROLE_IDS", "CHAT_ROLE_IDS"}


def normalizar_valor(key: str, valor: str) -> str:
    """Valida e normaliza o valor antes de gravar. Levanta ValueError se inválido."""
    valor = valor.strip()
    if not valor:
        raise ValueError("O valor não pode ficar vazio. Use `/config reset` para remover o override.")

    if key in LIST_KEYS:
        partes = [parte.strip() for parte in valor.split(",") if parte.strip()]
        if not partes or any(not parte.isdigit() for parte in partes):
            raise ValueError("Use uma lista de IDs separados por vírgula, ex.: `123,456`.")
        return ",".join(partes)

    if not valor.isdigit():
        raise ValueError("Use apenas números (ID do Discord).")
    return valor


async def get_config(key: str, default: str = "") -> str:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT value FROM bot_config WHERE key = ?", (key,)) as cursor:
            row = await cursor.fetchone()
    return row[0] if row else os.getenv(key, default)


async def get_config_id(key: str, default: int = 0) -> int:
    raw = await get_config(key, str(default) if default else "")
    return int(raw) if raw.strip().isdigit() else default


async def get_config_ids(key: str, fallback: tuple[int, ...] = ()) -> tuple[int, ...]:
    raw = await get_config(key, "")
    ids = tuple(int(part.strip()) for part in raw.split(",") if part.strip().isdigit())
    return ids or tuple(fallback)


async def has_override(key: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT 1 FROM bot_config WHERE key = ?", (key,)) as cursor:
            return await cursor.fetchone() is not None


async def set_config(key: str, valor: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO bot_config (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, valor),
        )
        await db.commit()


async def delete_config(key: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM bot_config WHERE key = ?", (key,))
        await db.commit()

"""Transcrição de canais compartilhada entre tickets e chats privados."""

import io

import discord

from cogs.configuracao import get_config_id

HISTORY_LIMIT = 300


async def transcrever_para_logs(
    guild: discord.Guild,
    channel: discord.TextChannel,
    closer: discord.abc.User,
    titulo: str = "Ticket fechado",
) -> bool:
    """Gera a transcrição no formato dos tickets e envia o .txt para o canal de logs."""
    lines = []
    async for msg in channel.history(limit=HISTORY_LIMIT, oldest_first=True):
        timestamp = msg.created_at.strftime("%Y-%m-%d %H:%M")
        lines.append(f"[{timestamp}] {msg.author} ({msg.author.id}): {msg.content}")

    transcript = "\n".join(lines) or "Sem mensagens registradas."
    log_id = await get_config_id("LOGS_CHANNEL_ID")
    log_ch = guild.get_channel(log_id) if log_id else None
    if isinstance(log_ch, discord.TextChannel):
        file = discord.File(io.BytesIO(transcript.encode("utf-8")), filename=f"{channel.name}.txt")
        await log_ch.send(f"📁 **{titulo}:** `{channel.name}` por {closer.mention}", file=file)
        return True
    return False

import platform
import time
from collections import defaultdict

import discord
from discord import app_commands
from discord.ext import commands

from cogs.chat_privado import CHAT_ROLE_IDS, CHAT_TOPIC_PREFIX
from cogs.configuracao import (
    SETTABLE_KEYS,
    delete_config,
    get_config,
    get_config_id,
    get_config_ids,
    has_override,
    normalizar_valor,
    set_config,
)
from mensagens import UTILIDADES

COG_LABELS = {
    "BoasVindas": "Boas-vindas",
    "Cargos": "Cargos",
    "ChatPrivado": "Chat Privado",
    "Comunidade": "Comunidade",
    "Config": "Configuração",
    "Oportunidades": "Oportunidades",
    "Reputacao": "Reputação",
    "Seguranca": "Segurança",
    "Talk": "Comunicação",
    "Tickets": "Tickets",
    "Utilidades": "Utilidades",
}

ROLE_PANEL_KEYS = (
    "ROLE_TRAFEGO_ID",
    "ROLE_COPY_ID",
    "ROLE_VENDAS_ID",
    "ROLE_DESIGN_DEV_ID",
    "ROLE_AUTOMACAO_IA_ID",
    "ROLE_INICIANTE_ID",
)

KEY_CHOICES = [app_commands.Choice(name=chave, value=chave) for chave in SETTABLE_KEYS]


async def _source(env_key: str) -> str:
    return " · override" if await has_override(env_key) else ""


async def _fmt_channel(guild: discord.Guild, env_key: str) -> str:
    channel_id = await get_config_id(env_key)
    source = await _source(env_key)
    if not channel_id:
        return f"`{env_key}`: ⚪ não configurado"
    channel = guild.get_channel(channel_id)
    if channel is not None:
        mention = getattr(channel, "mention", f"#{channel.name}")
        return f"`{env_key}`: ✅ {mention} (`{channel_id}`){source}"
    return f"`{env_key}`: ⚠️ `{channel_id}` não encontrado"


async def _fmt_role(guild: discord.Guild, env_key: str) -> str:
    role_id = await get_config_id(env_key)
    source = await _source(env_key)
    if not role_id:
        return f"`{env_key}`: ⚪ não configurado"
    role = guild.get_role(role_id)
    if role:
        return f"`{env_key}`: ✅ {role.mention} (`{role_id}`){source}"
    return f"`{env_key}`: ⚠️ `{role_id}` não encontrado"


async def _fmt_roles(guild: discord.Guild, env_key: str, fallback: tuple[int, ...] = ()) -> str:
    ids = await get_config_ids(env_key, fallback)
    source = await _source(env_key)
    if not ids:
        return f"`{env_key}`: ⚪ não configurado"
    found = [guild.get_role(role_id) for role_id in ids]
    total = sum(bool(role) for role in found)
    status = "✅" if total == len(ids) else "⚠️"
    line = f"`{env_key}`: {status} {total}/{len(ids)}{source}"
    missing = [str(role_id) for role_id, role in zip(ids, found) if not role]
    if missing:
        line += f" — faltam `{', '.join(missing)}`"
    return line


async def _effective_chat_category(guild: discord.Guild) -> str:
    for env_key in ("CHAT_CATEGORY_ID", "TICKET_CATEGORY_ID"):
        category_id = await get_config_id(env_key)
        if not category_id:
            continue
        category = guild.get_channel(category_id)
        if isinstance(category, discord.CategoryChannel):
            return f"`{env_key}` → ✅ {category.mention}"
        return f"`{env_key}` → ⚠️ `{category_id}` não encontrado"
    return "⚪ não configurada (canais criados na raiz)"


def _format_uptime(seconds: int) -> str:
    days, remainder = divmod(seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, secs = divmod(remainder, 60)
    parts = [f"{value}{unit}" for value, unit in ((days, "d"), (hours, "h"), (minutes, "m")) if value]
    parts.append(f"{secs}s")
    return " ".join(parts)


class Utilidades(commands.Cog):
    """Comandos de ajuda e status do bot."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.started_at = time.monotonic()

    @app_commands.command(name="ajuda", description="Lista todos os comandos disponíveis no bot.")
    async def ajuda(self, interaction: discord.Interaction) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        seen: set[str] = set()
        sources = [self.bot.tree.get_commands()]
        if interaction.guild:
            sources.append(self.bot.tree.get_commands(guild=interaction.guild))

        for source in sources:
            for command in source:
                owner = getattr(command, "binding", None) or getattr(command, "_owner_cls", None)
                entries = [(f"/{command.name}", command.description, owner)]
                if isinstance(command, app_commands.Group):
                    entries.extend(
                        (f"/{command.name} {sub.name}", sub.description, getattr(sub, "binding", None) or owner)
                        for sub in command.commands
                    )
                for qualified_name, description, binding in entries:
                    if qualified_name in seen:
                        continue
                    seen.add(qualified_name)
                    cog_name = type(binding).__name__ if binding else UTILIDADES["categoria_padrao"]
                    cog_name = COG_LABELS.get(cog_name, cog_name)
                    text = (description or "Sem descrição").replace("\n", " ")
                    grouped[cog_name].append(f"`{qualified_name}` — {text[:90]}")

        embed = discord.Embed(
            title=UTILIDADES["ajuda_titulo"],
            description=UTILIDADES["ajuda_descricao"].format(total=len(seen)),
            color=discord.Color.blurple(),
        )
        for cog_name, lines in sorted(grouped.items()):
            embed.add_field(name=cog_name, value="\n".join(lines), inline=False)
        embed.set_footer(text=UTILIDADES["ajuda_rodape"])
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="status", description="Mostra ping, uptime e estatísticas do bot.")
    async def status(self, interaction: discord.Interaction) -> None:
        latency = self.bot.latency
        ping = f"{latency * 1000:.0f} ms" if latency and latency >= 0 else "indisponível"
        members = sum(guild.member_count or 0 for guild in self.bot.guilds)

        chats = 0
        tickets = 0
        if interaction.guild:
            for channel in interaction.guild.text_channels:
                if (channel.topic or "").startswith(CHAT_TOPIC_PREFIX):
                    chats += 1
                if channel.name.startswith("ticket-"):
                    tickets += 1

        embed = discord.Embed(title=UTILIDADES["status_titulo"], color=discord.Color.green())
        embed.add_field(name="🏓 Ping", value=ping, inline=True)
        embed.add_field(name="⏱️ Uptime", value=_format_uptime(int(time.monotonic() - self.started_at)), inline=True)
        embed.add_field(name="🌐 Servidores", value=str(len(self.bot.guilds)), inline=True)
        embed.add_field(name="👥 Membros", value=str(members), inline=True)
        embed.add_field(name="🔒 Chats ativos", value=str(chats), inline=True)
        embed.add_field(name="🎫 Tickets ativos", value=str(tickets), inline=True)
        embed.add_field(name="🧩 Cogs", value=f"{len(self.bot.cogs)} carregados", inline=True)
        embed.add_field(
            name="🐍 Versão",
            value=f"discord.py {discord.__version__} · Python {platform.python_version()}",
            inline=True,
        )
        embed.set_footer(text=UTILIDADES["status_rodape"])
        await interaction.response.send_message(embed=embed, ephemeral=True)


class Config(commands.GroupCog, name="config"):
    """Consulta e altera configurações em tempo real."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _log_alteracao(
        self, interaction: discord.Interaction, chave: str, antes: str, depois: str
    ) -> None:
        if not interaction.guild:
            return
        log_id = await get_config_id("LOGS_CHANNEL_ID")
        log_ch = interaction.guild.get_channel(log_id) if log_id else None
        if not isinstance(log_ch, discord.TextChannel):
            return
        embed = discord.Embed(title=UTILIDADES["config_log_titulo"], color=discord.Color.gold())
        embed.add_field(name="Chave", value=f"`{chave}`", inline=False)
        embed.add_field(name="Antes", value=f"`{antes or 'vazio'}`", inline=True)
        embed.add_field(name="Depois", value=f"`{depois or 'vazio'}`", inline=True)
        embed.add_field(name="Por", value=interaction.user.mention, inline=False)
        try:
            await log_ch.send(embed=embed)
        except discord.Forbidden:
            pass

    @app_commands.command(name="ver", description="Mostra os IDs configurados (sem expor o token).")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    async def ver(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None

        channels = [
            await _fmt_channel(guild, "LOGS_CHANNEL_ID"),
            await _fmt_channel(guild, "WELCOME_CHANNEL_ID"),
            await _fmt_channel(guild, "GOODBYE_CHANNEL_ID"),
            await _fmt_channel(guild, "TICKET_CATEGORY_ID"),
            await _fmt_channel(guild, "CHAT_CATEGORY_ID"),
            await _fmt_channel(guild, "VAGAS_CHANNEL_ID"),
            await _fmt_channel(guild, "PARCEIROS_CHANNEL_ID"),
            await _fmt_channel(guild, "SUGESTOES_CHANNEL_ID"),
            await _fmt_channel(guild, "CHANGELOG_CHANNEL_ID"),
        ]
        roles = [
            await _fmt_role(guild, "AUTOROLE_ID"),
            await _fmt_roles(guild, "STAFF_ROLE_IDS"),
            *[await _fmt_role(guild, key) for key in ROLE_PANEL_KEYS],
        ]
        chats = [
            f"Categoria: {await _effective_chat_category(guild)}",
            f"Cargos com acesso: {await _fmt_roles(guild, 'CHAT_ROLE_IDS', CHAT_ROLE_IDS)}",
        ]

        embed = discord.Embed(
            title=UTILIDADES["config_titulo"],
            description=UTILIDADES["config_descricao"],
            color=discord.Color.gold(),
        )
        embed.add_field(name="📺 Canais e categorias", value="\n".join(channels), inline=False)
        embed.add_field(name="🎭 Cargos", value="\n".join(roles), inline=False)
        embed.add_field(name="🔒 Chat privado", value="\n".join(chats), inline=False)
        embed.set_footer(text=f"{guild.name} · `{guild.id}`")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="set", description="Define um valor com aplicação imediata.")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        chave="Qual configuração alterar.",
        valor="Novo ID, ou lista de IDs separados por vírgula para CHAT_ROLE_IDS/STAFF_ROLE_IDS.",
    )
    @app_commands.choices(chave=KEY_CHOICES)
    async def definir(self, interaction: discord.Interaction, chave: str, valor: str) -> None:
        if chave not in SETTABLE_KEYS:
            await interaction.response.send_message("Chave inválida.", ephemeral=True)
            return
        try:
            normalizado = normalizar_valor(chave, valor)
        except ValueError as exc:
            await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
            return

        antes = await get_config(chave)
        await set_config(chave, normalizado)
        await interaction.response.send_message(
            UTILIDADES["set_ok"].format(key=chave, old=antes or "vazio", new=normalizado),
            ephemeral=True,
        )
        await self._log_alteracao(interaction, chave, antes, normalizado)

    @app_commands.command(name="reset", description="Remove o override e volta a usar o valor do .env.")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(chave="Qual configuração restaurar.")
    @app_commands.choices(chave=KEY_CHOICES)
    async def resetar(self, interaction: discord.Interaction, chave: str) -> None:
        if chave not in SETTABLE_KEYS:
            await interaction.response.send_message("Chave inválida.", ephemeral=True)
            return

        antes = await get_config(chave)
        await delete_config(chave)
        depois = await get_config(chave)
        await interaction.response.send_message(
            UTILIDADES["reset_ok"].format(key=chave, value=depois or "vazio"),
            ephemeral=True,
        )
        await self._log_alteracao(interaction, chave, antes, depois)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Utilidades(bot))
    await bot.add_cog(Config(bot))

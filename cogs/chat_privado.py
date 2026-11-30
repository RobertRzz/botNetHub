import os
import re

import discord
from discord import app_commands
from discord.ext import commands

from cogs.transcricao import transcrever_para_logs
from database import next_chat_number
from mensagens import CHAT_PRIVADO

CHAT_ROLE_IDS = (1576019077837754639, 1576020186874511501)
CHAT_TOPIC_PREFIX = "Chat privado |"


def _env_ids(env_key: str, fallback: tuple[int, ...] = ()) -> tuple[int, ...]:
    raw = os.getenv(env_key, "")
    ids = tuple(int(x.strip()) for x in raw.split(",") if x.strip().isdigit())
    return ids or fallback


def _allowed_role_ids() -> tuple[int, ...]:
    return _env_ids("CHAT_ROLE_IDS", CHAT_ROLE_IDS)


def _tem_cargo_permitido(member: discord.Member) -> bool:
    allowed = _allowed_role_ids()
    return any(role.id in allowed for role in member.roles)


async def pode_usar_chat(interaction: discord.Interaction) -> bool:
    """Libera /abrirchat para os cargos configurados (ou administradores)."""
    member = interaction.user
    if not isinstance(member, discord.Member):
        return False
    return member.guild_permissions.administrator or _tem_cargo_permitido(member)


async def pode_finalizar_chat(interaction: discord.Interaction) -> bool:
    """Libera /finalizar exclusivamente para os cargos configurados em CHAT_ROLE_IDS."""
    member = interaction.user
    return isinstance(member, discord.Member) and _tem_cargo_permitido(member)


def _get_categoria(guild: discord.Guild) -> tuple[discord.CategoryChannel | None, str | None]:
    """Usa CHAT_CATEGORY_ID e, se vazio, faz fallback para TICKET_CATEGORY_ID."""
    for env_key in ("CHAT_CATEGORY_ID", "TICKET_CATEGORY_ID"):
        category_id = int(os.getenv(env_key, "0") or 0)
        if not category_id:
            continue
        channel = guild.get_channel(category_id)
        if isinstance(channel, discord.CategoryChannel):
            return channel, None
        return None, env_key
    return None, None


class ConfirmarFinalizacaoView(discord.ui.View):
    def __init__(self, owner_id: int) -> None:
        super().__init__(timeout=180)
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                CHAT_PRIVADO["sem_permissoes_resposta"], ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Confirmar", emoji="✅", style=discord.ButtonStyle.danger)
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        channel = interaction.channel
        if not interaction.guild or not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message(CHAT_PRIVADO["fora_do_chat"], ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        transcricao_enviada = await transcrever_para_logs(
            interaction.guild,
            channel,
            interaction.user,
            titulo="Chat fechado",
        )
        mensagem = CHAT_PRIVADO["finalizado"] if transcricao_enviada else CHAT_PRIVADO["finalizado_sem_log"]
        await interaction.followup.send(mensagem, ephemeral=True)
        await channel.delete(reason=f"Chat finalizado por {interaction.user}")
        self.stop()

    @discord.ui.button(label="Cancelar", emoji="❌", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_message(CHAT_PRIVADO["cancelado"], ephemeral=True)
        self.stop()


class ChatPrivado(commands.Cog):
    """Chats privados sob demanda com transcrição compartilhada com os tickets."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="abrirchat", description="Abre um chat privado com a equipe e o membro mencionado.")
    @app_commands.describe(usuario="Membro que participará do chat privado.")
    async def abrirchat(self, interaction: discord.Interaction, usuario: discord.Member) -> None:
        if not interaction.guild:
            return
        if not await pode_usar_chat(interaction):
            await interaction.response.send_message(CHAT_PRIVADO["sem_permissao"], ephemeral=True)
            return

        category, missing_key = _get_categoria(interaction.guild)
        if missing_key:
            await interaction.response.send_message(
                CHAT_PRIVADO["categoria_nao_encontrada"].format(env_key=missing_key), ephemeral=True
            )
            return

        number = await next_chat_number()
        slug = re.sub(r"[^a-z0-9_-]", "", usuario.name.lower())[:20] or "usuario"
        allow = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True
        )
        overwrites: dict[discord.abc.Role | discord.abc.User | discord.Object, discord.PermissionOverwrite] = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            usuario: allow,
            interaction.user: allow,
        }
        for role_id in _allowed_role_ids():
            role = interaction.guild.get_role(role_id) or discord.Object(id=role_id)
            overwrites[role] = allow
        if interaction.guild.me:
            overwrites[interaction.guild.me] = allow

        chat = await interaction.guild.create_text_channel(
            name=f"chat-{slug}-{number:03d}",
            category=category,
            overwrites=overwrites,
            topic=f"{CHAT_TOPIC_PREFIX} #{number:03d} | {interaction.user} com {usuario}",
            reason=f"Chat privado aberto por {interaction.user} com {usuario}",
        )

        embed = discord.Embed(
            title=CHAT_PRIVADO["titulo"].format(number=number),
            description=CHAT_PRIVADO["descricao"].format(usuario=usuario.mention),
            color=discord.Color.blurple(),
        )
        await chat.send(embed=embed)
        await interaction.response.send_message(
            CHAT_PRIVADO["criado"].format(channel=chat.mention), ephemeral=True
        )

    @app_commands.command(name="finalizar", description="Finaliza o chat privado atual com confirmação e transcrição.")
    async def finalizar(self, interaction: discord.Interaction) -> None:
        if not interaction.guild or not isinstance(interaction.channel, discord.TextChannel):
            await interaction.response.send_message(CHAT_PRIVADO["fora_do_chat"], ephemeral=True)
            return
        if not (interaction.channel.topic or "").startswith(CHAT_TOPIC_PREFIX):
            await interaction.response.send_message(CHAT_PRIVADO["fora_do_chat"], ephemeral=True)
            return
        if not await pode_finalizar_chat(interaction):
            await interaction.response.send_message(CHAT_PRIVADO["sem_permissao_finalizar"], ephemeral=True)
            return

        embed = discord.Embed(
            title=CHAT_PRIVADO["confirmar_titulo"],
            description=CHAT_PRIVADO["confirmar_descricao"].format(channel=interaction.channel.name),
            color=discord.Color.orange(),
        )
        embed.add_field(name="Ao confirmar", value=CHAT_PRIVADO["finalizando"], inline=False)
        await interaction.response.send_message(
            embed=embed, view=ConfirmarFinalizacaoView(interaction.user.id), ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ChatPrivado(bot))

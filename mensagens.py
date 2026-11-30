"""Arquivo central de mensagens e textos do bot.
Edite os textos abaixo livremente mantendo as variáveis entre chaves (ex: {member}, {count}).
"""

BOAS_VINDAS = {
    "entrada_titulo": "👋 Entrou na NETHUB!",
    "entrada_descricao": (
        "Fala {member}, bora fazer grana?\n"
        "Agora somos **{member_count}** membros."
    ),
    "saida_titulo": "👋 Tchau!",
    "saida_descricao": "**{display_name}** (`{username}`) desistiu de ganhar dinheiro.",
}

OPORTUNIDADES = {
    "titulo_prefixo": "📢 ",
    "campo_orcamento": "💰 Orçamento / Modelo",
    "campo_autor": "👤 Publicado por",
    "confirmacao": "Oportunidade publicada em {channel}!",
    "canal_nao_encontrado": "Canal ou fórum `#{channel_name}` não encontrado.",
}

CARGOS = {
    "painel_titulo": "🎭 Escolha seus cargos",
    "painel_descricao": "Clique nos botões abaixo para adicionar ou remover seus cargos de interesse.",
    "adicionado": "✅ Cargo **{role}** adicionado!",
    "removido": "❌ Cargo **{role}** removido.",
}

TICKETS = {
    "painel_titulo": "🎫 Suporte & Validação",
    "painel_descricao": "Selecione abaixo o motivo do seu atendimento para abrir um ticket privado.",
    "fechando": "Gerando transcrição e fechando o ticket...",
}

CHAT_PRIVADO = {
    "titulo": "🔒 Chat Privado (#{number:03d})",
    "descricao": (
        "Fala {usuario}, este é um canal privado entre você e a equipe.\n"
        "Vamos entender a situação, o atendimento acontece aqui mesmo.\n"
        "Iremos `finalizar` o canal quando tudo for resolvido."
    ),
    "criado": "✅ Chat privado criado: {channel}",
    "finalizando": "Gerando transcrição e finalizando o chat...",
    "finalizado": "✅ Chat finalizado. A transcrição foi enviada para as logs.",
    "finalizado_sem_log": "✅ Chat finalizado, mas a transcrição não foi enviada: canal de logs não encontrado.",
    "confirmar_titulo": "Finalizar chat?",
    "confirmar_descricao": (
        "O chat `{channel}` será transcrito para as logs e **excluído**.\n"
        "Essa ação não pode ser desfeita."
    ),
    "cancelado": "Finalização cancelada.",
    "sem_permissao": "Você não tem permissão para usar este comando.",
    "sem_permissao_finalizar": "Somente membros autorizados podem finalizar o chat.",
    "fora_do_chat": "Este comando só pode ser usado em um chat criado por `/abrirchat`.",
    "sem_permissoes_resposta": "Somente quem executou `/finalizar` pode confirmar.",
    "categoria_nao_encontrada": "A categoria configurada (`{env_key}`) não foi encontrada.",
}

UTILIDADES = {
    "categoria_padrao": "Outros",
    "ajuda_titulo": "🤖 Comandos disponíveis",
    "ajuda_descricao": "**{total} comandos** registrados, agrupados por módulo:",
    "ajuda_rodape": "Use / no chat do Discord para ver os comandos com autocomplete.",
    "status_titulo": "📊 Status do bot",
    "status_rodape": "Uptime contado desde o carregamento do cog.",
    "config_titulo": "⚙️ Configuração atual",
    "config_descricao": (
        "Overrides ficam no banco e valem na hora; `· override` marca o que foi alterado.\n"
        "✅ configurado · ⚪ vazio · ⚠️ ID não encontrado no servidor."
    ),
    "config_log_titulo": "⚙️ Configuração alterada",
    "set_ok": "✅ `{key}` alterado: `{old}` → `{new}`.",
    "reset_ok": "✅ `{key}` restaurado para o `.env`: `{value}`.",
}

SEGURANCA = {
    "anti_convite": "{member}, não é permitido enviar convites de outros servidores aqui.",
    "anti_golpe": "🚨 **Anti-Golpe:** {member} teve mensagem removida e recebeu timeout de 10m.",
}

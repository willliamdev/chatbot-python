from flask import Flask, render_template, request, jsonify
import json, os, logging, re

# ── NLP ────────────────────────────────────────────
try:
    import spacy
    _nlp = spacy.load("pt_core_news_sm")
    _SPACY_OK = True
except Exception:
    _nlp = None
    _SPACY_OK = False

from LeIA import SentimentIntensityAnalyzer
_sia = SentimentIntensityAnalyzer()

app = Flask(__name__)

BASE     = os.path.dirname(__file__)
LOG_FILE = os.path.join(BASE, "chatbot_kpi.log")

logging.basicConfig(
    filename=LOG_FILE, level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

_kpi = {
    "consultas_pedido_total":   0,
    "consultas_pedido_sucesso": 0,
    "transbordo_total":         0,
    "recomendacoes_acertadas":  0,
    "recomendacoes_total":      0,
    "satisfeitos":              0,
    "insatisfeitos":            0,
    "total_atendimentos":       0,
}

_sessao: dict = {}

def _kpi_log(evento, detalhe=""):
    logging.info(f"{evento} | {detalhe}")

def _json(nome):
    try:
        with open(os.path.join(BASE, nome), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _lematizar(texto: str) -> list[str]:
    if _SPACY_OK:
        doc = _nlp(texto.lower())
        return [t.lemma_ for t in doc if not t.is_punct and not t.is_space]
    return re.sub(r"[^\w\s]", "", texto.lower()).split()

def analisar_sentimento(texto: str) -> str:
    score = _sia.polarity_scores(texto)["compound"]
    if score < -0.25:
        return "negativo"
    if score > 0.15:
        return "positivo"
    return "neutro"

# ── MÓDULO 1 — CONSULTA DE PEDIDOS ─────────────────
_STATUS_MSG = {
    "Em rota de entrega": "🚚 Seu pedido está em rota de entrega!",
    "Saiu para entrega":  "📦 Seu pedido saiu para entrega hoje.",
    "Entregue":           "✅ Pedido entregue com sucesso.",
    "Pedido confirmado":  "🛒 Pedido confirmado! Estamos preparando tudo.",
    "Em processamento":   "⏳ Pedido em processamento. Aguardando confirmação de pagamento.",
}

def consultar_pedido(id_pedido: str):
    _kpi["consultas_pedido_total"] += 1
    pedidos = _json("pedidos.json")
    pedido  = pedidos.get(id_pedido.upper())

    if not pedido:
        _kpi_log("CONSULTA_PEDIDO_FALHA", f"id={id_pedido}")
        return None

    _kpi["consultas_pedido_sucesso"] += 1
    status = pedido["Status"]
    _kpi_log("CONSULTA_PEDIDO_SUCESSO", f"id={id_pedido} | status={status}")
    return {
        "mensagem": _STATUS_MSG.get(status, f"📋 Status: {status}"),
        "detalhes": [
            f"🔖 ID: {pedido['ID_Pedido']}",
            f"📍 Localização: {pedido['Localizacao']}",
            f"🗓️ Atualizado em: {pedido['Data_Atualizacao']}",
        ]
    }

# ── MÓDULO 2 — RECOMENDAÇÕES ───────────────────────
def recomendar(user_id: str):
    usuarios = _json("usuarios.json")
    ofertas  = _json("ofertas.json")
    usuario  = usuarios.get(user_id)

    if not usuario or not usuario.get("historico_categorias"):
        return None

    ultima = usuario["historico_categorias"][-1].lower()
    oferta = ofertas.get(ultima)
    _kpi["recomendacoes_total"] += 1

    if not oferta:
        return None

    _kpi["recomendacoes_acertadas"] += 1
    _kpi_log("RECOMENDACAO", f"user={user_id} | categoria={ultima}")
    return {
        "categoria": ultima,
        "produto":   oferta["produto_destaque"],
        "desconto":  oferta["desconto"],
        "cupom":     oferta["cupom"],
    }

_INT_PEDIDO = {
    "pedido","rastrear","rastreio","status","entrega","consultar",
    "acompanhar","localizar","track","entregar","enviar","envio",
}
_INT_RECOMENDACAO = {
    "recomendar","recomendação","recomendacoes","recomendações","sugestão","sugerir","comprar","produto","ver",
    "oferta","cupom","desconto","indicar","promoção","promover",
}
_INT_SUPORTE = {
    "atendente","humano","suporte","ajuda","problema","reclamar",
    "reclamação","transferir","gerente","cancelar","estorno","reembolso",
}
_INT_DESPEDIDA = {"tchau","logo","mais","encerrar","obrigado","obrigada","valeu","bye"}
_INT_SAUDACAO  = {"oi","olá","ola","hey","hello","dia","tarde","noite","bom","boa"}

def _extrair_id_pedido(texto: str) -> str | None:
    m = re.search(r'\b(ped[-_]?\d+|\d{3,})\b', texto, re.IGNORECASE)
    if not m:
        return None
    raw = m.group(0).replace("-","").replace("_","").upper()
    return raw if raw.startswith("PED") else "PED" + raw

def identificar_intencao(texto: str) -> tuple[str, str | None]:
    lemas  = set(_lematizar(texto))
    id_ped = _extrair_id_pedido(texto)

    if lemas & _INT_DESPEDIDA:
        return "despedida", None
    if lemas & _INT_SUPORTE:
        return "suporte", None
    if lemas & _INT_PEDIDO or id_ped:
        return "pedido", id_ped
    if lemas & _INT_RECOMENDACAO:
        return "recomendacao", None
    if lemas & _INT_SAUDACAO:
        return "saudacao", None
    return "desconhecido", None

_RESP_SAUDACAO = (
    "Olá! 👋 Fico feliz em te atender.\n\n"
    "Posso te ajudar com:\n"
    "• 📦 Consulta de pedidos\n"
    "• 🛍️ Recomendações personalizadas\n"
    "• 🙋 Suporte ao cliente\n\n"
    "O que você precisa hoje?"
)

_RESP_NAO_ENTENDEU = (
    "Não entendi bem. Posso te ajudar com:\n"
    "• 📦 **pedido** — rastrear seu pedido\n"
    "• 🛍️ **recomendações** — ofertas para você\n"
    "• 🙋 **suporte** — falar com atendente"
)

def _resposta_transbordo(motivo: str = "") -> dict:
    _kpi["transbordo_total"] += 1
    _kpi_log("TRANSBORDO", motivo)
    return {
        "tipo":    "transbordo",
        "conteudo": (
            "😔 Percebi que você está insatisfeito e lamentamos muito isso.\n\n"
            "Estou acionando o protocolo de atendimento prioritário. "
            "Um de nossos especialistas entrará em contato em instantes.\n\n"
            "🔔 **Atendimento prioritário ativado.**"
        ),
    }

def _encerrar_com_feedback(session_id: str, conteudo_principal: dict) -> dict:
    # Preserva dados antigos se existirem na sessão (como o user_id)
    if session_id not in _sessao:
        _sessao[session_id] = {}
    _sessao[session_id]["aguardando"] = "feedback"
    _kpi["total_atendimentos"] += 1
    return {**conteudo_principal, "pedir_feedback": True}

def processar(session_id: str, texto: str) -> dict:
    if session_id not in _sessao:
        _sessao[session_id] = {}

    estado  = _sessao[session_id]
    user_id = estado.get("user_id")

    # ── Estado: aguardando feedback ("Ajudou?") ──────
    if estado.get("aguardando") == "feedback":
        resp_lower = texto.lower().strip()
        sim = any(p in resp_lower for p in ["sim","s","yes","ajudou","ótimo","obrigado","obrigada","valeu","perfeito"])
        nao = any(p in resp_lower for p in ["não","nao","n","no","não ajudou","ainda","continua"])

        # Reseta o estado de aguardar, mas mantém o usuário logado
        estado["aguardando"] = None

        if sim:
            _kpi["satisfeitos"] += 1
            _kpi_log("FEEDBACK_POSITIVO", f"session={session_id}")
            return {"tipo": "texto", "conteudo": "Ótimo! 😊 Fico feliz em ter ajudado. Até logo!"}
        if nao:
            _kpi["insatisfeitos"] += 1
            _kpi_log("FEEDBACK_NEGATIVO", f"session={session_id}")
            return _resposta_transbordo(f"feedback_negativo | session={session_id}")
        return {"tipo": "texto", "conteudo": "Tudo bem! Se precisar de mais alguma coisa, é só chamar. 👋"}

    # ── Estado: aguardando ID de pedido ──────────────
    if estado.get("aguardando") == "id_pedido":
        id_ped = _extrair_id_pedido(texto)
        if id_ped:
            resultado = consultar_pedido(id_ped)
            estado["aguardando"] = None
            if resultado:
                return _encerrar_com_feedback(session_id, {"tipo": "pedido", "conteudo": resultado})
            estado["aguardando"] = "retry_pedido"
            return {
                "tipo":    "texto",
                "conteudo": f"❌ Não encontrei o pedido **{id_ped}**.\n\nDeseja tentar com outro número?",
                "pedir_retry": True,
            }
        return {"tipo": "texto", "conteudo": "Por favor, informe o número do pedido (Ex: PED001 ou somente 001)."}

    # ── Estado: retry de pedido não encontrado ───────
    if estado.get("aguardando") == "retry_pedido":
        resp_lower = texto.lower().strip()
        sim = any(p in resp_lower for p in ["sim","s","yes","quero","tentar","outro"])
        estado["aguardando"] = None
        if sim:
            estado["aguardando"] = "id_pedido"
            return {"tipo": "texto", "conteudo": "Claro! Me informe o número do pedido. 📦\n\n(Ex: PED001 ou somente 001)"}
        return {"tipo": "texto", "conteudo": "Tudo bem! Se precisar de mais alguma coisa, é só chamar. 👋"}

    # ── Estado: aguardando user_id para recomendação ─
    if estado.get("aguardando") == "user_id":
        u_id = texto.strip().lower().replace(" ", "_")
        resultado = recomendar(u_id)
        estado["aguardando"] = None
        if resultado:
            # Vincula esse ID ao contexto atual se o admin digitou manualmente
            estado["user_id"] = u_id
            return _encerrar_com_feedback(session_id, {"tipo": "recomendacao", "conteudo": resultado})
        return {"tipo": "texto", "conteudo": f"🔍 Não encontrei histórico para **{u_id}**. Verifique o ID."}

    # ── Identificação de intenção + sentimento ────────
    intencao, id_ped = identificar_intencao(texto)
    sentimento       = analisar_sentimento(texto)

    if intencao == "suporte":
        if sentimento == "negativo":
            estado["aguardando"] = None
            return _resposta_transbordo(f"reclamacao_negativa | msg='{texto[:60]}'")
        _kpi["transbordo_total"] += 1
        _kpi_log("TRANSBORDO_SOLICITADO", f"msg='{texto[:60]}'")
        estado["aguardando"] = None
        return {
            "tipo":    "transbordo",
            "conteudo": (
                "Entendo sua situação e queremos resolver isso para você. 🙏\n\n"
                "Vou te conectar com um de nossos atendentes agora.\n"
                "🔔 **Atendimento em andamento.**"
            ),
        }

    if sentimento == "negativo":
        estado["aguardando"] = None
        return _resposta_transbordo(f"sentimento_negativo | intencao={intencao} | msg='{texto[:60]}'")

    if intencao == "saudacao":
        return {"tipo": "texto", "conteudo": _RESP_SAUDACAO}

    if intencao == "pedido":
        if id_ped:
            resultado = consultar_pedido(id_ped)
            if resultado:
                return _encerrar_com_feedback(session_id, {"tipo": "pedido", "conteudo": resultado})
            estado["aguardando"] = "retry_pedido"
            return {
                "tipo":      "texto",
                "conteudo":  f"❌ Não encontrei o pedido **{id_ped}**.\n\nDeseja tentar com outro número?",
                "pedir_retry": True,
            }
        estado["aguardando"] = "id_pedido"
        return {"tipo": "texto", "conteudo": "Claro! Me informe o número do seu pedido. 📦\n\n(Ex: PED001 ou somente 001)"}

    if intencao == "recomendacao":
        # FLUXO DO TOTEM: Se o usuário já está pré-definido fora do bot, processa direto!
        if user_id:
            resultado = recomendar(user_id)
            if resultado:
                return _encerrar_com_feedback(session_id, {"tipo": "recomendacao", "conteudo": resultado})
            return {"tipo": "texto", "conteudo": f"🔍 Não encontrei ofertas ou histórico cadastrados para seu usuário (**{user_id}**)."}

        # Fallback caso não haja nenhum usuário ativo selecionado no painel exterior
        estado["aguardando"] = "user_id"
        return {"tipo": "texto", "conteudo": "Com prazer! 🛍️ Me informe seu ID de usuário para personalizar as recomendações.\n\n(Ex: user_001)"}

    if intencao == "despedida":
        estado["aguardando"] = None
        return {"tipo": "texto", "conteudo": "Foi um prazer te atender! 👋 Volte sempre que precisar."}

    return {"tipo": "texto", "conteudo": _RESP_NAO_ENTENDEU}


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    data       = request.get_json()
    texto      = data.get("mensagem", "").strip()
    session_id = data.get("session_id", "default")
    user_id    = data.get("user_id")

    if session_id not in _sessao:
        _sessao[session_id] = {}

    if user_id:
        _sessao[session_id]["user_id"] = user_id

    if not texto:
        return jsonify({"tipo": "texto", "conteudo": "Por favor, digite uma mensagem."})
    return jsonify(processar(session_id, texto))

@app.route("/kpis")
def kpis():
    total   = _kpi["consultas_pedido_total"]
    sucesso = _kpi["consultas_pedido_sucesso"]
    rt      = _kpi["recomendacoes_total"]
    ra      = _kpi["recomendacoes_acertadas"]
    fat     = _kpi["total_atendimentos"]
    return jsonify({
        "taxa_resolucao":        f"{sucesso/total*100:.1f}%"   if total else "N/A",
        "consultas":             {"total": total, "sucesso": sucesso},
        "transbordo":            _kpi["transbordo_total"],
        "acuracia_recomendacao": f"{ra/rt*100:.1f}%"           if rt   else "N/A",
        "recomendacoes":         {"total": rt, "acertadas": ra},
        "satisfacao":            f"{_kpi['satisfeitos']/fat*100:.1f}%" if fat else "N/A",
        "atendimentos":          fat,
        "nlp_engine":            "spaCy pt_core_news_sm + LeIA" if _SPACY_OK else "LeIA (fallback léxico)",
    })

@app.route("/usuarios")
def listar_usuarios():
    usuarios = _json("usuarios.json")
    return jsonify([
        {
            "id":         uid,
            "nome":       u.get("nome", uid),
            "categorias": u.get("historico_categorias", []),
        }
        for uid, u in usuarios.items()
    ])

if __name__ == "__main__":
    port = 5000
    print(f" * Acesse: http://localhost:{port}")
    app.run(debug=True, port=port)

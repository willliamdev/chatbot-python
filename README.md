# NovaTech Chatbot

Chatbot de e-commerce desenvolvido para a disciplina **Desenvolvimento de ChatBot**.  
Stack: Python + Flask + spaCy + LeIA.

---

## Funcionalidades

- **Consulta de pedidos** — rastreamento por ID com status e localização
- **Recomendações personalizadas** — cupons baseados no histórico de categorias do usuário
- **Análise de sentimento** — LeIA detecta insatisfação e aciona transbordo automaticamente
- **Identificação de intenção** — spaCy lematiza o texto para reconhecer variações morfológicas
- **KPIs em tempo real** — taxa de resolução, transbordos e acurácia de recomendações no painel admin

---

## Requisitos

| Dependência | Versão |
|---|---|
| Python | 3.12.x |
| Flask | 3.1.3 |
| spaCy | 3.8.14 |
| leia-br | 0.0.1 |

---

## Instalação

### 1. Clone o repositório

```bash
git clone <url-do-repositorio>
cd chatbotflask
```

### 2. Crie e ative o ambiente virtual

```bash
# criar
python -m venv .venv

# ativar — macOS/Linux
source .venv/bin/activate

# ativar — Windows
.venv\Scripts\activate
```

> Se você usa **mise**, fixe a versão do Python antes:
> ```bash
> mise use python@3.12
> ```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Baixe o modelo de linguagem em português

```bash
python -m spacy download pt_core_news_sm
```

> O modelo `pt_core_news_sm` (~12MB) é necessário para lematização.  
> Sem ele o chatbot funciona em modo fallback léxico, com menor precisão.

---

## Executar

```bash
python app.py
```

O terminal vai exibir:

```
────────────────────────────────────────
  NovaTech Chatbot
  http://localhost:5000
────────────────────────────────────────
```

Acesse **http://localhost:5000** no navegador.

---

## Estrutura do projeto

```
chatbotflask/
├── app.py               # aplicação Flask + lógica do chatbot
├── requirements.txt     # dependências Python
├── pedidos.json         # base de dados de pedidos
├── usuarios.json        # histórico de categorias por usuário
├── ofertas.json         # cupons e descontos por categoria
├── chatbot_kpi.log      # log gerado em runtime (ignorado pelo git)
├── templates/
│   └── index.html       # interface web
└── .venv/               # ambiente virtual (ignorado pelo git)
```

---

## Módulos

### Identificação de intenção
Usa lemas do spaCy para reconhecer variações morfológicas.  
Exemplo: `"atrasou"`, `"atrasando"`, `"atraso"` → lema `"atrasar"` → intenção `suporte`.

Intenções reconhecidas: `pedido`, `recomendacao`, `suporte`, `saudacao`, `despedida`.

### Análise de sentimento (LeIA)
Modelo VADER adaptado para português.  
Threshold: `compound < -0.25` → negativo → transbordo automático.

### Motor de resposta
Fluxo alinhado ao fluxograma da documentação:
1. Identifica intenção e sentimento simultaneamente
2. Reclamação com sentimento negativo → transbordo imediato
3. Reclamação com sentimento neutro/positivo → tentativa de resolução empática
4. Pedido não encontrado → pergunta se deseja tentar novamente
5. Toda interação encerra com "Ajudou?" → alimenta KPI de satisfação

### KPIs
Disponíveis em `GET /kpis` e no painel admin da interface:

| KPI | Descrição |
|---|---|
| `taxa_resolucao` | % de pedidos resolvidos automaticamente |
| `transbordo` | total de transferências para humano |
| `acuracia_rec` | % de recomendações na categoria correta |
| `satisfacao` | % de feedbacks positivos |

---

## .gitignore recomendado

```gitignore
.venv/
__pycache__/
*.pyc
*.log
.mise.toml
```

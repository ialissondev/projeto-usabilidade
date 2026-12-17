# Sistema Inteligente de Avaliação de Usabilidade de Interfaces Web (IHM)

Aplicação web acadêmica para avaliação heurística e análise visual de interfaces web a partir de capturas de tela (**PNG, JPG e JPEG**), utilizando modelos de Inteligência Artificial multimodais (visão computacional) e fundamentação teórica em **Interação Homem-Máquina (IHM)**.

---

## 1. Fundamentação Teórica e Pilares da Análise

Cada avaliação produz um relatório técnico estruturado em três pilares teóricos:

1. **As 10 Heurísticas de Usabilidade de Jakob Nielsen**: avaliação sistemática com evidências visuais, classificação de situação (`adequado`, `problema identificado` ou `não foi possível avaliar`), gravidade e sugestões de melhoria.
2. **Psicologia das Cores e Acessibilidade Visual**: análise contextual de harmonia, contraste, legibilidade, destaque de botões/CTAs, coerência funcional, percepção de cores e consistência da identidade visual à luz da **WCAG 2.2**.
3. **Ergonomia Física e Cognitiva**:
   - *Ergonomia Física*: tamanho aparente de alvos clicáveis, espaçamento entre controles, identificabilidade (*affordance*), posicionamento, adequação para toque/dispositivos móveis e organização de formulários (explicitando a impossibilidade de avaliar postura corporal e esforço muscular apenas por imagens estáticas).
   - *Ergonomia Cognitiva*: carga informacional, hierarquia visual, clareza de textos e rótulos, organização de menus, memorização e complexidade de navegação.

### Referências Principais Adotadas
- NIELSEN, Jakob. *Usability Engineering*. Academic Press, 1993.
- NIELSEN, Jakob. *10 Usability Heuristics for User Interface Design*. Nielsen Norman Group.
- ISO 9241-11:2018. *Ergonomics of human-system interaction — Usability: Definitions and concepts*.
- ISO 9241-210:2019. *Ergonomics of human-system interaction — Human-centred design for interactive systems*.
- W3C. *Web Content Accessibility Guidelines (WCAG) 2.2*.

---

## 2. Arquitetura do Projeto

O sistema mantém separação explícita entre interface web, processamento/validação de imagens, integração com IA multimodal, regras de avaliação e geração de relatórios em PDF:

```text
avaliador-usabilidade-web/
├── .env.example                 # Modelo de variáveis de ambiente do backend
├── requirements.txt             # Dependências Python
├── run.py                       # Ponto de entrada do servidor Uvicorn/FastAPI
├── backend/
│   └── app/
│       ├── config.py            # Leitura segura de variáveis de ambiente
│       ├── main.py              # Aplicação FastAPI e entrega do frontend
│       ├── api/routes.py        # Endpoints REST (/api/health, /api/evaluate, /pdf)
│       ├── models/schemas.py    # Modelos Pydantic e catálogo das 10 heurísticas
│       └── services/
│           ├── image_processor.py # Validação PNG/JPG/JPEG, dimensões e paleta real
│           ├── ai_providers.py    # Adaptadores multimodais (Gemini, OpenAI, Anthropic)
│           ├── evaluator.py       # Regras acadêmicas, prompt IHM e normalização
│           ├── pdf_generator.py   # Geração do relatório técnico em PDF (ReportLab)
│           └── storage.py         # Persistência local de relatórios em JSON
├── frontend/
│   ├── index.html               # Interface web SPA
│   ├── css/styles.css           # Identidade visual e design responsivo
│   └── js/
│       ├── api.js               # Cliente HTTP para a API do backend
│       ├── charts.js            # Gráficos SVG de gravidade, heurísticas e categorias
│       ├── reportRenderer.js    # Renderização das seções 5.1 a 5.8 e filtros
│       └── app.js               # Upload, galeria, progresso e ações do usuário
└── tests/                       # Testes automatizados com Pytest
```

---

## 3. Seleção do Provedor de IA Multimodal e Segurança

O backend oferece suporte nativo a três APIs multimodais compatíveis com visão computacional:

- **Google Gemini (`AI_PROVIDER=gemini`, padrão recomendado)**: utiliza `gemini-2.5-flash` via API oficial `generativelanguage.googleapis.com` com suporte multimodal nativo para múltiplas imagens e resposta JSON estruturada (`responseMimeType: application/json`).
- **OpenAI (`AI_PROVIDER=openai`)**: compatível com modelos Vision como `gpt-4o`.
- **Anthropic (`AI_PROVIDER=anthropic`)**: compatível com modelos Claude Vision como `claude-sonnet-4-20250514`.

> **Segurança das chaves de API:** todas as chaves (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) são lidas exclusivamente no backend via variáveis de ambiente (`.env`) e **nunca são enviadas ou expostas no frontend**.

---

## 4. Instalação e Execução

### Pré-requisitos
- Python **3.11+** (testado em Python 3.13)
- Chave de API válida de um dos provedores multimodais suportados (`Gemini`, `OpenAI` ou `Anthropic`).

### Passos de configuração

1. Crie e ative um ambiente virtual Python:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

3. Crie o arquivo `.env` a partir do modelo `.env.example` e configure sua chave de API:
   ```bash
   cp .env.example .env
   ```
   Edite `.env` e preencha, por exemplo:
   ```env
   AI_PROVIDER=gemini
   GEMINI_API_KEY=sua_chave_aqui
   GEMINI_MODEL=gemini-2.5-flash
   ```

4. Inicie o servidor:
   ```bash
   python run.py
   ```

5. Acesse a aplicação no navegador:
   ```text
   http://127.0.0.1:8000
   ```

---

## 5. Testes Automatizados

Para executar a suíte de testes unitários e de integração da API:

```bash
.venv/bin/pytest -v
```

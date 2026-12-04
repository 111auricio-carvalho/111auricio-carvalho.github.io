# Portfólio — Maurício Moura de Carvalho

Portfólio e caderno de notas feitos em **Django**. O público vê um site estático no
**GitHub Pages**; eu edito num painel com login (o mesmo Django, no PythonAnywhere).

Os repositórios dos projetos continuam **privados**. O site mostra só o que foi escrito
para ele e metadados lidos da API do GitHub (visibilidade, linguagens, última
atualização). Nenhum código dos projetos é copiado para cá.

## Como funciona

```
Editor (PythonAnywhere, só eu)                 GitHub
  /admin: projetos, notas, imagens ──"Publicar o site"──► Actions
                         ▲                                   │
                         └──── baixa conteúdo publicado ─────┤ (token)
                                                             ▼
                              content/ + media/ ► testes ► django-distill ► Pages
```

- Rascunhos e projetos ocultos nunca saem do editor; só vai o que está publicado
  e as imagens que esse conteúdo usa.
- Cada publicação grava um backup em `content/portfolio.json` e `media/` neste repositório.
- Se o editor sair do ar, o site continua como estava.

Instalação do editor: [deploy/PYTHONANYWHERE.md](deploy/PYTHONANYWHERE.md).

## Rodar no computador

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py loaddata content/portfolio.json
.\.venv\Scripts\python manage.py createsuperuser
.\.venv\Scripts\python manage.py runserver        # http://127.0.0.1:8000/admin
```

| Comando | O que faz |
|---|---|
| `manage.py sync_github` | Atualiza metadados dos repos cadastrados (`GITHUB_READ_TOKEN` ou `gh auth token`) |
| `manage.py sync_github --add NOME` | Cadastra outro repo para ligar a um projeto |
| `manage.py export_content` | Salva o conteúdo publicado em `content/portfolio.json` |
| `manage.py build_site` | Gera o site estático em `_site/` (igual ao CI) |
| `manage.py test portfolio` | Testes (repos privados sem link, rascunhos fora da exportação, token do export) |

Sem o editor online, dá para publicar pelo computador: edite em `/admin`,
rode `export_content` e faça `git push`.

## Imagens

Envie pelo admin (capa, galeria do projeto, imagens dentro do texto). Fotos grandes
são reduzidas para no máximo 2000 px. Confira se não mostram nada sigiloso
(IPs internos, telas de sistemas, documentos).

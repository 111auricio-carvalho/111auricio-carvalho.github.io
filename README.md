# Portfólio — Maurício Moura de Carvalho

Portfólio pessoal feito em **Django**, publicado como site estático no **GitHub Pages**.

Os repositórios dos projetos continuam **privados**. O site mostra só o que foi escrito
para ele (descrição, destaques, tecnologias) e metadados lidos da API do GitHub
(visibilidade, proporção de linguagens, data da última atualização). Nenhum código
dos projetos é copiado para cá.

## Como funciona

```
admin Django ──► db.sqlite3 ──export_content──► content/portfolio.json ──(git push)──►
GitHub Actions: loaddata ► django-distill ► _site/ ► GitHub Pages
```

- `content/portfolio.json` é a fonte do conteúdo publicado (versionado).
- `db.sqlite3` é só a sua cópia local de edição (não versionado).
- Repositórios privados que não estão ligados a um projeto publicado não são exportados.

## Uso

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
| `manage.py sync_github` | Atualiza os metadados dos repos já cadastrados (usa `gh auth token` ou `GITHUB_TOKEN`) |
| `manage.py sync_github --add NOME` | Cadastra outro repo para ligar a um projeto |
| `manage.py export_content` | Salva o banco em `content/portfolio.json` |
| `manage.py build_site` | Gera o site estático em `_site/` (igual ao CI) |
| `manage.py test portfolio` | Testes (inclui: repos privados nunca recebem link) |

### Publicar uma alteração

1. Edite no `/admin` (projetos, perfil, linha do tempo).
2. `python manage.py sync_github` (opcional, atualiza linguagens/datas).
3. `python manage.py export_content`
4. `git commit -am "Atualiza conteúdo" && git push` — o Actions publica sozinho.

### Imagens

Coloque fotos e capturas em `static/img/...` e preencha no admin:
**capa** (`img/projetos/simac.jpg`), **galeria** (`img/projetos/simac-1.jpg | legenda`, uma por linha)
e **foto** do perfil. Confira se as imagens não mostram nada sigiloso.

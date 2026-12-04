# Editor no PythonAnywhere

O editor é o mesmo projeto Django rodando com `EDITOR_MODE=1`: todas as páginas
pedem login, e só você tem usuário. O site público continua no GitHub Pages e
não depende do editor. Se o editor sair do ar, o site fica como estava.

Conta gratuita: `https://SEU_USUARIO.pythonanywhere.com`. Ela precisa ser
renovada a cada 3 meses (um botão no painel "Web"); o PythonAnywhere avisa por e-mail.

---

## 1. Três segredos

Gere e guarde num gerenciador de senhas. Nenhum deles vai para o repositório.

| Nome | O que é | Como criar |
|---|---|---|
| `EXPORT_TOKEN` | Senha que o GitHub Actions usa para baixar o conteúdo publicado | `python -c "import secrets; print(secrets.token_urlsafe(40))"` |
| `GITHUB_PUBLISH_TOKEN` | Deixa o botão "Publicar o site" acionar o Actions | GitHub → Settings → Developer settings → Fine-grained tokens. **Repository access:** só `111auricio-carvalho.github.io`. **Permissions:** Contents: Read and write. Mais nada. |
| `GITHUB_READ_TOKEN` | Lê linguagens e datas dos repositórios (inclusive privados) | Fine-grained token. **Repository access:** All repositories. **Permissions:** Metadata: Read-only. Mais nada (sem Contents: o código nunca é lido). |

Dê validade de um ano aos dois tokens e anote quando renovar.

## 2. Segredos do GitHub Actions

No seu computador, dentro da pasta do projeto:

```powershell
gh secret set EDITOR_URL --body "https://SEU_USUARIO.pythonanywhere.com"
gh secret set EXPORT_TOKEN          # cole o valor quando pedir
```

## 3. Instalar no PythonAnywhere

Painel → **Consoles → Bash**:

```bash
git clone https://github.com/111auricio-carvalho/111auricio-carvalho.github.io.git portfolio
cd portfolio
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
nano .env
```

Conteúdo do `.env` (troque os valores):

```
EDITOR_MODE=1
DJANGO_SECRET_KEY=<python -c "import secrets; print(secrets.token_urlsafe(50))">
ALLOWED_HOSTS=SEU_USUARIO.pythonanywhere.com
EXPORT_TOKEN=<o mesmo do passo 1>
GITHUB_PUBLISH_TOKEN=<token de publicar>
GITHUB_READ_TOKEN=<token de leitura>
```

```bash
chmod 600 .env
python manage.py migrate
python manage.py loaddata content/portfolio.json   # conteúdo que já está no ar
python manage.py collectstatic --noinput
python manage.py createsuperuser                   # senha longa, só sua
```

As imagens já publicadas vêm junto no `git clone` (pasta `media/`).

## 4. Web app

Painel → **Web → Add a new web app → Manual configuration → Python 3.13**.

- **Source code / Working directory:** `/home/SEU_USUARIO/portfolio`
- **Virtualenv:** `/home/SEU_USUARIO/portfolio/.venv`
- **WSGI configuration file** — apague tudo e deixe:

  ```python
  import sys
  path = "/home/SEU_USUARIO/portfolio"
  if path not in sys.path:
      sys.path.insert(0, path)
  import os
  os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
  from django.core.wsgi import get_wsgi_application
  application = get_wsgi_application()
  ```

- **Static files:**

  | URL | Directory |
  |---|---|
  | `/static/` | `/home/SEU_USUARIO/portfolio/staticfiles` |
  | `/media/` | `/home/SEU_USUARIO/portfolio/media` |

- **Security:** ligue *Force HTTPS*.
- **Reload**.

Abra `https://SEU_USUARIO.pythonanywhere.com/admin/` e entre.

> A pasta `/media/` do editor é servida sem login (é assim no PythonAnywhere).
> Uma imagem de rascunho só pode ser vista por quem souber o endereço exato dela,
> mas não envie nada que não possa vazar.

## 5. Uso diário

1. **Posts → Adicionar**: título, capa, texto (arraste imagens para dentro do texto),
   projetos relacionados. Deixe como *Rascunho* enquanto escreve.
2. **Ver no site** (link no topo da página do post) mostra como vai ficar,
   inclusive rascunhos, com uma faixa "Pré-visualização do editor".
3. Mude para *Publicado* e clique em **Publicar o site** (topo do admin).
   Em 1–2 minutos o GitHub Pages está atualizado; a mesma página mostra o andamento.

Projetos, perfil (foto, currículo) e linha do tempo funcionam igual.

## Atualizar o código do editor

Quando o código mudar no GitHub:

```bash
cd ~/portfolio && git pull && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate && python manage.py collectstatic --noinput
```

e **Reload** no painel Web. O `git pull` também traz os backups de conteúdo
que o Actions grava a cada publicação; o banco do editor não é alterado por eles.

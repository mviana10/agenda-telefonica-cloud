import os
import sqlite3
import hmac
from functools import wraps
from urllib.parse import urlparse
from xml.sax.saxutils import escape

from flask import Flask, g, render_template, request, redirect, url_for, Response, session
from jinja2 import DictLoader
from flask_wtf.csrf import CSRFProtect

app = Flask(__name__)


SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("A variável SECRET_KEY não foi configurada.")

app.secret_key = SECRET_KEY
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax"
)

csrf = CSRFProtect(app)

# Os templates ficam embutidos aqui (em vez de arquivos separados na pasta
# templates/) para eliminar qualquer risco de a pasta não ser incluída
# corretamente no pacote enviado ao Azure.

TEMPLATES = {
    "base.html": """<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{% block title %}Agenda Telefônica Cloud{% endblock %}</title>
<style>
  :root {
    --bg: #0f1115;
    --panel: #171a21;
    --panel-2: #1f232c;
    --border: #2a2f3a;
    --text: #e7e9ee;
    --muted: #9aa2b1;
    --accent: #5b8def;
    --accent-2: #3a6fd8;
    --danger: #e5484d;
    --radius: 10px;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
  }
  header {
    padding: 20px 28px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
  }
  header h1 {
    font-size: 18px;
    margin: 0;
    letter-spacing: 0.2px;
  }
  header .sub {
    color: var(--muted);
    font-size: 13px;
    margin-top: 2px;
  }
  nav a, nav button{
    color: var(--text);
    font-family: inherit;
    cursor: pointer;
    appearance: none;
    text-decoration: none;
    padding: 8px 14px;
    border-radius: var(--radius);
    background: var(--panel-2);
    border: 1px solid var(--border);
    font-size: 13px;
    margin-left: 8px;
    display: inline-block;
  }
  nav a.primary {
    background: var(--accent);
    border-color: var(--accent);
    color: white;
  }
  main {
    max-width: 1000px;
    margin: 0 auto;
    padding: 24px 28px 60px;
  }
  .card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
  }
  th, td {
    text-align: left;
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
  }
  th {
    color: var(--muted);
    font-weight: 600;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }
  tr:hover td { background: var(--panel-2); }
  .badge {
    display: inline-block;
    padding: 3px 8px;
    border-radius: 100px;
    background: var(--panel-2);
    border: 1px solid var(--border);
    font-size: 12px;
    color: var(--muted);
  }
  .actions a, .actions button {
    font-size: 12px;
    color: var(--accent);
    text-decoration: none;
    background: none;
    border: none;
    cursor: pointer;
    padding: 0;
    margin-right: 10px;
  }
  .actions button.danger { color: var(--danger); }
  form.filter { margin-bottom: 16px; display: flex; gap: 8px; }
  input, select {
    background: var(--panel-2);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 9px 12px;
    border-radius: var(--radius);
    font-size: 14px;
    width: 100%;
  }
  input[type="submit"], button.btn {
    background: var(--accent);
    border: 1px solid var(--accent);
    color: white;
    cursor: pointer;
    width: auto;
    font-weight: 600;
  }
  .field { margin-bottom: 14px; }
  .field label {
    display: block;
    font-size: 12px;
    color: var(--muted);
    margin-bottom: 6px;
  }
  .row { display: flex; gap: 12px; }
  .row .field { flex: 1; }
  .empty { color: var(--muted); padding: 30px 0; text-align: center; }
  .footer-note {
    margin-top: 18px;
    font-size: 12px;
    color: var(--muted);
  }
  .footer-note code {
    background: var(--panel-2);
    padding: 2px 6px;
    border-radius: 6px;
  }
</style>
</head>
<body>
<header>
  <div>
    <h1>📇 Agenda Telefônica Cloud</h1>
    <div class="sub">{{ total_label if total_label is defined else '' }}</div>
  </div>
  <nav>
    <a href="{{ url_for('index') }}">Contatos</a>
    <a href="{{ url_for('importar') }}">Importar XML</a>
    <a href="{{ url_for('novo') }}" class="primary">+ Novo contato</a>
    <form action="{{ url_for('logout') }}" method="POST" style="display:inline;">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <button type="submit">Sair</button>
</form>
  </nav>
</header>
<main>
  {% block content %}{% endblock %}
</main>
</body>
</html>
""",
    "index.html": """{% extends "base.html" %}
{% block title %}Contatos · Agenda Telefônica Cloud{% endblock %}
{% block content %}
<div class="card">
  <form class="filter" method="get">
    <input type="text" name="q" placeholder="Buscar por nome, ramal ou grupo..." value="{{ busca }}">
    <input type="submit" value="Buscar" class="btn" style="max-width:120px;">
  </form>

  {% if contatos %}
  <table>
    <thead>
      <tr>
        <th>Nome</th>
        <th>Ramal</th>
        <th>Grupo</th>
        <th></th>
      </tr>
    </thead>
    <tbody>
      {% for c in contatos %}
      <tr>
        <td>{{ c['name'] }}</td>
        <td>{{ c['telephone'] }}</td>
        <td><span class="badge">{{ c['grupo'] or '—' }}</span></td>
        <td class="actions">
          <a href="{{ url_for('editar', contato_id=c['id']) }}">Editar</a>
          <form method="post" action="{{ url_for('excluir', contato_id=c['id']) }}"
                style="display:inline"
                onsubmit="return confirm('Excluir {{ c['name'] }}?');">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
            <button type="submit" class="danger">Excluir</button>
          </form>
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
  <div class="empty">Nenhum contato cadastrado ainda.</div>
  {% endif %}

  <div class="footer-note">
    {{ total }} contato(s) no total · a agenda que os telefones consomem fica em
    <code>/phonebook.xml</code>
  </div>
</div>
{% endblock %}
""",
    "form.html": """{% extends "base.html" %}
{% block title %}{{ titulo }} · Agenda Telefônica Cloud{% endblock %}
{% block content %}
<div class="card">
  <h2 style="margin-top:0;font-size:16px;">{{ titulo }}</h2>
  <form method="post">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <div class="field">
      <label>Nome</label>
      <input type="text" name="name" required value="{{ contato['name'] if contato else '' }}">
    </div>
    <div class="row">
      <div class="field">
        <label>Ramal (Telephone)</label>
        <input type="text" name="telephone" required value="{{ contato['telephone'] if contato else '' }}">
      </div>
      <div class="field">
        <label>Móvel (opcional)</label>
        <input type="text" name="mobile" value="{{ contato['mobile'] if contato else '' }}">
      </div>
    </div>
    <div class="row">
      <div class="field">
        <label>Grupo / Setor</label>
        <input type="text" name="grupo" value="{{ contato['grupo'] if contato else '' }}">
      </div>
      <div class="field">
        <label>Ring</label>
        <input type="text" name="ring" value="{{ contato['ring'] if contato else 'Default' }}">
      </div>
    </div>
    <div class="field">
      <label>Outro (opcional)</label>
      <input type="text" name="other" value="{{ contato['other'] if contato else '' }}">
    </div>
    <input type="submit" class="btn" value="Salvar">
    <a href="{{ url_for('index') }}" style="margin-left:12px;color:var(--muted);font-size:13px;">Cancelar</a>
  </form>
</div>
{% endblock %}
""",
    "importar.html": """{% extends "base.html" %}
{% block title %}Importar XML · Agenda Telefônica Cloud{% endblock %}
{% block content %}
<div class="card">
  <h2 style="margin-top:0;font-size:16px;">Importar contatos de um XML existente</h2>
  {% if erro %}
  <p style="color:#dc2626;font-size:13px;">{{ erro }}</p>
{% endif %}
  <p style="color:var(--muted);font-size:13px;">
    Use isso uma única vez para trazer a lista de contatos que você já exportou
    do telefone (Phonebook &rarr; Advanced &rarr; Export XML) para dentro do sistema.
  </p>
  <form method="post" enctype="multipart/form-data">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <div class="field">
      <label>Arquivo XML</label>
      <input type="file" name="arquivo_xml" accept=".xml" required>
    </div>
    <input type="submit" class="btn" value="Importar">
  </form>
</div>
{% endblock %}
""",
    "importado.html": """{% extends "base.html" %}
{% block title %}Importação concluída{% endblock %}
{% block content %}
<div class="card">
  <h2 style="margin-top:0;font-size:16px;">✅ Importação concluída</h2>
  <p style="color:var(--muted);">{{ importados }} contato(s) importado(s) com sucesso.</p>
  <a href="{{ url_for('index') }}" class="btn" style="display:inline-block;text-decoration:none;padding:9px 16px;border-radius:10px;">Ver contatos</a>
</div>
{% endblock %}
""",
    "login.html": """<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Login · Agenda Telefônica Cloud</title>
<style>
  :root { --bg:#0f1115; --panel:#171a21; --panel-2:#1f232c; --border:#2a2f3a; --text:#e7e9ee; --muted:#9aa2b1; --accent:#5b8def; --danger:#e5484d; --radius:10px; }
  * { box-sizing: border-box; }
  body { margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif; background:var(--bg); color:var(--text); }
  .card { background:var(--panel); border:1px solid var(--border); border-radius:var(--radius); padding:28px; width:100%; max-width:340px; }
  h1 { font-size:16px; margin:0 0 18px; }
  .field { margin-bottom:14px; }
  .field label { display:block; font-size:12px; color:var(--muted); margin-bottom:6px; }
  input { background:var(--panel-2); border:1px solid var(--border); color:var(--text); padding:10px 12px; border-radius:var(--radius); font-size:14px; width:100%; }
  input[type="submit"] { background:var(--accent); border-color:var(--accent); color:white; cursor:pointer; font-weight:600; margin-top:6px; }
  .erro { color:var(--danger); font-size:13px; margin-bottom:14px; }
</style>
</head>
<body>
  <form class="card" method="post">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <h1>📇 Agenda Telefônica Cloud — Login</h1>
    {% if erro %}<div class="erro">{{ erro }}</div>{% endif %}
    <div class="field">
      <label>Usuário</label>
      <input type="text" name="usuario" autofocus>
    </div>
    <div class="field">
      <label>Senha</label>
      <input type="password" name="senha">
    </div>
    <input type="submit" value="Entrar">
  </form>
</body>
</html>
""",
}

app.jinja_loader = DictLoader(TEMPLATES)


DB_PATH = os.path.join(os.path.dirname(__file__), "contatos.db")

# Token obrigatório para proteger o endpoint XML.
XML_TOKEN = os.environ.get("XML_TOKEN")

if not XML_TOKEN:
    raise RuntimeError("A variável XML_TOKEN não foi configurada.")

# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS contatos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            telephone TEXT NOT NULL,
            mobile TEXT DEFAULT '',
            other TEXT DEFAULT '',
            ring TEXT DEFAULT 'Default',
            grupo TEXT DEFAULT ''
        )
        """
    )
    db.commit()
    db.close()


# ---------------------------------------------------------------------------
# Login simples (sem banco de dados — usuário/senha vêm de variáveis de ambiente)
# ---------------------------------------------------------------------------
ADMIN_USER = os.environ.get("ADMIN_USER")
ADMIN_PASS = os.environ.get("ADMIN_PASS")

if not ADMIN_USER or not ADMIN_PASS:
    raise RuntimeError("As variáveis ADMIN_USER e ADMIN_PASS devem ser configuradas.")

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logado"):
            return redirect(url_for("login", proximo=request.path))
        return view(*args, **kwargs)

    return wrapped


@app.route("/login", methods=["GET", "POST"])
def login():
    erro = None
    if request.method == "POST":
        usuario = request.form.get("usuario", "")
        senha = request.form.get("senha", "")
        if usuario == ADMIN_USER and senha == ADMIN_PASS:
            session.clear()
            session["logado"] = True
            proximo = request.args.get("proximo", "")
            destino = urlparse(proximo)
            if not proximo or destino.scheme or destino.netloc or not proximo.startswith("/") or proximo.startswith("//") or "\\" in proximo:
                proximo = url_for("index")
            return redirect(proximo)
        erro = "Usuário ou senha incorretos."
    return render_template("login.html", erro=erro)

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Rotas de tela (CRUD)
# ---------------------------------------------------------------------------
@app.route("/")
@login_required
def index():
    db = get_db()
    busca = request.args.get("q", "").strip()
    if busca:
        like = f"%{busca}%"
        contatos = db.execute(
            "SELECT * FROM contatos WHERE name LIKE ? OR telephone LIKE ? OR grupo LIKE ? "
            "ORDER BY grupo, name",
            (like, like, like),
        ).fetchall()
    else:
        contatos = db.execute("SELECT * FROM contatos ORDER BY grupo, name").fetchall()
    total = db.execute("SELECT COUNT(*) FROM contatos").fetchone()[0]
    return render_template("index.html", contatos=contatos, busca=busca, total=total)


@app.route("/novo", methods=["GET", "POST"])
@login_required
def novo():
    if request.method == "POST":
        db = get_db()
        db.execute(
            "INSERT INTO contatos (name, telephone, mobile, other, ring, grupo) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                request.form["name"].strip(),
                request.form["telephone"].strip(),
                request.form.get("mobile", "").strip(),
                request.form.get("other", "").strip(),
                request.form.get("ring", "Default").strip() or "Default",
                request.form.get("grupo", "").strip(),
            ),
        )
        db.commit()
        return redirect(url_for("index"))
    return render_template("form.html", contato=None, titulo="Novo contato")


@app.route("/editar/<int:contato_id>", methods=["GET", "POST"])
@login_required
def editar(contato_id):
    db = get_db()
    if request.method == "POST":
        db.execute(
            "UPDATE contatos SET name=?, telephone=?, mobile=?, other=?, ring=?, grupo=? "
            "WHERE id=?",
            (
                request.form["name"].strip(),
                request.form["telephone"].strip(),
                request.form.get("mobile", "").strip(),
                request.form.get("other", "").strip(),
                request.form.get("ring", "Default").strip() or "Default",
                request.form.get("grupo", "").strip(),
                contato_id,
            ),
        )
        db.commit()
        return redirect(url_for("index"))
    contato = db.execute("SELECT * FROM contatos WHERE id=?", (contato_id,)).fetchone()
    return render_template("form.html", contato=contato, titulo="Editar contato")


@app.route("/excluir/<int:contato_id>", methods=["POST"])
@login_required
def excluir(contato_id):
    db = get_db()
    db.execute("DELETE FROM contatos WHERE id=?", (contato_id,))
    db.commit()
    return redirect(url_for("index"))


@app.route("/importar", methods=["GET", "POST"])
@login_required
def importar():
    """Importa um XML já existente (ex: exportado do telefone) para o banco."""
    if request.method == "POST":
        arquivo = request.files.get("arquivo_xml")
        if not arquivo:
            return redirect(url_for("importar"))
        import xml.etree.ElementTree as ET

        try:
            tree = ET.parse(arquivo.stream)
            root = tree.getroot()
        except ET.ParseError:
            return render_template(
                "importar.html",
                erro="O arquivo XML é inválido ou está mal formatado."
            ), 400

        db = get_db()
        importados = 0
        for entry in root.findall("DirectoryEntry"):
            def campo(tag, default=""):
                el = entry.find(tag)
                return (el.text or "").strip() if el is not None and el.text else default

            name = campo("Name")
            telephone = campo("Telephone")
            if not name or not telephone:
                continue
            db.execute(
                "INSERT INTO contatos (name, telephone, mobile, other, ring, grupo) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    name,
                    telephone,
                    campo("Mobile"),
                    campo("Other"),
                    campo("Ring", "Default"),
                    campo("Group"),
                ),
            )
            importados += 1
        db.commit()
        return render_template("importado.html", importados=importados)
    return render_template("importar.html")


# ---------------------------------------------------------------------------
# Endpoint XML consumido por dispositivos compativeis
# ---------------------------------------------------------------------------
@app.route("/phonebook.xml")
def phonebook_xml():
    token_recebido = request.args.get("token", "")

    if not hmac.compare_digest(token_recebido, XML_TOKEN):
        return Response("Forbidden", status=403)

    db = get_db()
    contatos = db.execute("SELECT * FROM contatos ORDER BY grupo, name").fetchall()

    linhas = ['<?xml version="1.0" encoding="UTF-8"?>', "<PhoneBook>"]
    for c in contatos:
        linhas.append("<DirectoryEntry>")
        linhas.append(f"<Name>{escape(c['name'])}</Name>")
        linhas.append(f"<Telephone>{escape(c['telephone'])}</Telephone>")
        linhas.append(f"<Mobile>{escape(c['mobile'] or '')}</Mobile>")
        linhas.append(f"<Other>{escape(c['other'] or '')}</Other>")
        linhas.append(f"<Ring>{escape(c['ring'] or 'Default')}</Ring>")
        linhas.append(f"<Group>{escape(c['grupo'] or '')}</Group>")
        linhas.append("</DirectoryEntry>")
    linhas.append("</PhoneBook>")

    xml_final = "\n".join(linhas)
    return Response(xml_final, mimetype="text/xml")


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(
        host="0.0.0.0",
        port=port,
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true"
     )
else:
    init_db()

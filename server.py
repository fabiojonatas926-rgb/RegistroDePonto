from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user

app = Flask(__name__)
app.config['SECRET_KEY'] = 'segredo'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///banco.db'
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    senha = db.Column(db.String(150), nullable=False)
    tipo = db.Column(db.String(20), nullable=False, default="motorista")

class RegistroPonto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    acao = db.Column(db.String(10), nullable=False)
    local = db.Column(db.String(200), nullable=True)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ✅ Corrigido: inicialização do banco e admin direto no startup
with app.app_context():
    db.create_all()
    if not User.query.filter_by(email="admin@admin.com").first():
        admin = User(
            nome="Administrador",
            email="admin@admin.com",
            senha=bcrypt.generate_password_hash("admin123").decode('utf-8'),
            tipo="admin"
        )
        db.session.add(admin)
        db.session.commit()

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for("admin" if current_user.tipo=="admin" else "dashboard"))
    return render_template("index.html")

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.senha, senha):
            login_user(user)
            return redirect(url_for('dashboard' if user.tipo=="motorista" else "admin"))
        else:
            flash("Credenciais inválidas")
    return render_template("login.html")

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        senha = bcrypt.generate_password_hash(request.form['senha']).decode('utf-8')
        user = User(nome=nome, email=email, senha=senha, tipo="motorista")
        db.session.add(user)
        db.session.commit()
        flash("Cadastro realizado!")
        return redirect(url_for('login'))
    return render_template("register.html")

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template("dashboard.html", user=current_user)

@app.route('/bater_ponto', methods=['POST'])
@login_required
def bater_ponto():
    acao = request.form['acao']
    local = request.form.get('local')
    reg = RegistroPonto(user_id=current_user.id, acao=acao, local=local)
    db.session.add(reg)
    db.session.commit()
    flash(f"Ponto de {acao} registrado!")
    return redirect(url_for('dashboard'))

@app.route('/admin')
@login_required
def admin():
    if current_user.tipo != "admin":
        return redirect(url_for("dashboard"))
    motoristas = User.query.filter_by(tipo="motorista").all()
    pontos = RegistroPonto.query.all()
    return render_template("admin.html", motoristas=motoristas, pontos=pontos)

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

if __name__ == "__main__":
    app.run(debug=True)

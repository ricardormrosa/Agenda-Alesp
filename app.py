from datetime import datetime, timedelta
import calendar
import os
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
    jsonify,
)
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'alesp_secret_key_2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///alesp_espacos.db'
app.config['UPLOAD_FOLDER'] = 'uploads'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


class User(UserMixin, db.Model):
  id = db.Column(db.Integer, primary_key=True)
  username = db.Column(db.String(100), unique=True, nullable=False)
  password = db.Column(db.String(100), nullable=False)
  role = db.Column(
      db.String(50), nullable=False, default='parlamentar'
  )  # 'parlamentar', 'admin_setor'


class Space(db.Model):
  id = db.Column(db.Integer, primary_key=True)
  nome = db.Column(db.String(150), nullable=False)


class Booking(db.Model):
  id = db.Column(db.Integer, primary_key=True)
  space_id = db.Column(db.Integer, db.ForeignKey('space.id'), nullable=False)
  user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
  data = db.Column(db.String(20), nullable=False)
  hora_inicio = db.Column(db.String(10), nullable=False)
  hora_fim = db.Column(db.String(10), nullable=False)
  programacao_id = db.Column(db.String(50), nullable=True)
  nome_evento = db.Column(db.String(200), nullable=False)
  responsavel = db.Column(db.String(150), nullable=False)
  num_participantes = db.Column(db.Integer, nullable=True)
  tempo_montagem = db.Column(db.Integer, default=0)
  observacoes = db.Column(db.Text, nullable=True)
  alerta_parlamentar = db.Column(db.Boolean, default=False)
  alerta_admin = db.Column(db.Boolean, default=False)
  documento_path = db.Column(db.String(300), nullable=True)
  status = db.Column(
      db.String(50), nullable=False, default='Pré-reservado'
  )  # Pré-reservado, Reservado, Cancelado

  serv_hinos = db.Column(db.Boolean, default=False)
  serv_imprensa = db.Column(db.Boolean, default=False)
  serv_fotografia = db.Column(db.Boolean, default=False)
  serv_audio = db.Column(db.Boolean, default=False)
  serv_som = db.Column(db.Boolean, default=False)
  serv_rede_alesp = db.Column(db.Boolean, default=False)
  serv_transcricao = db.Column(db.Boolean, default=False)
  serv_cafe = db.Column(db.Boolean, default=False)

  space = db.relationship('Space', backref=db.backref('bookings', lazy=True))
  user = db.relationship('User', backref=db.backref('bookings', lazy=True))

class BookingComment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    texto = db.Column(db.Text, nullable=False)
    data_hora = db.Column(db.String(30), nullable=False)

    user = db.relationship('User', backref=db.backref('comments', lazy=True))
    booking = db.relationship('Booking', backref=db.backref('comments', lazy=True))

@login_manager.user_loader
def load_user(user_id):
  return db.session.get(User, int(user_id))


@app.route('/')
def index():
  if current_user.is_authenticated:
    return redirect(url_for('dashboard'))
  return redirect(url_for('login'))


@app.route('/setup_inicial')
def setup_inicial():
  with app.app_context():
    db.create_all()
    
    # Parlamentar padrão
    if not User.query.filter_by(username='parlamentar1').first():
      db.session.add(
          User(username='parlamentar1', password='123', role='parlamentar')
      )
      
    # Admin SGP (Plenários e Auditórios)
    if not User.query.filter_by(username='admin_sgp').first():
      db.session.add(
          User(username='admin_sgp', password='123', role='admin_sgp')
      )
      
    # Admin Comissões (Plenários e Auditórios, exceto JK)
    if not User.query.filter_by(username='admin_comissoes').first():
      db.session.add(
          User(username='admin_comissoes', password='123', role='admin_comissoes')
      )

    # Admin Presidência (Todos os espaços)
    if not User.query.filter_by(username='admin_pres').first():
      db.session.add(
          User(username='admin_pres', password='123', role='admin_pres')
      )

    # Admin Comunicação / DECOM (Todos os espaços)
    if not User.query.filter_by(username='admin_decom').first():
      db.session.add(
          User(username='admin_decom', password='123', role='admin_decom')
      )

    espacos_oficiais = [
        'Plenário JK',
        'Plenário José Bonifácio',
        'Plenário Tiradentes',
        'Plenário Dom Pedro I',
        'Auditório Teotônio Vilela',
        'Auditório Franco Montoro',
        'Auditório Paulo Kobayashi',
        'Hall Monumental',
        'Salão dos Espelhos',
        'Espaço Heróis de 32',
        'Espaço V Centenário',
    ]

    for nome_espaco in espacos_oficiais:
      if not Space.query.filter_by(nome=nome_espaco).first():
        db.session.add(Space(nome=nome_espaco))

    db.session.commit()
  return (
      '✅ Setup executado com sucesso! <a href="/login">Ir para o Login</a>'
  )


@app.route('/login', methods=['GET', 'POST'])
def login():
  if request.method == 'POST':
    username = request.form.get('username')
    password = request.form.get('password')
    user = User.query.filter_by(username=username).first()
    if user and user.password == password:
      login_user(user)
      return redirect(url_for('dashboard'))
    flash('Usuário ou senha inválidos.')
  return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
  logout_user()
  return redirect(url_for('login'))


@app.route('/uploads/<path:filename>')
@login_required
def ver_documento(filename):
  if 'uploads' in filename:
    filename = os.path.basename(filename)
  return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/detalhes/<int:booking_id>')
@login_required
def detalhes_reserva(booking_id):
  booking = db.session.get(Booking, booking_id)
  if not booking:
    flash('Reserva não encontrada.')
    return redirect(url_for('dashboard'))

  # Regra de Privacidade: Parlamentar comum não vê detalhes de pré-reservas de terceiros
  is_admin = current_user.role in ['admin_sgp', 'admin_comissoes', 'admin_pres', 'admin_decom', 'admin_deco', 'admin_setor', 'admin']
  is_owner = booking.user_id == current_user.id

  if not is_admin and not is_owner:
    flash(
        '⚠️ Detalhes restritos. Esta solicitação pertence a outro gabinete.'
    )
    return redirect(url_for('dashboard'))

  # Desliga o alerta automaticamente quando o parlamentar dono abre os detalhes
  if is_owner and booking.alerta_parlamentar:
    booking.alerta_parlamentar = False
    db.session.commit()

  return render_template('detalhes.html', booking=booking)

  # Desliga o alerta automaticamente quando o parlamentar dono abre os detalhes
  if is_owner and booking.alerta_parlamentar:
    booking.alerta_parlamentar = False
    db.session.commit()

  # Desliga o alerta do admin quando um gestor deste espaço abre os detalhes
  if is_admin and usuario_pode_gerenciar_espaco(current_user, booking.space_id) and booking.alerta_admin:
    booking.alerta_admin = False
    db.session.commit()

def gerar_lista_horarios():
  lista = []
  h, m = 8, 0
  while h < 22 or (h == 22 and m == 0):
    inicio_str = f'{h:02d}:{m:02d}'
    m += 30
    if m >= 60:
      m = 0
      h += 1
    if h > 22:
      break
    fim_str = f'{h:02d}:{m:02d}'
    lista.append(f'{inicio_str} - {fim_str}')
    h, m = map(int, fim_str.split(':'))
  return lista

def horario_para_minutos(hora_str):
    h, m = map(int, hora_str.split(':'))
    return h * 60 + m

def minutos_para_horario(minutos):
    h = minutos // 60
    m = minutos % 60
    return f"{h:02d}:{m:02d}"

def usuario_pode_gerenciar_espaco(current_user, space_id):
    # Perfis permitidos (incluindo o 'admin' clássico caso exista)
    perfis_admin = ['admin_sgp', 'admin_comissoes', 'admin_pres', 'admin_decom', 'admin_deco', 'admin_setor', 'admin']
    
    if not current_user.role or current_user.role not in perfis_admin:
        return False

    # Presidência, Comunicação e Admin master gerenciam TUDO sem restrição
    if current_user.role in ['admin_pres', 'admin_decom', 'admin_deco', 'admin_setor', 'admin']:
        return True

    # Busca o espaço no banco
    espaco = db.session.get(Space, space_id)
    if not espaco:
        return False
    
    nome_espaco = espaco.nome.lower()

    # Classificação dos espaços
    eh_plenario_ou_auditorio = 'plenário' in nome_espaco or 'auditorio' in nome_espaco or 'auditório' in nome_espaco
    eh_plenario_jk = 'jk' in nome_espaco

    # SGP: Todos os Plenários e Auditórios
    if current_user.role == 'admin_sgp':
        return eh_plenario_ou_auditorio

    # Comissões: Plenários e Auditórios, EXCETO o Plenário JK
    if current_user.role == 'admin_comissoes':
        if eh_plenario_jk:
            return False
        return eh_plenario_ou_auditorio

    return False

@app.context_processor
def utility_processor():
    return dict(usuario_pode_gerenciar_espaco=usuario_pode_gerenciar_espaco)

@app.route('/dashboard')
@login_required
def dashboard():
  data_input = request.args.get('data', datetime.today().strftime('%Y-%m-%d'))
  space_filtro = request.args.get('space_id', 'todos')
  data_selecionada = data_input

  try:
    data_obj = datetime.strptime(data_input, '%Y-%m-%d')
    data_banco = data_obj.strftime('%d/%m/%Y')
    data_formatada_br = data_obj.strftime('%d/%m/%Y')
  except:
    data_banco = data_input
    data_formatada_br = data_input

  spaces_todos = Space.query.all()

  if space_filtro != 'todos':
    spaces_exibicao = Space.query.filter_by(id=space_filtro).all()
  else:
    spaces_exibicao = spaces_todos

  bookings = Booking.query.filter_by(data=data_banco).all()

  horarios_grade = []
  h_atual = 8
  m_atual = 0

  while h_atual < 22 or (h_atual == 22 and m_atual == 0):
    inicio_str = f'{h_atual:02d}:{m_atual:02d}'
    m_atual += 30
    if m_atual >= 60:
      m_atual = 0
      h_atual += 1
    if h_atual > 22:
      break
    fim_str = f'{h_atual:02d}:{m_atual:02d}'
    slot_label = f'{inicio_str} - {fim_str}'

    status_espacos = {}
    for space in spaces_exibicao:
      status_espacos[space.id] = {
          'status': 'Livre',
          'detalhe': '',
          'booking_id': None,
      }
      for b in bookings:
        if b.space_id == space.id and b.status != 'Cancelado':
          # Calcula o início real considerando o tempo de montagem da reserva (se houver)
          montagem_min = getattr(b, 'tempo_montagem', 0) or 0
          inicio_evento_min = horario_para_minutos(b.hora_inicio)
          inicio_efetivo_min = inicio_evento_min - montagem_min
          hora_inicio_efetiva = minutos_para_horario(inicio_efetivo_min)

          # O espaço fica ocupado desde o início da montagem até o fim do evento
          if hora_inicio_efetiva <= inicio_str < b.hora_fim:
            status_espacos[space.id] = {
                'status': b.status,  # Herda exatamente o status do evento (ex: Pré-reservado)
                'detalhe': b.nome_evento,
                'booking_id': b.id,
            }
            break

    horarios_grade.append({
        'horario': slot_label,
        'inicio': inicio_str,
        'fim': fim_str,
        'status_espacos': status_espacos,
    })
    h_atual, m_atual = map(int, fim_str.split(':'))

  alertas_parlamentar = []
  if current_user.role not in ['admin_sgp', 'admin_comissoes', 'admin_pres', 'admin_decom', 'admin_deco', 'admin_setor', 'admin']:
    alertas_parlamentar = Booking.query.filter_by(user_id=current_user.id, alerta_parlamentar=True).all()

  return render_template(
      'dashboard.html',
      spaces=spaces_todos,
      spaces_exibicao=spaces_exibicao,
      data_selecionada=data_selecionada,
      space_filtro=int(space_filtro) if space_filtro != 'todos' else 'todos',
      data_formatada_br=data_formatada_br,
      horarios_grade=horarios_grade,
      alertas_parlamentar=alertas_parlamentar,
  )

def adicionar_meses(data_dt, meses):
  mes = data_dt.month - 1 + meses
  ano = data_dt.year + mes // 12
  mes = mes % 12 + 1
  dia = min(data_dt.day, calendar.monthrange(ano, mes)[1])
  return data_dt.replace(year=ano, month=mes, day=dia)


@app.route('/verificar_programacao', methods=['POST'])
@login_required
def verificar_programacao():
  dados = request.get_json() or {}
  space_id = dados.get('space_id')
  data_raw = dados.get('data')
  hora_inicio = dados.get('hora_inicio')
  hora_fim = dados.get('hora_fim')
  frequencia = dados.get('frequencia')  # 'diario', 'semanal', 'mensal', 'especifica'
  quantidade = int(dados.get('quantidade', 2))
  datas_avulsas = dados.get('datas_avulsas', [])

  if not all([space_id, hora_inicio, hora_fim, frequencia]):
    return jsonify({'erro': 'Preencha espaço e horários antes de verificar.'}), 400

  try:
    space_id = int(space_id)
  except ValueError:
    return jsonify({'erro': 'Espaço inválido.'}), 400

  # Validação de limites por tipo
  limite_max = 30 if frequencia == 'diario' else 12
  if frequencia != 'especifica':
    if not data_raw:
      return jsonify({'erro': 'Data inicial é obrigatória.'}), 400
    if quantidade < 2 or quantidade > limite_max:
      return jsonify({'erro': f'A quantidade deve ser entre 2 e {limite_max} datas para esta frequência.'}), 400

  tempo_montagem_min = int(dados.get('tempo_montagem', 0))
  inicio_original_min = horario_para_minutos(hora_inicio)
  inicio_efetivo_min = inicio_original_min - tempo_montagem_min
  hora_inicio_efetiva = minutos_para_horario(inicio_efetivo_min)

  dias_semana = [
      'Segunda-feira', 'Terça-feira', 'Quarta-feira',
      'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo'
  ]

  lista_dt_alvo = []

  if frequencia == 'especifica':
    if not datas_avulsas or len(datas_avulsas) < 1:
      return jsonify({'erro': 'Adicione pelo menos uma data específica.'}), 400
    if len(datas_avulsas) > 30:
      return jsonify({'erro': 'O limite máximo é de 30 datas específicas.'}), 400
    for d_iso in datas_avulsas:
      try:
        lista_dt_alvo.append(datetime.strptime(d_iso, '%Y-%m-%d'))
      except ValueError:
        pass
  else:
    try:
      data_base = datetime.strptime(data_raw, '%Y-%m-%d')
    except ValueError:
      return jsonify({'erro': 'Data inicial inválida.'}), 400

    for i in range(quantidade):
      if frequencia == 'diario':
        dt_atual = data_base + timedelta(days=i)
      elif frequencia == 'semanal':
        dt_atual = data_base + timedelta(weeks=i)
      elif frequencia == 'mensal':
        dt_atual = adicionar_meses(data_base, i)
      else:
        return jsonify({'erro': 'Frequência inválida.'}), 400
      lista_dt_alvo.append(dt_atual)

  resultado = []
  for dt_atual in lista_dt_alvo:
    data_br = dt_atual.strftime('%d/%m/%Y')
    data_iso = dt_atual.strftime('%Y-%m-%d')
    dia_sem = dias_semana[dt_atual.weekday()]

    conflito = Booking.query.filter(
        Booking.space_id == space_id,
        Booking.data == data_br,
        Booking.status != 'Cancelado',
        Booking.hora_inicio < hora_fim,
        Booking.hora_fim > hora_inicio_efetiva,
    ).first()

    resultado.append({
        'data_br': data_br,
        'data_iso': data_iso,
        'dia_semana': dia_sem,
        'disponivel': conflito is None,
        'motivo': conflito.nome_evento if conflito else '',
    })

  return jsonify({'datas': resultado})

@app.route('/solicitar', methods=['GET', 'POST'])
@login_required
def solicitar_reserva():
  if request.method == 'POST':
    space_id = request.form.get('space_id', type=int)
    data_raw = request.form.get('data')

    try:
      data = datetime.strptime(data_raw, '%Y-%m-%d').strftime('%d/%m/%Y')
    except:
      data = data_raw

    hora_inicio = request.form.get('hora_inicio')
    hora_fim = request.form.get('hora_fim')
    nome_evento = request.form.get('nome_evento')
    responsavel = request.form.get('responsavel')
    observacoes = request.form.get('observacoes')
    num_participantes = request.form.get('num_participantes')

    tempo_montagem_min = int(request.form.get('tempo_montagem', 0))

    # Calcula o horário efetivo de bloqueio (início do evento menos a montagem)
    inicio_original_min = horario_para_minutos(hora_inicio)
    inicio_efetivo_min = inicio_original_min - tempo_montagem_min
    hora_inicio_efetiva = minutos_para_horario(inicio_efetivo_min)

    # Verifica se veio uma lista de datas de Programação aprovadas no formulário
    datas_programacao_raw = request.form.getlist('datas_programacao[]')
    usar_programacao = (
        request.form.get('usar_programacao') == 'on'
        and len(datas_programacao_raw) > 1
    )

    if usar_programacao:
      lista_datas_br = []
      for d_iso in datas_programacao_raw:
        try:
          lista_datas_br.append(
              datetime.strptime(d_iso, '%Y-%m-%d').strftime('%d/%m/%Y')
          )
        except:
          lista_datas_br.append(d_iso)
      programacao_id = f"PROG-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    else:
      lista_datas_br = [data]
      programacao_id = None

    # Checagem final de conflito em todas as datas antes de gravar
    for data_item in lista_datas_br:
      conflito = Booking.query.filter(
          Booking.space_id == space_id,
          Booking.data == data_item,
          Booking.status != 'Cancelado',
          Booking.hora_inicio < hora_fim,
          Booking.hora_fim > hora_inicio_efetiva,
      ).first()

      if conflito:
        flash(
            f'⚠️ Conflito de Horário na data {data_item}! Já existe uma reserva'
            ' ou pré-reserva para este período neste espaço.'
        )
        spaces = Space.query.all()
        lista_horarios = gerar_lista_horarios()
        return render_template(
            'solicitar.html',
            spaces=spaces,
            space_id_selecionado=space_id,
            data_selecionada=data_raw,
            lista_horarios=lista_horarios,
        )

    documento_path = None
    if 'documento' in request.files:
      file = request.files['documento']
      if file and file.filename != '':
        filename = secure_filename(
            f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
        )
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        documento_path = filepath

    for data_item in lista_datas_br:
      nova_reserva = Booking(
          space_id=space_id,
          user_id=current_user.id,
          data=data_item,
          hora_inicio=hora_inicio,
          hora_fim=hora_fim,
          nome_evento=nome_evento,
          responsavel=responsavel,
          observacoes=observacoes,
          documento_path=documento_path,
          status='Pré-reservado',
          serv_hinos='serv_hinos' in request.form,
          serv_imprensa='serv_imprensa' in request.form,
          serv_fotografia='serv_fotografia' in request.form,
          serv_audio='serv_audio' in request.form,
          serv_som='serv_som' in request.form,
          serv_rede_alesp='serv_rede_alesp' in request.form,
          serv_transcricao='serv_transcricao' in request.form,
          serv_cafe='serv_cafe' in request.form,
          num_participantes=(
              int(num_participantes) if num_participantes else None
          ),
          tempo_montagem=tempo_montagem_min,
          programacao_id=programacao_id,
      )
      db.session.add(nova_reserva)

    db.session.commit()

    if usar_programacao:
      flash(
          f'✅ Programação com {len(lista_datas_br)} datas enviada com sucesso!'
          ' Status: Pré-reservado.'
      )
    else:
      flash('✅ Solicitação enviada com sucesso! Status: Pré-reservado.')

    return redirect(url_for('dashboard', data=data_raw))

  data_arg = request.args.get('data', datetime.today().strftime('%Y-%m-%d'))
  spaces = Space.query.all()
  lista_horarios = gerar_lista_horarios()

  return render_template(
      'solicitar.html',
      spaces=spaces,
      space_id_selecionado=request.args.get('space_id', 1, type=int),
      data_selecionada=data_arg,
      lista_horarios=lista_horarios,
  )

@app.route('/minhas_solicitacoes')
@login_required
def minhas_solicitacoes():
  bookings = (
      Booking.query.filter_by(user_id=current_user.id)
      .order_by(Booking.id.desc())
      .all()
  )

  alertas_parlamentar = []
  if current_user.role not in ['admin_sgp', 'admin_comissoes', 'admin_pres', 'admin_decom', 'admin_deco', 'admin_setor', 'admin']:
    alertas_parlamentar = Booking.query.filter_by(user_id=current_user.id, alerta_parlamentar=True).all()

  return render_template('minhas_solicitacoes.html', bookings=bookings, alertas_parlamentar=alertas_parlamentar)

@app.route('/minhas_solicitacoes/editar/<int:booking_id>', methods=['GET', 'POST'])
@login_required
def editar_solicitacao(booking_id):
  booking = db.session.get(Booking, booking_id)

  # Normaliza o perfil do usuário para evitar erro de maiúsculas/minúsculas ou espaços
  user_role = (current_user.role or '').strip().lower()
  is_admin = user_role in ['admin', 'admin_setor', 'administrador', 'admin_geral', 'admin_sgp', 'admin_comissoes', 'admin_pres', 'admin_decom', 'admin_deco'] or getattr(current_user, 'is_admin', False)

  if not booking or (booking.user_id != current_user.id and not is_admin):
    flash('Solicitação não encontrada ou acesso negado.')
    return redirect(url_for('dashboard'))

  if request.method == 'POST':
    houve_novidade = False

    # Trata novo comentário
    novo_comentario = request.form.get('nova_observacao')
    if novo_comentario and novo_comentario.strip():
      momento = datetime.now().strftime('%d/%m/%Y às %H:%M')
      comentario = BookingComment(
          booking_id=booking.id,
          user_id=current_user.id,
          texto=novo_comentario.strip(),
          data_hora=momento
      )
      db.session.add(comentario)
      houve_novidade = True

    # Trata exclusão de um documento específico pelo botão X
    doc_a_remover = request.form.get('remover_doc_especifico')
    if doc_a_remover:
      docs_atuais = [d.strip() for d in (booking.documento_path or '').split(';') if d.strip()]
      if doc_a_remover in docs_atuais:
        docs_atuais.remove(doc_a_remover)
      booking.documento_path = ';'.join(docs_atuais) if docs_atuais else None
      flash('🗑️ Documento removido com sucesso.')

    # Trata upload de novo arquivo mantendo os existentes (coexistência)
    if 'documento' in request.files:
      file = request.files['documento']
      if file and file.filename != '':
        filename = secure_filename(
            f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
        )
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        houve_novidade = True
        
        # Adiciona à lista de caminhos existentes
        if booking.documento_path:
          booking.documento_path += f';{filepath}'
        else:
          booking.documento_path = filepath

    # Ativa o alerta para o parlamentar se um administrador adicionou comentário ou arquivo
    if houve_novidade and booking.user_id != current_user.id:
      booking.alerta_parlamentar = True

    # Ativa o alerta para o admin se o próprio parlamentar adicionou comentário ou arquivo
    if houve_novidade and booking.user_id == current_user.id:
      booking.alerta_admin = True

    db.session.commit()
    flash('✅ Alterações salvas com sucesso!')
    
    if is_admin:
      return redirect(url_for('detalhes_reserva', booking_id=booking.id))
    return redirect(url_for('minhas_solicitacoes'))

  return render_template('editar_solicitacao.html', booking=booking)

@app.route('/minhas_solicitacoes/cancelar/<int:booking_id>')
@login_required
def cancelar_solicitacao(booking_id):
  booking = db.session.get(Booking, booking_id)
  if booking and booking.user_id == current_user.id:
    # 1. Atualiza o status para disparar o badge laranja no painel do administrador
    booking.status = 'Solicitação de Cancelamento'

    # 2. Adiciona o evento de cancelamento diretamente no histórico de observações (BookingComment)
    data_hora_atual = datetime.now().strftime('%d/%m/%Y às %H:%M')
    comentario_cancelamento = BookingComment(
        booking_id=booking.id,
        user_id=current_user.id,
        texto='📌 Solicitação de cancelamento enviada pelo gabinete à administração.',
        data_hora=data_hora_atual,
    )
    db.session.add(comentario_cancelamento)

    db.session.commit()
    flash('📨 Pedido de cancelamento enviado à administração.')

  return redirect(url_for('minhas_solicitacoes'))

@app.route('/admin/acao/<int:booking_id>/<string:acao>')
@login_required
def admin_acao(booking_id, acao):
  perfis_admin = ['admin_sgp', 'admin_comissoes', 'admin_pres', 'admin_decom', 'admin_deco', 'admin_setor', 'admin']
  if current_user.role not in perfis_admin:
    flash('⚠️ Acesso negado.')
    return redirect(url_for('dashboard'))

  booking = db.session.get(Booking, booking_id)
  if not booking:
    flash('Reserva não encontrada.')
    return redirect(url_for('admin_painel'))

  # Valida se o setor logado pode gerenciar o espaço deste evento
  if not usuario_pode_gerenciar_espaco(current_user, booking.space_id):
    flash('⚠️ Seu setor não possui permissão para gerenciar reservas deste espaço.')
    return redirect(url_for('admin_painel'))

  if acao == 'aprovar':
    booking.status = 'Reservado'
    flash(f'✅ Reserva do evento "{booking.nome_evento}" aprovada com sucesso!')
  elif acao == 'cancelar':
    booking.status = 'Cancelado'
    flash(f'❌ Cancelamento da reserva "{booking.nome_evento}" confirmado.')
  elif acao == 'rejeitar_cancelamento':
    booking.status = 'Pré-reservado'
    flash(f'🔄 Pedido de cancelamento rejeitado. A reserva do evento'f' "{booking.nome_evento}" continua ativa.')
  elif acao == 'retornar':
    booking.status = 'Pré-reservado'
    flash(f'🔄 A solicitação "{booking.nome_evento}" retornou para Pré-reservado.')

  db.session.commit()
  return redirect(url_for('admin_painel'))

@app.route('/admin')
@login_required
def admin_painel():
    perfis_admin = ['admin_sgp', 'admin_comissoes', 'admin_pres', 'admin_decom', 'admin_deco', 'admin_setor', 'admin']
    if current_user.role not in perfis_admin:
        flash('⚠️ Acesso restrito. Área exclusiva para administradores.')
        return redirect(url_for('dashboard'))

    # Captura os parâmetros de filtro da URL
    status_filtro = request.args.get('status', '').strip()
    espaco_filtro = request.args.get('espaco', '').strip()
    data_filtro = request.args.get('data', '').strip()

    query = Booking.query

    # Aplica os filtros se preenchidos
    if status_filtro:
        query = query.filter(Booking.status == status_filtro)
    if espaco_filtro:
        query = query.filter(Booking.space_id == int(espaco_filtro))
    if data_filtro:
        query = query.filter(Booking.data == data_filtro)

    # Executa a query ordenada pelos mais recentes
    bookings = query.order_by(Booking.id.desc()).all()
    
    # Busca todos os espaços cadastrados no banco para preencher a lista suspensa
    lista_espacos = Space.query.all()

    # As pendências filtram solicitações abertas OU com novas mensagens do parlamentar
    todas_solicitacoes = Booking.query.order_by(Booking.id.desc()).all()
    pendencias = []
    for b in todas_solicitacoes:
        if usuario_pode_gerenciar_espaco(current_user, b.space_id):
            status_lower = (b.status or '').strip().lower()
            is_pre = 'pré' in status_lower or 'pre' in status_lower
            is_solicitacao_canc = 'solicitação de cancelamento' in status_lower or 'solicitacao de cancelamento' in status_lower
            
            if is_pre or is_solicitacao_canc or getattr(b, 'alerta_admin', False):
                pendencias.append(b)
            
            # Se for pendente E o usuário puder gerenciar este espaço específico
            if (is_pre or is_solicitacao_canc) and usuario_pode_gerenciar_espaco(current_user, b.space_id):
                pendencias.append(b)

    return render_template('admin.html', bookings=bookings, pendencias=pendencias, lista_espacos=lista_espacos)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
import os
import smtplib
from email.message import EmailMessage
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, current_app
)
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from models import db, User, Game, Comment, Rating, ForumTopic, ForumReply

main_bp = Blueprint('main', __name__)
auth_bp = Blueprint('auth', __name__)


# =========================================================
#                ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ (ПОЧТА)
# =========================================================

def generate_reset_token(user):
    """Создаёт подписанный токен для сброса пароля."""
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return serializer.dumps(
        {'user_id': user.id, 'pw_hash': user.password[-10:]},
        salt='password-reset-salt'
    )


def verify_reset_token(token, max_age=3600):
    """Проверяет токен. Возвращает объект User или None."""
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        data = serializer.loads(token, salt='password-reset-salt', max_age=max_age)
    except (SignatureExpired, BadSignature):
        return None

    user = User.query.get(data.get('user_id'))
    if not user or user.password[-10:] != data.get('pw_hash'):
        return None
    return user


def send_reset_email(user, reset_url):
    """Отправляет письмо со ссылкой на восстановление пароля."""
    mail_server = (os.environ.get('MAIL_SERVER') or '').strip()
    mail_port = int((os.environ.get('MAIL_PORT') or '587').strip() or 587)
    mail_username = (os.environ.get('MAIL_USERNAME') or '').strip()
    mail_password = (os.environ.get('MAIL_PASSWORD') or '').strip()
    mail_sender = (os.environ.get('MAIL_DEFAULT_SENDER') or mail_username).strip()

    # Если SMTP не настроен — выводим ссылку в логи (удобно для теста)
    if not mail_server or not mail_username or not mail_password:
        print("=== SMTP НЕ НАСТРОЕН ===")
        print(f"Ссылка для сброса пароля для {user.email}:")
        print(reset_url)
        print("========================")
        return False

    msg = EmailMessage()
    msg['Subject'] = 'Восстановление пароля — GameHub'
    msg['From'] = mail_sender
    msg['To'] = user.email
    msg.set_content(
        f"Здравствуйте, {user.username}!\n\n"
        f"Вы запросили сброс пароля на сайте GameHub.\n"
        f"Перейдите по ссылке (действует 1 час):\n\n"
        f"{reset_url}\n\n"
        f"Если вы не запрашивали сброс — просто проигнорируйте это письмо."
    )

    try:
        with smtplib.SMTP(mail_server, mail_port, timeout=15) as server:
            server.starttls()
            server.login(mail_username, mail_password)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Ошибка отправки письма: {e}")
        return False


# =========================================================
#                       МАРШРУТЫ MAIN
# =========================================================

@main_bp.route('/')
def index():
    selected_genre = request.args.get('genre', '').strip()
    search_query = request.args.get('q', '').strip()

    query = Game.query
    if selected_genre:
        query = query.filter(Game.genre == selected_genre)
    if search_query:
        query = query.filter(Game.title.ilike(f'%{search_query}%'))

    games = query.all()
    all_genres = sorted({g.genre for g in Game.query.all() if g.genre and g.genre.strip()})

    return render_template(
        'index.html',
        games=games,
        genres=all_genres,
        selected_genre=selected_genre,
        search_query=search_query
    )


@main_bp.route('/game/<int:game_id>')
def game_detail(game_id):
    game = Game.query.get_or_404(game_id)
    return render_template('game.html', game=game)


@main_bp.route('/add_game', methods=['GET', 'POST'])
@login_required
def add_game():
    if request.method == 'POST':
        new_game = Game(
            title=request.form.get('title'),
            description=request.form.get('description'),
            genre=request.form.get('genre'),
            release_year=request.form.get('release_year'),
            image_url=request.form.get('image_url')
        )
        db.session.add(new_game)
        db.session.commit()
        flash('Игра успешно добавлена!', 'success')
        return redirect(url_for('main.index'))
    return render_template('add_game.html')


@main_bp.route('/library')
@login_required
def library():
    return render_template('library.html', games=current_user.games)


@main_bp.route('/add_to_library/<int:game_id>', methods=['POST'])
@login_required
def add_to_library(game_id):
    game = Game.query.get_or_404(game_id)
    if game in current_user.games:
        flash('Эта игра уже есть в вашей библиотеке.', 'info')
    else:
        current_user.games.append(game)
        db.session.commit()
        flash(f'Игра "{game.title}" добавлена в библиотеку!', 'success')
    return redirect(url_for('main.game_detail', game_id=game.id))


@main_bp.route('/game/<int:game_id>/add_comment', methods=['POST'])
@login_required
def add_comment(game_id):
    game = Game.query.get_or_404(game_id)
    text = request.form.get('text')
    if text and text.strip():
        new_comment = Comment(text=text, author=current_user, game=game)
        db.session.add(new_comment)
        db.session.commit()
        flash('Ваш отзыв успешно добавлен!', 'success')
    else:
        flash('Текст отзыва не может быть пустым.', 'warning')
    return redirect(url_for('main.game_detail', game_id=game.id))


@main_bp.route('/game/<int:game_id>/rate', methods=['POST'])
@login_required
def rate_game(game_id):
    game = Game.query.get_or_404(game_id)
    score = int(request.form.get('score'))
    existing_rating = Rating.query.filter_by(user_id=current_user.id, game_id=game.id).first()

    if existing_rating:
        existing_rating.score = score
        flash('Ваша оценка обновлена!', 'success')
    else:
        new_rating = Rating(score=score, user=current_user, game=game)
        db.session.add(new_rating)
        flash('Спасибо за вашу оценку!', 'success')
    db.session.commit()
    return redirect(url_for('main.game_detail', game_id=game.id))


# ==================== ФОРУМ ====================

@main_bp.route('/forum')
def forum():
    category_filter = request.args.get('category', '').strip()
    if category_filter:
        topics = ForumTopic.query.filter_by(category=category_filter).order_by(ForumTopic.date_created.desc()).all()
    else:
        topics = ForumTopic.query.order_by(ForumTopic.date_created.desc()).all()

    categories = sorted({t.category for t in ForumTopic.query.all() if t.category})
    if 'Общее' not in categories:
        categories.insert(0, 'Общее')

    return render_template('forum.html', topics=topics, categories=categories, selected_category=category_filter)


@main_bp.route('/forum/create', methods=['GET', 'POST'])
@login_required
def create_topic():
    categories = ['Общее', 'Помощь', 'Обсуждение игр', 'Новости', 'Поиск напарников']

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        category = request.form.get('category', 'Общее').strip() or 'Общее'

        if title and content:
            new_topic = ForumTopic(title=title, content=content, category=category, author=current_user)
            db.session.add(new_topic)
            db.session.commit()
            flash('Тема успешно создана!', 'success')
            return redirect(url_for('main.forum_topic', topic_id=new_topic.id))
        else:
            flash('Заполните заголовок и текст темы.', 'warning')

    return render_template('create_topic.html', categories=categories)


@main_bp.route('/forum/topic/<int:topic_id>')
def forum_topic(topic_id):
    topic = ForumTopic.query.get_or_404(topic_id)
    return render_template('forum_topic.html', topic=topic)


@main_bp.route('/forum/topic/<int:topic_id>/reply', methods=['POST'])
@login_required
def add_forum_reply(topic_id):
    topic = ForumTopic.query.get_or_404(topic_id)
    text = request.form.get('text', '').strip()
    if text:
        reply = ForumReply(text=text, author=current_user, topic=topic)
        db.session.add(reply)
        db.session.commit()
        flash('Ответ добавлен!', 'success')
    else:
        flash('Текст ответа не может быть пустым.', 'warning')
    return redirect(url_for('main.forum_topic', topic_id=topic.id))


# =========================================================
#                       МАРШРУТЫ AUTH
# =========================================================

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        user_exists = User.query.filter((User.username == username) | (User.email == email)).first()

        if user_exists:
            flash('Пользователь с таким именем или email уже существует.', 'danger')
        else:
            hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
            new_user = User(username=username, email=email, password=hashed_password)
            db.session.add(new_user)
            db.session.commit()
            flash('Регистрация прошла успешно! Теперь вы можете войти.', 'success')
            return redirect(url_for('auth.login'))
    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('Вы успешно вошли в систему!', 'success')
            return redirect(url_for('main.index'))
        else:
            flash('Неверное имя пользователя или пароль.', 'danger')
    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы.', 'info')
    return redirect(url_for('main.index'))


# ==================== ВОССТАНОВЛЕНИЕ ПАРОЛЯ ====================

@auth_bp.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        user = User.query.filter_by(email=email).first()

        if user:
            token = generate_reset_token(user)
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            sent = send_reset_email(user, reset_url)

            if sent:
                flash('Письмо со ссылкой для сброса пароля отправлено на вашу почту.', 'success')
            else:
                flash('Почта не настроена на сервере. Ссылка выведена в логи приложения.', 'warning')
        else:
            # Из соображений безопасности не раскрываем, есть ли такой email
            flash('Если такой email зарегистрирован, ссылка для сброса будет отправлена.', 'info')

        return redirect(url_for('auth.login'))

    return render_template('forgot_password.html')


@auth_bp.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    user = verify_reset_token(token)
    if not user:
        flash('Ссылка для сброса пароля недействительна или истекла. Запросите новую.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        password2 = request.form.get('password2')

        if not password or len(password) < 6:
            flash('Пароль должен содержать минимум 6 символов.', 'warning')
        elif password != password2:
            flash('Пароли не совпадают.', 'danger')
        else:
            user.password = generate_password_hash(password, method='pbkdf2:sha256')
            db.session.commit()
            flash('Пароль успешно изменён! Теперь войдите с новым паролем.', 'success')
            return redirect(url_for('auth.login'))

    return render_template('reset_password.html', token=token)
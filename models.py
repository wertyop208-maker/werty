from datetime import datetime, timezone
import flask_sqlalchemy
from flask_login import UserMixin

db = flask_sqlalchemy.SQLAlchemy()

# Таблица связи для личной библиотеки (Пользователь <-> Игра)
user_game = db.Table('user_game',
                     db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
                     db.Column('game_id', db.Integer, db.ForeignKey('game.id'), primary_key=True)
                     )


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

    # Связи с играми
    comments = db.relationship('Comment', backref='author', lazy=True, cascade="all, delete-orphan")
    ratings = db.relationship('Rating', backref='user', lazy=True, cascade="all, delete-orphan")
    games = db.relationship('Game', secondary=user_game, backref='owners')

    # Связи с форумом
    forum_topics = db.relationship('ForumTopic', backref='author', lazy=True, cascade="all, delete-orphan")
    forum_replies = db.relationship('ForumReply', backref='author', lazy=True, cascade="all, delete-orphan")


class Game(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    genre = db.Column(db.String(50))
    release_year = db.Column(db.Integer)
    image_url = db.Column(db.String(500), nullable=True)
    freetogame_id = db.Column(db.Integer, unique=True, nullable=True)

    comments = db.relationship('Comment', backref='game', lazy=True, cascade="all, delete-orphan")
    ratings = db.relationship('Rating', backref='game', lazy=True, cascade="all, delete-orphan")

    def average_rating(self):
        if not self.ratings:
            return 0
        return round(sum(r.score for r in self.ratings) / len(self.ratings), 1)


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    date_created = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    game_id = db.Column(db.Integer, db.ForeignKey('game.id'), nullable=False)


class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    score = db.Column(db.Integer, nullable=False)  # от 1 до 5
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    game_id = db.Column(db.Integer, db.ForeignKey('game.id'), nullable=False)

    __table_args__ = (db.UniqueConstraint('user_id', 'game_id', name='_user_game_rating_uc'),)


# ==================== МОДЕЛИ ФОРУМА ====================

class ForumTopic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), default='Общее')
    date_created = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    replies = db.relationship('ForumReply', backref='topic', lazy=True, cascade="all, delete-orphan")


class ForumReply(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    date_created = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    topic_id = db.Column(db.Integer, db.ForeignKey('forum_topic.id'), nullable=False)
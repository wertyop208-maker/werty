import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-key-change-me'

    # Используем переменную окружения для пути к БД.
    # Если её нет (локально), используем стандартный путь.
    basedir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.environ.get('DATABASE_PATH', os.path.join(basedir, 'games.db'))
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{db_path}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
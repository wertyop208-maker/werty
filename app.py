import os
from flask import Flask
from flask_login import LoginManager
from config import Config
import models
from routes import main_bp, auth_bp
import requests

app = Flask(__name__)
app.config.from_object(Config)

models.db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return models.User.query.get(int(user_id))


app.register_blueprint(main_bp)
app.register_blueprint(auth_bp)

# Инициализация БД и загрузка игр при старте (работает и под Gunicorn)
with app.app_context():
    models.db.create_all()

    if not models.Game.query.first():
        print("База игр пуста. Загружаем игры из FreeToGame API...")
        try:
            response = requests.get("https://www.freetogame.com/api/games", timeout=15)
            if response.status_code == 200:
                games_data = response.json()
                for item in games_data:
                    year = None
                    if item.get('release_date'):
                        try:
                            year = int(item['release_date'].split('-')[0])
                        except ValueError:
                            pass

                    new_game = models.Game(
                        freetogame_id=item['id'],
                        title=item['title'],
                        description=item.get('short_description', ''),
                        genre=item.get('genre', ''),
                        release_year=year,
                        image_url=item.get('thumbnail', '')
                    )
                    models.db.session.add(new_game)
                models.db.session.commit()
                print(f"Успешно загружено {len(games_data)} игр из API!")
        except Exception as e:
            print(f"Ошибка при загрузке игр: {e}")


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
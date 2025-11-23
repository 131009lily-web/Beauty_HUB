import os # <--- ДОБАВИТЬ ЭТУ СТРОКУ
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash





basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)

app.config['SECRET_KEY'] = 'a_very_secret_and_hard_to_guess_string'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'site.db')
db = SQLAlchemy(app)

# Стало (правильно):
user_roles = db.Table('user_roles',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('role_id', db.Integer, db.ForeignKey('role.id'), primary_key=True),
    extend_existing=True
)

@app.context_processor
def inject_current_user():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        return dict(current_user=user)
    return dict(current_user=None)
# 2. Создаем новую модель для самих ролей
class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    def __repr__(self):
        return f'<Role {self.name}>'


# 3. Обновляем модель User
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False) # <--- Рекомендуется увеличить длину для хеша

    # Связь с ролями через вспомогательную таблицу
    roles = db.relationship('Role', secondary=user_roles,
                            backref=db.backref('users', lazy='dynamic'))

    # --- НОВЫЕ ПОЛЯ ДЛЯ ДОПОЛНИТЕЛЬНОЙ ИНФОРМАЦИИ ---
    # Поля для роли "Мастер"
    specialization = db.Column(db.String(150), nullable=True)
    experience = db.Column(db.String(100), nullable=True)

    # Поля для роли "Арендодатель"
    address = db.Column(db.String(250), nullable=True)
    description = db.Column(db.Text, nullable=True)
    # --- КОНЕЦ НОВЫХ ПОЛЕЙ ---

    def __repr__(self):
        return f'<User {self.email}>'

    @property
    def role_names(self):
        return [role.name for role in self.roles]


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # --- 1. ПОЛУЧАЕМ ДАННЫЕ ИЗ ФОРМЫ ---
        email = request.form.get('email')
        first_name = request.form.get('first')
        last_name = request.form.get('last')
        phone = request.form.get('phone')
        password = request.form.get('password')
        user_types = request.form.getlist('userType')  # ['client', 'master']

        # --- 2. ПРОВЕРЯЕМ, НЕ ЗАНЯТ ЛИ EMAIL ---
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Этот email уже зарегистрирован. Пожалуйста, войдите.', 'warning')
            return redirect(url_for('login'))

        if not password:
            flash('Пароль не может быть пустым.', 'danger')
            return redirect(url_for('register'))

        # --- 3. СОЗДАЕМ НОВОГО ПОЛЬЗОВАТЕЛЯ ---
        # Хешируем пароль для безопасного хранения
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        new_user = User(
            email=email,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            password_hash=hashed_password
        )

        # --- 4. ПРИСВАИВАЕМ РОЛИ ---
        # Находим в базе объекты Role, соответствующие выбранным типам
        roles_from_db = Role.query.filter(Role.name.in_(user_types)).all()
        if not roles_from_db:
            # Если по какой-то причине не выбрана ни одна роль, назначаем "клиент" по умолчанию
            default_role = Role.query.filter_by(name='client').first()
            if default_role:
                new_user.roles.append(default_role)
        else:
            new_user.roles = roles_from_db

        # --- 5. ДОБАВЛЯЕМ ДОПОЛНИТЕЛЬНУЮ ИНФОРМАЦИЮ ---
        if 'master' in user_types:
            new_user.specialization = request.form.get('specialization')
            new_user.experience = request.form.get('experience')

        if 'landlord' in user_types:
            new_user.address = request.form.get('address')
            new_user.description = request.form.get('description')

        # --- 6. СОХРАНЯЕМ В БАЗУ ДАННЫХ ---
        try:
            db.session.add(new_user)
            db.session.commit()
            flash(f'Аккаунт для {new_user.email} успешно создан!', 'success')
            # После успешной регистрации сразу логиним пользователя
            session['user_id'] = new_user.id
            return redirect(url_for('success', user_id=new_user.id))
        except Exception as e:
            db.session.rollback()  # Откатываем изменения в случае ошибки
            flash('При регистрации произошла ошибка. Попробуйте снова.', 'danger')
            print(f"Error during registration: {e}")  # Для отладки в консоли сервера

    return render_template('register.html')

@app.route('/success/<int:user_id>')
def success(user_id):
    user = User.query.get_or_404(user_id)
    return render_template('success.html', user=user)

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/clients')
def clients():
    # 1. Проверяем, вошел ли пользователь
    if 'user_id' not in session:
        flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])

    # 2. Проверяем, есть ли у пользователя роль 'client'
    if 'client' not in user.role_names:
        flash('У вас нет доступа к этому разделу.', 'danger')
        return redirect(url_for('profile'))  # Перекидываем в профиль, если нет доступа

    # Если все проверки пройдены, показываем страницу
    return render_template('clients.html', user=user)


@app.route('/masters')
def masters():
    # 1. Проверяем, вошел ли пользователь
    if 'user_id' not in session:
        flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])

    # 2. Проверяем, есть ли у пользователя роль 'master'
    if 'master' not in user.role_names:
        flash('У вас нет доступа к этому разделу.', 'danger')
        return redirect(url_for('profile'))

    # Если все проверки пройдены, показываем страницу
    return render_template('masters.html', user=user)


@app.route('/landlords')
def landlords():
    # 1. Проверяем, вошел ли пользователь
    if 'user_id' not in session:
        flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])

    # 2. Проверяем, есть ли у пользователя роль 'landlord'
    if 'landlord' not in user.role_names:
        flash('У вас нет доступа к этому разделу.', 'danger')
        return redirect(url_for('profile'))

    # Если все проверки пройдены, показываем страницу
    return render_template('landlords.html', user=user)

@app.route('/contacts')
def contacts():
    return render_template('contacts.html')

@app.route('/gallery')
def gallery():
    return render_template('gallery.html')



@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            flash('Вы успешно вошли в систему!', 'success')
            return redirect(url_for('profile')) # Перенаправляем в профиль
        else:
            flash('Неверный email или пароль', 'danger')
            return redirect(url_for('login')) # Возвращаем на страницу входа

    return render_template('login.html')



@app.route('/profile')
def profile():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите, чтобы получить доступ к этой странице.', 'warning')
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])

    return render_template('profile.html', user=user)

@app.route('/profile/edit', methods=['GET', 'POST'])
@app.route('/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите, чтобы редактировать профиль.', 'warning')
        return redirect(url_for('login'))

    user_to_edit = User.query.get_or_404(session['user_id'])

    # Если пользователь отправил форму...
    if request.method == 'POST':
        # Получаем данные ИЗМЕНЯЕМЫХ полей
        user_to_edit.first_name = request.form.get('first_name')
        user_to_edit.last_name = request.form.get('last_name')
        user_to_edit.phone = request.form.get('phone')

        # --- НОВАЯ ЛОГИКА ДЛЯ РЕДАКТИРОВАНИЯ РОЛЕЙ ---
        # 1. Получаем список названий ролей, которые пользователь выбрал в форме
        new_role_names = request.form.getlist('roles')

        # 2. Находим соответствующие объекты Role в базе данных
        new_roles = Role.query.filter(Role.name.in_(new_role_names)).all()

        # 3. Полностью заменяем старый список ролей пользователя на новый
        user_to_edit.roles = new_roles

        try:
            db.session.commit()
            flash('Профиль успешно обновлен!', 'success')
            return redirect(url_for('profile'))
        except Exception as e:
            db.session.rollback()
            flash('Произошла ошибка при обновлении профиля.', 'danger')
            print(f"Ошибка обновления профиля: {e}")

    # Если пользователь просто зашел на страницу (GET), показываем форму
    return render_template('edit_profile.html', user=user_to_edit)

@app.route('/dashboard/master')
def master_dashboard():
    # Проверяем, что пользователь вошел в систему
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему.', 'warning')
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])

    # Проверяем, что у пользователя есть роль 'master'
    if 'master' not in user.role_names:
        flash('У вас нет доступа к панели мастера.', 'danger')
        return redirect(url_for('profile'))

    return render_template('master_dashboard.html', user=user)


@app.route('/dashboard/client')
def client_dashboard():
    # Проверяем, что пользователь вошел в систему
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему.', 'warning')
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])

    # Проверяем, что у пользователя есть роль 'client'
    if 'client' not in user.role_names:
        flash('У вас нет доступа к панели клиента.', 'danger')
        return redirect(url_for('profile'))

    return render_template('client_dashboard.html', user=user)


@app.route('/dashboard/landlord')
def landlord_dashboard():
    # Проверяем, что пользователь вошел в систему
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему.', 'warning')
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])

    # Проверяем, что у пользователя есть роль 'landlord'
    if 'landlord' not in user.role_names:
        flash('У вас нет доступа к панели арендодателя.', 'danger')
        return redirect(url_for('profile'))

    return render_template('landlord_dashboard.html', user=user)

@app.route('/logout')
def logout():
    session.pop('user_id', None)

    flash('Вы успешно вышли из системы.', 'info')

    return redirect(url_for('login'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        if Role.query.count() == 0:
            print("Создание стандартных ролей...")
            roles = ['client', 'master', 'landlord']
            for role_name in roles:
                new_role = Role(name=role_name)
                db.session.add(new_role)
            db.session.commit()
            print("Роли успешно созданы.")
        # --- КОНЕЦ БЛОКА ---

    app.run(debug=True)
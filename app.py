import json
import os

import requests
import stripe
from dotenv import load_dotenv

load_dotenv(encoding='utf-8-sig')

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
from flask_babel import Babel, gettext
from flask_mail import Mail, Message

app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.jinja_env.cache = {}
app.secret_key = os.environ.get('SECRET_KEY', 'roakfit_super_secreta_12345')
app.config['BABEL_DEFAULT_LOCALE'] = 'en'
app.config['BABEL_TRANSLATION_DIRECTORIES'] = 'translations'
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USE_SSL'] = True
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_DEFAULT_SENDER')

mail = Mail(app)

CONTACT_RECIPIENT = 'burgos@roakfit.com'

STRIPE_KEYS = {
    'EU': {
        'secret_key': os.environ.get('STRIPE_EU_SECRET_KEY', 'sk_test_tu_llave_secreta_europa...'),
        'public_key': os.environ.get('STRIPE_EU_PUBLIC_KEY', 'pk_test_tu_llave_publica_europa...'),
    },
    'UK': {
        'secret_key': os.environ.get('STRIPE_UK_SECRET_KEY', 'sk_test_tu_llave_secreta_uk...'),
        'public_key': os.environ.get('STRIPE_UK_PUBLIC_KEY', 'pk_test_tu_llave_publica_uk...'),
    },
}

STATIC_DIR = os.path.join(app.root_path, 'static')
THEME_FILE = os.path.join(app.root_path, 'theme_settings.json')


def load_theme_settings():
    if os.path.exists(THEME_FILE):
        with open(THEME_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


@app.context_processor
def inject_theme():
    return dict(theme_settings=load_theme_settings())


@app.context_processor
def inject_region_data():
    current_region = session.get('region', 'EU')
    currency_symbol = '£' if current_region == 'UK' else '€'
    return dict(current_region=current_region, currency_symbol=currency_symbol)


@app.before_request
def set_default_region_by_ip():
    if 'region' not in session:
        try:
            if request.headers.getlist('X-Forwarded-For'):
                client_ip = request.headers.getlist('X-Forwarded-For')[0].split(',')[0].strip()
            else:
                client_ip = request.remote_addr

            if client_ip.startswith('127.') or client_ip.startswith('192.168.'):
                session['region'] = 'EU'
                session.modified = True
                return

            response = requests.get(
                f'http://ip-api.com/json/{client_ip}?fields=countryCode',
                timeout=2,
            )

            if response.status_code == 200:
                country_code = response.json().get('countryCode', '')

                if country_code == 'GB':
                    session['region'] = 'UK'
                    print('📍 Geolocalización: Usuario detectado en UK. Divisa -> GBP £')
                else:
                    session['region'] = 'EU'
                    print(f'📍 Geolocalización: Usuario detectado en {country_code}. Divisa -> EUR €')
            else:
                session['region'] = 'EU'

            session.modified = True

        except Exception as e:
            print(f'⚠️ Error en geolocalización, usando EUR por defecto: {e}')
            session['region'] = 'EU'
            session.modified = True


@app.route('/set-region/<region_code>')
def set_region(region_code):
    if region_code in ['EU', 'UK']:
        session['region'] = region_code
        session.modified = True
    return jsonify({'status': 'success', 'region': region_code})


EXCHANGE_RATE_EUR_TO_GBP = 0.85


@app.template_filter('format_price')
def format_price(price_in_eur):
    if not price_in_eur:
        price_in_eur = 0
    region = session.get('region', 'EU')

    if region == 'UK':
        rate = EXCHANGE_RATE_EUR_TO_GBP
        converted = float(price_in_eur) * rate
        return f"£{converted:.2f}"
    else:
        return f"€{float(price_in_eur):.2f}"


@app.route('/api/save-theme', methods=['POST'])
def save_theme():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'status': 'error', 'message': 'Invalid payload'}), 400
    with open(THEME_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    return jsonify({'status': 'success'})

MEDIA_EXTENSIONS = ['.mp4', '.webm', '.mov', '.jpg', '.jpeg', '.png', '.webp', '.gif']
VIDEO_EXTENSIONS = {'.mp4', '.webm', '.mov'}
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
VIDEO_MIME_TYPES = {
    '.mp4': 'video/mp4',
    '.webm': 'video/webm',
    '.mov': 'video/quicktime',
}
IMAGE_MIME_TYPES = {
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.webp': 'image/webp',
    '.gif': 'image/gif',
}

SUPPORTED_LOCALES = ['en', 'es', 'pt', 'fr', 'de', 'it', 'zh', 'ja']
LOCALE_CHOICES = [
    ('en', 'EN'),
    ('es', 'ES'),
    ('pt', 'PT'),
    ('fr', 'FR'),
    ('de', 'DE'),
    ('it', 'IT'),
    ('zh', 'ZH'),
    ('ja', 'JA'),
]

BABEL_LOCALE_ALIASES = {
    'es_LA': 'es',
    'es_la': 'es',
}


def resolve_babel_locale(locale):
    if not locale:
        return 'pt'
    return BABEL_LOCALE_ALIASES.get(locale, locale)

EDITOR_FIELDS = {
    'index': [
        ('hero', 'gym_closet_abierto', 'Hero (Gym Closet Abierto)'),
        ('section2', 'gym_closet_cerrado', 'Sección 2 (Gym Closet Cerrado)'),
        ('section3', 'entrenando', 'Sección 3 (Entrenando)'),
        ('section4', 'sala_estar', 'Sección 4 (Sala Estar)'),
    ],
    'projects': [
        ('proj1', 'proj1', 'Proyecto 1 (Saint Albans)'),
        ('proj2', 'proj2', 'Proyecto 2 (Geneva)'),
        ('proj3', 'proj3', 'Proyecto 3 (Putney)'),
        ('proj4', 'proj4', 'Proyecto 4 (Marylebone)'),
        ('proj5', 'proj5_france', 'Proyecto 5 (Cavalaire-Sur-Mer, France)'),
        ('proj6', 'proj6_wyoming', 'Proyecto 6 (Teton Village, Wyoming)'),
        ('proj7', 'proj7_salvador', 'Proyecto 7 (San Salvador)'),
        ('proj8', 'proj8_canary', 'Proyecto 8 (Canary Wharf, London)'),
    ],
    'project_details': [
        ('saint-albans_1', 'saint-albans_1', 'Saint Albans — Galería 1'),
        ('saint-albans_2', 'saint-albans_2', 'Saint Albans — Galería 2'),
        ('saint-albans_3', 'saint-albans_3', 'Saint Albans — Galería 3'),
        ('geneva_1', 'geneva_1', 'Geneva — Galería 1'),
        ('geneva_2', 'geneva_2', 'Geneva — Galería 2'),
        ('geneva_3', 'geneva_3', 'Geneva — Galería 3'),
    ],
}

PROJECT_NAMES = {
    'saint-albans': 'Saint Albans, England',
    'geneva': 'Geneva, Switzerland',
    'putney': 'Putney, London, England',
    'marylebone': 'Marylebone, London, England',
}

DEFAULT_OG_IMAGE_BASE = 'gym_closet_abierto'


def get_locale():
    if session.get('language'):
        return resolve_babel_locale(session['language'])
    matched = request.accept_languages.best_match(SUPPORTED_LOCALES) or 'pt'
    return resolve_babel_locale(matched)


babel = Babel(app, locale_selector=get_locale)


def normalize_locale(lang):
    if not lang:
        return None
    normalized = lang.strip().replace('-', '_')
    if normalized.lower() == 'es_la':
        return 'es'
    for locale in SUPPORTED_LOCALES:
        if normalized.lower() == locale.lower():
            return locale
    return None


def get_file_version(filename):
    path = os.path.join(STATIC_DIR, filename)
    if os.path.exists(path):
        return int(os.path.getmtime(path))
    return None


def get_media(base_name):
    for ext in MEDIA_EXTENSIONS:
        filename = base_name + ext
        path = os.path.join(STATIC_DIR, filename)
        if os.path.exists(path):
            is_video = ext in VIDEO_EXTENSIONS
            return {
                'filename': filename,
                'type': 'video' if is_video else 'image',
                'mime_type': VIDEO_MIME_TYPES.get(ext) if is_video else IMAGE_MIME_TYPES.get(ext),
                'version': int(os.path.getmtime(path)),
            }
    return {
        'filename': base_name + '.jpg',
        'type': 'image',
        'mime_type': IMAGE_MIME_TYPES['.jpg'],
        'version': None,
    }


def get_og_image_url(base_name):
    for ext in IMAGE_EXTENSIONS:
        filename = base_name + ext
        path = os.path.join(STATIC_DIR, filename)
        if os.path.exists(path):
            version = get_file_version(filename)
            if version is not None:
                return url_for('static', filename=filename, v=version, _external=True)
            return url_for('static', filename=filename, _external=True)
    media = get_media(base_name)
    if media['type'] == 'image' and media['version'] is not None:
        return url_for('static', filename=media['filename'], v=media['version'], _external=True)
    return url_for('static', filename=f'{DEFAULT_OG_IMAGE_BASE}.jpg', _external=True)


def remove_existing_media(base_name):
    for ext in MEDIA_EXTENSIONS:
        path = os.path.join(STATIC_DIR, base_name + ext)
        if os.path.exists(path):
            os.remove(path)


def save_media_file(file, base_name):
    if not file or not file.filename:
        return False

    ext = os.path.splitext(file.filename)[1].lower()
    if ext in VIDEO_EXTENSIONS:
        target_ext = ext
    elif ext in IMAGE_EXTENSIONS:
        target_ext = '.jpg' if ext in ('.jpg', '.jpeg') else ext
    else:
        return False

    os.makedirs(STATIC_DIR, exist_ok=True)
    remove_existing_media(base_name)
    file.save(os.path.join(STATIC_DIR, base_name + target_ext))
    return True


def default_seo():
    return {
        'seo_title': gettext('ROAKFIT - Where design meets wellness'),
        'seo_description': gettext(
            'Premium fitness furniture designed and crafted in England. '
            'Transform your space into a professional fitness sanctuary.'
        ),
        'seo_image': get_og_image_url(DEFAULT_OG_IMAGE_BASE),
        'seo_url': url_for('home', _external=True),
    }


@app.context_processor
def inject_globals():
    return {
        'get_media': get_media,
        'current_locale': str(get_locale()),
        'locale_choices': LOCALE_CHOICES,
        '_': gettext,
    }


@app.errorhandler(404)
def page_not_found(_error):
    seo = default_seo()
    seo['seo_title'] = gettext('Page not found - ROAKFIT')
    seo['seo_description'] = gettext(
        'The page you are looking for does not exist or has been moved.'
    )
    return render_template('404.html', **seo), 404


@app.route('/set_language/<lang>')
def set_language(lang):
    normalized = normalize_locale(lang)
    if normalized:
        session['language'] = normalized
    return redirect(request.referrer or url_for('home'))


@app.route('/')
def home():
    seo = default_seo()
    return render_template('index.html', **seo)


@app.route('/product')
def product():
    precio_crudo = 17500
    seo = default_seo()
    seo.update({
        'seo_title': gettext('Gym Closet - ROAKFIT'),
        'seo_description': gettext(
            'Discover the Gym Closet: engineered for uncompromised performance, '
            'crafted in England. Fold-away professional fitness for any space.'
        ),
        'seo_image': get_og_image_url('gym_closet_abierto'),
        'seo_url': url_for('product', _external=True),
    })
    return render_template('product.html', precio_base=precio_crudo, **seo)


@app.route('/accessories')
def accessories():
    seo = default_seo()
    seo.update({
        'seo_title': gettext('Weights & Accessories - ROAKFIT'),
        'seo_description': gettext(
            'Complete your ROAKFIT gym with premium weights and accessories. '
            'Hex dumbbells, Olympic bars, bumper plates and more.'
        ),
    })
    return render_template('accessories.html', **seo)


@app.route('/privacy')
def privacy():
    seo = default_seo()
    seo.update({
        'seo_title': gettext('Privacy Policy - ROAKFIT'),
        'seo_description': gettext(
            'Privacy Policy for ROAKFIT / Rockfit, a brand operated by '
            'VONTADE FAVORITA - LDA. GDPR-compliant information on how we process your data.'
        ),
        'seo_url': url_for('privacy', _external=True),
    })
    return render_template('privacy.html', **seo)


@app.route('/terms')
def terms():
    seo = default_seo()
    seo.update({
        'seo_title': gettext('Terms & Conditions - ROAKFIT'),
        'seo_description': gettext(
            'Terms & Conditions for purchasing ROAKFIT gym machines and accessories. '
            'EU consumer rights, 14-day withdrawal and warranty information.'
        ),
        'seo_url': url_for('terms', _external=True),
    })
    return render_template('terms.html', **seo)


@app.route('/cookies')
def cookies():
    seo = default_seo()
    seo.update({
        'seo_title': gettext('Cookie Policy - ROAKFIT'),
        'seo_description': gettext(
            'Cookie Policy for ROAKFIT, a brand operated by VONTADE FAVORITA - LDA. '
            'Learn how we use essential, functional and analytics cookies.'
        ),
        'seo_url': url_for('cookies', _external=True),
    })
    return render_template('cookies.html', **seo)


@app.route('/shipping')
def shipping():
    seo = default_seo()
    seo.update({
        'seo_title': gettext('Envios e Devoluções - ROAKFIT'),
        'seo_description': gettext(
            'Shipping and returns for ROAKFIT: estimated delivery 3–7 business days '
            'and 14-day EU consumer withdrawal right. Operated by VONTADE FAVORITA - LDA.'
        ),
        'seo_url': url_for('shipping', _external=True),
    })
    return render_template('shipping.html', **seo)


@app.route('/projects')
def projects():
    seo = default_seo()
    seo.update({
        'seo_title': gettext('Projects - ROAKFIT'),
        'seo_description': gettext(
            'Explore bespoke Floufitness installations across the world — '
            'from private homes to luxury residences.'
        ),
        'seo_image': get_og_image_url('proj1'),
        'seo_url': url_for('projects', _external=True),
    })
    return render_template('projects.html', **seo)


@app.route('/project/<project_id>')
def project_detail(project_id):
    if project_id not in PROJECT_NAMES:
        abort(404)
    project_name = gettext(PROJECT_NAMES[project_id])
    seo = default_seo()
    seo.update({
        'seo_title': f'{project_name} - ROAKFIT',
        'seo_description': gettext(
            'Transform your room into a professional fitness sanctuary'
        ),
        'seo_image': get_og_image_url(f'{project_id}_1'),
        'seo_url': url_for('project_detail', project_id=project_id, _external=True),
    })
    return render_template(
        'project_detail.html',
        project_id=project_id,
        project_name=project_name,
        **seo,
    )


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    seo = default_seo()
    seo.update({
        'seo_title': gettext('Contact Us - ROAKFIT'),
        'seo_description': gettext(
            'Get in touch with Floufitness for enquiries, consultations, '
            'and personalised fitness space projects.'
        ),
        'seo_image': get_og_image_url('sala_estar'),
        'seo_url': url_for('contact', _external=True),
    })

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        country = request.form.get('country', '').strip()
        message_body = request.form.get('message', '').strip()

        if not all([name, email, phone, country, message_body]):
            flash(gettext('Please fill in all required fields.'), 'error')
            return redirect(url_for('contact'))

        mail_body = (
            f'New contact form submission from ROAKFIT website\n\n'
            f'Name: {name}\n'
            f'Email: {email}\n'
            f'Phone: {phone}\n'
            f'Country: {country}\n\n'
            f'Message:\n{message_body}\n'
        )

        try:
            msg = Message(
                subject=f'ROAKFIT Contact — {name}',
                recipients=[CONTACT_RECIPIENT],
                reply_to=email,
                body=mail_body,
            )
            mail.send(msg)
            flash(gettext('Tu mensaje ha sido enviado'), 'success')
        except Exception:
            flash(
                gettext('Hubo un error al enviar tu mensaje. Inténtalo de nuevo más tarde.'),
                'error',
            )

        return redirect(url_for('contact'))

    return render_template('contact.html', **seo)


@app.route('/editor', methods=['GET', 'POST'])
def editor():
    message = None
    message_type = 'info'

    if request.method == 'POST':
        uploaded = []
        for section_fields in EDITOR_FIELDS.values():
            for field_name, base_name, _ in section_fields:
                file = request.files.get(field_name)
                if file and file.filename and save_media_file(file, base_name):
                    uploaded.append(base_name)

        if uploaded:
            message = 'Archivos actualizados: ' + ', '.join(uploaded)
            message_type = 'success'
        else:
            message = 'No se seleccionó ningún archivo para subir.'
            message_type = 'warning'

    current_media = {}
    for section_fields in EDITOR_FIELDS.values():
        for _, base_name, _ in section_fields:
            current_media[base_name] = get_media(base_name)

    return render_template(
        'editor.html',
        editor_fields=EDITOR_FIELDS,
        current_media=current_media,
        message=message,
        message_type=message_type,
    )


@app.route('/create-checkout-session', methods=['POST'])
def create_checkout_session():
    region = session.get('region', 'EU')
    if region not in STRIPE_KEYS:
        region = 'EU'

    stripe.api_key = STRIPE_KEYS[region]['secret_key']

    if region == 'UK':
        currency = 'gbp'
        rate = EXCHANGE_RATE_EUR_TO_GBP
    else:
        currency = 'eur'
        rate = 1.0

    try:
        precio_base_eur = 100.00
        if request.form.get('precio_base_eur'):
            precio_base_eur = float(request.form.get('precio_base_eur'))
        elif request.is_json and request.json:
            precio_base_eur = float(request.json.get('precio_base_eur', precio_base_eur))

        precio_final = float(precio_base_eur) * rate
        amount_in_cents = int(round(precio_final * 100))

        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': currency,
                    'product_data': {
                        'name': 'Membresía / Producto ROAKFIT',
                    },
                    'unit_amount': amount_in_cents,
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=request.host_url + 'success',
            cancel_url=request.host_url + 'cancel',
        )
        return redirect(checkout_session.url, code=303)

    except Exception as e:
        return jsonify(error=str(e)), 403


@app.after_request
def add_header(response):
    """
    Solución Nuclear Anti-Caché:
    Obliga al navegador del cliente a pedir la página fresca al servidor siempre,
    garantizando que el filtro de divisas y la sesión sean leídos en tiempo real.
    """
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)

"""Extract legacy JS translations and compile Flask-Babel .mo files."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / 'templates'
TRANSLATIONS_DIR = ROOT / 'translations'

EXTRA_MSGIDS = {
    'Language': {
        'es': 'Idioma', 'es_LA': 'Idioma', 'pt': 'Idioma', 'fr': 'Langue',
        'de': 'Sprache', 'it': 'Lingua', 'zh': '语言', 'ja': '言語',
    },
    'View more': {
        'es': 'Ver más', 'es_LA': 'Ver más', 'pt': 'Ver mais', 'fr': 'Voir plus',
        'de': 'Mehr anzeigen', 'it': 'Scopri di più', 'zh': '查看更多', 'ja': '詳細を見る',
    },
    'Transform your room into a professional fitness sanctuary': {
        'es': 'Transforma tu espacio en un santuario fitness profesional',
        'es_LA': 'Transforme su espacio en un santuario fitness profesional',
        'pt': 'Transforme seu ambiente em um santuário fitness profissional',
        'fr': 'Transformez votre espace en sanctuaire fitness professionnel',
        'de': 'Verwandeln Sie Ihren Raum in ein professionelles Fitness-Heiligtum',
        'it': 'Trasforma il tuo spazio in un santuario fitness professionale',
        'zh': '将您的空间打造成专业健身圣殿',
        'ja': 'お部屋をプロフェッショナルなフィットネスの聖域へ',
    },
    '← Back to Projects': {
        'es': '← Volver a Proyectos', 'es_LA': '← Volver a Proyectos',
        'pt': '← Voltar aos Projetos', 'fr': '← Retour aux projets',
        'de': '← Zurück zu Projekten', 'it': '← Torna ai Projetti',
        'zh': '← 返回项目', 'ja': '← プロジェクトに戻る',
    },
    'VAT number: 490 5183 82': {
        'es': 'Número de IVA: 490 5183 82', 'es_LA': 'Número de IVA: 490 5183 82',
        'pt': 'Número de IVA: 490 5183 82', 'fr': 'Numéro de TVA : 490 5183 82',
        'de': 'USt-IdNr.: 490 5183 82', 'it': 'Partita IVA: 490 5183 82',
        'zh': '增值税号：490 5183 82', 'ja': 'VAT番号：490 5183 82',
    },
    'Saint Albans, England': {
        'es': 'Saint Albans, Inglaterra', 'es_LA': 'Saint Albans, Inglaterra',
        'pt': 'Saint Albans, Inglaterra', 'fr': 'Saint Albans, Angleterre',
        'de': 'Saint Albans, England', 'it': 'Saint Albans, Inghilterra',
        'zh': '圣奥尔本斯，英格兰', 'ja': 'セント・オールバンズ、イングランド',
    },
    'Geneva, Switzerland': {
        'es': 'Ginebra, Suiza', 'es_LA': 'Ginebra, Suiza', 'pt': 'Genebra, Suíça',
        'fr': 'Genève, Suisse', 'de': 'Genf, Schweiz', 'it': 'Ginevra, Svizzera',
        'zh': '日内瓦，瑞士', 'ja': 'ジュネーブ、スイス',
    },
    'Putney, London, England': {
        'es': 'Putney, Londres, Inglaterra', 'es_LA': 'Putney, Londres, Inglaterra',
        'pt': 'Putney, Londres, Inglaterra', 'fr': 'Putney, Londres, Angleterre',
        'de': 'Putney, London, England', 'it': 'Putney, Londra, Inghilterra',
        'zh': '伦敦普特尼，英格兰', 'ja': 'プットニー、ロンドン、イングランド',
    },
    'Marylebone, London, England': {
        'es': 'Marylebone, Londres, Inglaterra', 'es_LA': 'Marylebone, Londres, Inglaterra',
        'pt': 'Marylebone, Londres, Inglaterra', 'fr': 'Marylebone, Londres, Angleterre',
        'de': 'Marylebone, London, England', 'it': 'Marylebone, Londra, Inghilterra',
        'zh': '伦敦马里波恩，英格兰', 'ja': 'メリルボーン、ロンドン、イングランド',
    },
    '← Home': {
        'es': '← Inicio', 'es_LA': '← Inicio', 'pt': '← Início',
        'fr': '← Accueil', 'de': '← Startseite', 'it': '← Home',
        'zh': '← 首页', 'ja': '← ホーム',
    },
    'Back': {
        'es': 'Atrás', 'es_LA': 'Atrás', 'pt': 'Voltar', 'fr': 'Retour',
        'de': 'Zurück', 'it': 'Indietro', 'zh': '返回', 'ja': '戻る',
    },
    'Enquire now': {
        'es': 'Consultar ahora', 'es_LA': 'Consultar ahora', 'pt': 'Solicitar agora',
        'fr': 'Demander maintenant', 'de': 'Jetzt anfragen', 'it': 'Richiedi ora',
        'zh': '立即咨询', 'ja': 'お問い合わせ',
    },
    'Gym Closet': {
        'es': 'Gym Closet', 'es_LA': 'Gym Closet', 'pt': 'Gym Closet', 'fr': 'Gym Closet',
        'de': 'Gym Closet', 'it': 'Gym Closet', 'zh': 'Gym Closet', 'ja': 'Gym Closet',
    },
}


def load_legacy_translations():
    seed = ROOT / 'scripts' / 'translations_seed.json'
    if seed.exists():
        return json.loads(seed.read_text(encoding='utf-8'))

    html = (TEMPLATES / 'index.html').read_text(encoding='utf-8')
    match = re.search(
        r'const translations = (\{.*?\});\s*\nfunction setLanguage',
        html,
        re.S,
    )
    if not match:
        raise SystemExit('Could not find legacy translations block in index.html')
    raw = match.group(1).replace('"es-la"', '"es_LA"')
    raw = re.sub(r'([\{,]\s*)([A-Za-z_][\w-]*)(\s*:)', r'\1"\2"\3', raw)
    data = json.loads(raw)
    en_by_key = data['en']
    locale_map = {
        'en': 'en', 'es': 'es', 'es_LA': 'es_LA', 'pt': 'pt',
        'fr': 'fr', 'de': 'de', 'it': 'it', 'zh': 'zh', 'ja': 'ja',
    }
    result = {}
    for locale, js_key in locale_map.items():
        source = data[js_key]
        result[locale] = {en_by_key[k]: source[k] for k in en_by_key}
    return result


def po_escape(text):
    return text.replace('\\', '\\\\').replace('"', '\\"')


def write_po(locale, messages):
    folder = TRANSLATIONS_DIR / locale / 'LC_MESSAGES'
    folder.mkdir(parents=True, exist_ok=True)
    lines = [
        'msgid ""',
        'msgstr ""',
        '"Project-Id-Version: Floufitness 1.0\\n"',
        f'"Language: {locale}\\n"',
        '"Content-Type: text/plain; charset=utf-8\\n"',
        '"Content-Transfer-Encoding: 8bit\\n"',
        '',
    ]
    for msgid in sorted(messages.keys()):
        msgstr = messages[msgid]
        lines.append(f'msgid "{po_escape(msgid)}"')
        lines.append(f'msgstr "{po_escape(msgstr)}"')
        lines.append('')
    (folder / 'messages.po').write_text('\n'.join(lines), encoding='utf-8')


def main():
    seed = ROOT / 'scripts' / 'translations_seed.json'
    translations = load_legacy_translations()
    all_msgids = set(translations['en'].keys()) | set(EXTRA_MSGIDS.keys())

    for locale in translations:
        catalog = {}
        for msgid in all_msgids:
            if locale == 'en':
                catalog[msgid] = msgid
            elif msgid in translations[locale]:
                catalog[msgid] = translations[locale][msgid]
            elif msgid in EXTRA_MSGIDS and locale in EXTRA_MSGIDS[msgid]:
                catalog[msgid] = EXTRA_MSGIDS[msgid][locale]
            else:
                catalog[msgid] = msgid
        write_po(locale, catalog)

    seed.write_text(json.dumps(translations, ensure_ascii=False, indent=2), encoding='utf-8')
    subprocess.run(['pybabel', 'compile', '-d', str(TRANSLATIONS_DIR)], check=True)
    print(f'Built {len(all_msgids)} strings for {len(translations)} locales')


if __name__ == '__main__':
    main()

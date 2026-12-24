DEFAULT_PRESET = 'lavanta'

PRESETS = {
    'lavanta': {
        'name': 'Lavanta',
        'light': {
            'paper': '#f2eff6',
            'card': '#fdfbff',
            'text': '#211f30',
            'quiet_text': '#656178',
            'accent': '#686ba6',
            'strong_accent': '#565990',
            'frame': '#666cbe',
            'field': '#e9e5f0',
            'tag': '#e4e1ee',
            'hovered_tag': '#d8d4e7',
            'tag_text': '#54527a',
        },
        'dark': {
            'paper': '#1b1826',
            'card': '#292437',
            'text': '#f1eef7',
            'quiet_text': '#a49db6',
            'accent': '#c493cf',
            'strong_accent': '#d3a8dc',
            'frame': '#b866b8',
            'field': '#211d2e',
            'focused_field': '#302a40',
            'tag': '#373049',
            'hovered_tag': '#433a58',
            'tag_text': '#c8bfd8',
        },
    },
    'lavanta-adacayi': {
        'name': 'Lavanta ve adaçayı',
        'light': {'paper': '#f2eff6', 'accent': '#686ba6'},
        'dark': {'paper': '#181d20', 'accent': '#a3cbb0'},
    },
    'murdum': {
        'name': 'Mürdüm',
        'light': {'paper': '#f5eef4', 'accent': '#84497c'},
        'dark': {'paper': '#1f1620', 'accent': '#d79bd0'},
    },
    'gece-yarisi': {
        'name': 'Gece yarısı',
        'light': {'paper': '#eef0fa', 'accent': '#4450a6'},
        'dark': {'paper': '#12142b', 'accent': '#9fabf5'},
    },
    'mavi-macenta': {
        'name': 'Mavi ve macenta',
        'light': {'paper': '#eff2fa', 'accent': '#3358b8'},
        'dark': {'paper': '#1d1524', 'accent': '#e27fbe'},
    },
    'cini': {
        'name': 'Çini',
        'light': {'paper': '#f5f7f7', 'accent': '#1d4f91'},
        'dark': {'paper': '#11203b', 'accent': '#f0876f'},
    },
    'gokyuzu-kehribar': {
        'name': 'Gökyüzü ve kehribar',
        'light': {'paper': '#ebf2f7', 'accent': '#3c7099'},
        'dark': {'paper': '#161c25', 'accent': '#e5b56c'},
    },
    'deniz-kum': {
        'name': 'Deniz ve kum',
        'light': {'paper': '#f7f1e5', 'accent': '#14708c'},
        'dark': {'paper': '#0c2029', 'accent': '#e9cf9c'},
    },
    'turkuaz': {
        'name': 'Turkuaz',
        'light': {'paper': '#eaf3f3', 'accent': '#33757b'},
        'dark': {'paper': '#141e21', 'accent': '#7fc4c6'},
    },
    'nane-murdum': {
        'name': 'Nane ve mürdüm',
        'light': {'paper': '#ebf5f0', 'accent': '#3b7a66'},
        'dark': {'paper': '#201724', 'accent': '#cf9ad0'},
    },
    'zumrut': {
        'name': 'Zümrüt',
        'light': {'paper': '#f3f5ec', 'accent': '#0b6e4f'},
        'dark': {'paper': '#0d1f19', 'accent': '#5ed2a2'},
    },
    'cam-bakir': {
        'name': 'Çam ve bakır',
        'light': {'paper': '#eef2ee', 'accent': '#2f6353'},
        'dark': {'paper': '#1a1d1c', 'accent': '#d99f78'},
    },
    'adacayi': {
        'name': 'Adaçayı',
        'light': {'paper': '#eff3ec', 'accent': '#56785c'},
        'dark': {'paper': '#171d19', 'accent': '#9cc4a0'},
    },
    'fistik': {
        'name': 'Fıstık',
        'light': {'paper': '#f2f6e6', 'accent': '#567820'},
        'dark': {'paper': '#191f12', 'accent': '#b7db7a'},
    },
    'zeytin': {
        'name': 'Zeytin',
        'light': {'paper': '#f4f3e6', 'accent': '#6f7440'},
        'dark': {'paper': '#1c1d15', 'accent': '#c3c788'},
    },
    'bahar': {
        'name': 'Bahar',
        'light': {'paper': '#fdf2f6', 'accent': '#3f7a4d'},
        'dark': {'paper': '#19211b', 'accent': '#f2a9c4'},
    },
    'bal': {
        'name': 'Bal',
        'light': {'paper': '#f9f3e2', 'accent': '#8a641c'},
        'dark': {'paper': '#1e1a12', 'accent': '#e0b661'},
    },
    'kahve': {
        'name': 'Kahve',
        'light': {'paper': '#f4eee6', 'accent': '#7a5a43'},
        'dark': {'paper': '#1d1815', 'accent': '#cdaa8c'},
    },
    'sonbahar': {
        'name': 'Sonbahar',
        'light': {'paper': '#faf1e0', 'accent': '#a0501a'},
        'dark': {'paper': '#1c2018', 'accent': '#ee9d4e'},
    },
    'kiremit': {
        'name': 'Kiremit',
        'light': {'paper': '#f8efe9', 'accent': '#a9573c'},
        'dark': {'paper': '#211916', 'accent': '#e29e80'},
    },
    'seftali-gece': {
        'name': 'Şeftali ve gece',
        'light': {'paper': '#fbf0e8', 'accent': '#b05a48'},
        'dark': {'paper': '#191c2b', 'accent': '#f0aa8e'},
    },
    'lale': {
        'name': 'Lale',
        'light': {'paper': '#fbf1ef', 'accent': '#b5303a'},
        'dark': {'paper': '#231416', 'accent': '#f28b86'},
    },
    'yilbasi': {
        'name': 'Yılbaşı',
        'light': {'paper': '#f1f6ef', 'accent': '#a8283a'},
        'dark': {'paper': '#12211a', 'accent': '#e7c167'},
    },
    'bordo': {
        'name': 'Bordo',
        'light': {'paper': '#f6efe8', 'accent': '#7d3145'},
        'dark': {'paper': '#1f1518', 'accent': '#d98a9a'},
    },
    'gunbatimi': {
        'name': 'Gün batımı',
        'light': {'paper': '#fdf0ea', 'accent': '#b04069'},
        'dark': {'paper': '#251523', 'accent': '#ffb070'},
    },
    'gul': {
        'name': 'Gül',
        'light': {'paper': '#f8eef0', 'accent': '#a5536b'},
        'dark': {'paper': '#20171b', 'accent': '#e29bb0'},
    },
    'fusya': {
        'name': 'Fuşya',
        'light': {'paper': '#fcf0f7', 'accent': '#b02c7c'},
        'dark': {'paper': '#241220', 'accent': '#f48bca'},
    },
    'klasik': {
        'name': 'Klasik',
        'light': {
            'paper': '#f6f3ed',
            'card': '#fffcf7',
            'text': '#1a1a1a',
            'quiet_text': '#6b6a6e',
            'accent': '#8e7f7f',
            'strong_accent': '#7a6c6c',
            'field': '#f0ede6',
            'tag': '#ebe7e0',
            'hovered_tag': '#e0dcd5',
            'tag_text': '#5d5c61',
        },
        'dark': {
            'paper': '#1a1a22',
            'card': '#2a2a36',
            'text': '#f0f0f0',
            'quiet_text': '#9a9aa0',
            'accent': '#c4b5b5',
            'strong_accent': '#d4c5c5',
            'border': 'rgba(255, 255, 255, 0.08)',
            'field': '#1e1e28',
            'focused_field': '#2a2a36',
            'tag': '#353540',
            'hovered_tag': '#40404c',
            'tag_text': '#bbbbbb',
        },
    },
    'grafit': {
        'name': 'Grafit',
        'light': {'paper': '#f1f1ef', 'accent': '#4a4d52'},
        'dark': {'paper': '#18191b', 'accent': '#c2c5ca'},
    },
    'hat': {
        'name': 'Hat',
        'light': {'paper': '#f8f4e8', 'accent': '#2f2b27'},
        'dark': {'paper': '#161411', 'accent': '#dcbc7a'},
    },
}


def preset_choices():
    return [(slug, preset['name']) for slug, preset in PRESETS.items()]


def get_preset(slug):
    return PRESETS.get(slug, PRESETS[DEFAULT_PRESET])

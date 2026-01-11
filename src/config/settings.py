"""設定と定数を定義するモジュール"""
from pathlib import Path
from typing import Dict

# ベースディレクトリ（環境変数から取得可能にすることを推奨）
BASE_DIR = '/Workspace/trb_ws/pj/nkdx/jyutaku_jyuyo'
BASE_DIR_NKDX = '/Workspace/trb_ws/pj/nkdx'

# ファイルパス設定
PATHS = {
    'census_xlsx': f'{BASE_DIR}/data/population_data/全国_市町村_2020国勢調査転入出数.xlsx',
    'future_pop_xlsx': f'{BASE_DIR}/data/population_data/全国_市町村_将来人口予測.xlsx',
    'output_csv': f'{BASE_DIR}/results/市区町村将来流入人口/全国_市区町村_将来流入人口.csv'
}

# カラム名マッピング（可読性向上のため）
COLUMN_MAPPING = {
    '0R1_（再掲）転入': '転入者',
    '1R1_（再掲）転出': '転出者',
    '0022_国外から': '国外からの転入者',
    '0_常住者（現住地による人口）': '常住者',
    '004_移動状況「不詳」': '移動状況不詳者',
    '003_5年前の常住市区町村「不詳」': '居住地不詳者'
}

# 町丁目処理用のデフォルト設定
DEFAULT_THRESHOLD_DIST = 800
DEFAULT_REDISTRIBUTION_RATE = 0.5
DEFAULT_WEIGHTS = {'pop': 0.8, 'main': 0.2, 'top10': 0.2}

# 処理対象の都道府県リスト
TARGET_PREFECTURES = [
    '埼玉県', '千葉県', '東京都', '神奈川県',
    '滋賀県', '京都府', '大阪府', '兵庫県', '福岡県'
]

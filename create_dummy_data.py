"""ダミーデータ作成スクリプト"""
import pandas as pd
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows

# 設定ファイルからパスを取得
import sys
sys.path.insert(0, str(Path(__file__).parent))
from src.config.config import ApplicationSettings

BASE_DIR = ApplicationSettings.BASE_DIR
BASE_DIR_NKDX = ApplicationSettings.BASE_DIR_NKDX

# Windows環境用にパスを調整（存在しない場合はプロジェクトルートに作成）
project_root = Path(__file__).parent
test_data_dir = project_root / "test_data"

# 設定ファイルのパスを一時的に変更
import src.config.config as config_module
original_base_dir = ApplicationSettings.BASE_DIR
original_base_dir_nkdx = ApplicationSettings.BASE_DIR_NKDX

# テスト用パスに変更
ApplicationSettings.BASE_DIR = str(test_data_dir / "jyutaku_jyuyo")
ApplicationSettings.BASE_DIR_NKDX = str(test_data_dir / "nkdx")
ApplicationSettings.PATHS = {
    'census_xlsx': f'{ApplicationSettings.BASE_DIR}/data/population_data/全国_市町村_2020国勢調査転入出数.xlsx',
    'future_pop_xlsx': f'{ApplicationSettings.BASE_DIR}/data/population_data/全国_市町村_将来人口予測.xlsx',
    'output_csv': f'{ApplicationSettings.BASE_DIR}/results/市区町村将来流入人口/全国_市区町村_将来流入人口.csv'
}
BASE_DIR = ApplicationSettings.BASE_DIR
BASE_DIR_NKDX = ApplicationSettings.BASE_DIR_NKDX

def create_census_excel():
    """国勢調査データのダミーExcelファイルを作成"""
    output_path = Path(BASE_DIR) / "data" / "population_data" / "全国_市町村_2020国勢調査転入出数.xlsx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    wb = Workbook()
    ws = wb.active
    
    # ヘッダー行（9行目と7行目に分散）
    # 9行目の0-5列
    header_row9 = ['男女', '年齢', '地域名', '地域識別コード', '市などの別', 'コード']
    for col_idx, value in enumerate(header_row9):
        ws.cell(row=10, column=col_idx+1, value=value)  # 0-indexedなので10行目
    
    # 7行目の5列目以降
    header_row7 = ['0R1_（再掲）転入', '1R1_（再掲）転出', '0022_国外から', '0_常住者（現住地による人口）']
    for col_idx, value in enumerate(header_row7):
        ws.cell(row=8, column=col_idx+6, value=value)  # 5列目から
    
    # データ行（10行目から）
    dummy_data = [
        ['0_総数', '00_総数', '東京都千代田区', '2', '1', '13101', 1000, 800, 50, 50000],
        ['0_総数', '00_総数', '東京都中央区', '2', '1', '13102', 1200, 900, 60, 60000],
        ['0_総数', '00_総数', '埼玉県さいたま市', '2', '1', '11100', 2000, 1500, 100, 100000],
        ['0_総数', '00_総数', '神奈川県横浜市', '2', '1', '14100', 3000, 2000, 150, 150000],
    ]
    
    for row_idx, row_data in enumerate(dummy_data, start=11):
        for col_idx, value in enumerate(row_data):
            ws.cell(row=row_idx, column=col_idx+1, value=value)
    
    wb.save(output_path)
    print(f"[OK] 作成完了: {output_path}")

def create_future_population_excel():
    """将来人口予測データのダミーExcelファイルを作成"""
    output_path = Path(BASE_DIR) / "data" / "population_data" / "全国_市町村_将来人口予測.xlsx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    wb = Workbook()
    ws = wb.active
    
    # ExcelReadSettingsに従ってヘッダーを設定
    # FUTURE_POP_HEADER_ROW_1 = 3 (0-indexedなので4行目、1-indexedなので4行目)
    # FUTURE_POP_HEADER_ROW_2 = 4 (0-indexedなので5行目、1-indexedなので5行目)
    # FUTURE_POP_HEADER_COLS_1 = slice(0, 4) -> 0-3列 (1-indexedなので1-4列)
    # FUTURE_POP_HEADER_COLS_2 = slice(4, 11) -> 4-10列 (1-indexedなので5-11列)
    # FUTURE_POP_DATA_START_ROW = 4 (0-indexedなので5行目、1-indexedなので5行目)
    
    # 4行目（1-indexed、0-indexedでは3）に最初の4列のヘッダーを設定
    header_row3 = ['地域名', '地域識別コード', '市などの別', 'コード']
    for col_idx, value in enumerate(header_row3):
        ws.cell(row=4, column=col_idx+1, value=value)
    
    # 5行目（1-indexed、0-indexedでは4）に残りの列のヘッダーを設定
    header_row4 = ['2020年', '2025年', '2030年', '2035年', '2040年', '2045年', '2050年']
    for col_idx, value in enumerate(header_row4):
        ws.cell(row=5, column=col_idx+5, value=value)
    
    # データ行（5行目から、0-indexedなので5行目、1-indexedなので6行目から）
    dummy_data = [
        ['東京都千代田区', '2', '1', '13101', 50000, 51000, 52000, 53000, 54000, 55000, 56000],
        ['東京都中央区', '2', '1', '13102', 60000, 61000, 62000, 63000, 64000, 65000, 66000],
        ['埼玉県さいたま市', '2', '1', '11100', 100000, 101000, 102000, 103000, 104000, 105000, 106000],
        ['神奈川県横浜市', '2', '1', '14100', 150000, 151000, 152000, 153000, 154000, 155000, 156000],
    ]
    
    for row_idx, row_data in enumerate(dummy_data, start=6):  # データは6行目から（1-indexed）
        for col_idx, value in enumerate(row_data):
            ws.cell(row=row_idx, column=col_idx+1, value=value)
    
    wb.save(output_path)
    print(f"[OK] 作成完了: {output_path}")

def create_town_census_csv(area="東京都"):
    """町丁目実績データのダミーCSVファイルを作成"""
    output_path = Path(BASE_DIR) / "data" / "population_data" / area / f"{area}_町丁目_2020国勢調査人口.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # ヘッダー行（3行スキップ）
    header = ['都道府県名', '市区町村名', '町丁字名', '男女', '年齢', '市区町村コード', '町丁字コード',
              'col1', 'col2', 'col3', 'col4', 'col5', 'col6', 'col7', 'col8', 'col9', 'col10',
              '自市内他区から', '県内他市町村から', '他県から']
    
    data = [
        ['東京都', '千代田区', '丸の内', '総数', '00_総数', '13101', '001', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100, 50, 30],
        ['東京都', '千代田区', '有楽町', '総数', '00_総数', '13101', '002', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 80, 40, 20],
        ['東京都', '中央区', '銀座', '総数', '00_総数', '13102', '001', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 120, 60, 40],
    ]
    
    df = pd.DataFrame(data, columns=header)
    
    # 3行の空行を追加
    with open(output_path, 'w', encoding='cp932', newline='') as f:
        f.write('\n' * 3)
        df.to_csv(f, index=False, encoding='cp932')
    
    print(f"[OK] 作成完了: {output_path}")

def create_town_future_population_csv(area="東京都"):
    """町丁目将来人口予測データのダミーCSVファイルを作成"""
    input_dir = Path(BASE_DIR_NKDX) / "task2_labor_pred" / "data" / "将来人口推計_小地域" / area / "町丁目"
    input_dir.mkdir(parents=True, exist_ok=True)
    
    # マルチインデックスヘッダー
    header = pd.MultiIndex.from_tuples([
        ('市区町村名', ''),
        ('市区町村コード', ''),
        ('町丁字名', ''),
        ('町丁字コード', ''),
        ('令和2年（人口・総数）', '総数'),
        ('令和22年（人口・総数）', '総数'),
    ])
    
    data = [
        ['千代田区', '13101', '丸の内', '001', 5000, 5500],
        ['千代田区', '13101', '有楽町', '002', 3000, 3200],
        ['中央区', '13102', '銀座', '001', 4000, 4200],
    ]
    
    df = pd.DataFrame(data, columns=header)
    output_path = input_dir / f"人口・世帯予測結果_{area}千代田区.csv"
    df.to_csv(output_path, index=False, encoding='CP932')
    
    print(f"[OK] 作成完了: {output_path}")

def create_geojson_files(area="東京都"):
    """GeoJSONファイルのダミーデータを作成"""
    geo_dir = Path(BASE_DIR) / "data" / "geo_data" / area
    geo_dir.mkdir(parents=True, exist_ok=True)
    
    # メイン駅距離データ
    main_geo = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "KEY_CODE": "13101001001",
                    "HubDist": 500
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [139.7671, 35.6812]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "KEY_CODE": "13101001002",
                    "HubDist": 800
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [139.7681, 35.6822]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "KEY_CODE": "13102001001",
                    "HubDist": 600
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [139.7691, 35.6832]
                }
            }
        ]
    }
    
    main_path = geo_dir / f"center_to_station_{area}_投影座標系.geojsons"
    with open(main_path, 'w', encoding='utf-8') as f:
        json.dump(main_geo, f, ensure_ascii=False, indent=2)
    
    print(f"[OK] 作成完了: {main_path}")
    
    # トップ10駅距離データ
    top10_geo = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "KEY_CODE": "13101001001",
                    "HubDist": 400
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [139.7671, 35.6812]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "KEY_CODE": "13101001002",
                    "HubDist": 700
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [139.7681, 35.6822]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "KEY_CODE": "13102001001",
                    "HubDist": 500
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [139.7691, 35.6832]
                }
            }
        ]
    }
    
    top10_path = geo_dir / f"center_to_top10station_{area}_投影座標系.geojsons"
    with open(top10_path, 'w', encoding='utf-8') as f:
        json.dump(top10_geo, f, ensure_ascii=False, indent=2)
    
    print(f"[OK] 作成完了: {top10_path}")

if __name__ == "__main__":
    print("ダミーデータを作成します...")
    print(f"出力先: {test_data_dir}")
    
    # 市区町村レベルのデータ
    create_census_excel()
    create_future_population_excel()
    
    # 町丁目レベルのデータ（東京都のみ）
    create_town_census_csv("東京都")
    create_town_future_population_csv("東京都")
    create_geojson_files("東京都")
    
    print("\n[OK] すべてのダミーデータの作成が完了しました！")
    print(f"\n設定ファイルのパスは一時的に変更されています。")
    print(f"BASE_DIR: {BASE_DIR}")
    print(f"BASE_DIR_NKDX: {BASE_DIR_NKDX}")

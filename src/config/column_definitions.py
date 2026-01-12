"""カラム名の標準定義

このモジュールでは、ドメインロジックで使用する標準化されたカラム名を定義します。
インフラ層では、データソース固有のカラム名をこれらの標準名にマッピングします。
"""
from typing import Dict, List


# 標準化されたカラム名（ドメイン層で使用）
class StandardColumns:
    """標準化されたカラム名定数"""
    
    # 人口・移動関連
    DOMESTIC_INFLOW = "domestic_inflow"  # 国内からの転入者
    TOTAL_INFLOW = "total_inflow"  # 転入者（総計）
    FOREIGN_INFLOW = "foreign_inflow"  # 国外からの転入者
    OUTFLOW = "outflow"  # 転出者
    POPULATION = "population"  # 常住者
    
    # 計算結果
    OUTFLOW_RATE = "outflow_rate"  # 転出率
    DISTRIBUTION_RATE = "distribution_rate"  # 分配率
    
    # 地域識別
    REGION_CODE = "region_code"  # 地域名コード
    REGION_NAME = "region_name"  # 地域名
    
    # 将来人口（動的に生成される）
    # フォーマット: future_population_{year} 例: future_population_2020
    # 転出数: outflow_count_{year}
    # 転入数: inflow_count_{year}
    
    # 人口増減
    POPULATION_CHANGE_DIFF = "population_change_diff"  # 人口増減差分


# 国勢調査データのカラムマッピング（生データ -> 標準カラム名）
CENSUS_COLUMN_MAPPING: Dict[str, str] = {
    '0R1_（再掲）転入': StandardColumns.TOTAL_INFLOW,
    '1R1_（再掲）転出': StandardColumns.OUTFLOW,
    '0022_国外から': StandardColumns.FOREIGN_INFLOW,
    '0_常住者（現住地による人口）': StandardColumns.POPULATION,
    '004_移動状況「不詳」': '移動状況不詳者',  # 現時点で未使用
    '003_5年前の常住市区町村「不詳」': '居住地不詳者',  # 現時点で未使用
}

# 国勢調査データの必須カラム（標準化後の名前）
REQUIRED_CENSUS_COLUMNS: List[str] = [
    StandardColumns.TOTAL_INFLOW,
    StandardColumns.OUTFLOW,
    StandardColumns.FOREIGN_INFLOW,
    StandardColumns.POPULATION,
    StandardColumns.REGION_CODE,
    StandardColumns.REGION_NAME,
]

# 将来人口予測データの標準カラム名
REQUIRED_FUTURE_POPULATION_COLUMNS: List[str] = [
    StandardColumns.REGION_CODE,
]

# フィルタリング条件（インフラ層で適用）
class FilterConditions:
    """データフィルタリング条件"""
    
    # 男女フィルター値
    GENDER_TOTAL = '0_総数'
    GENDER_TOTAL_JP = '総数'  # 町丁目データ用
    
    # 年齢フィルター値
    AGE_TOTAL = '00_総数'
    
    # 地域識別コードの除外値
    REGION_ID_EXCLUDE = ['1', 'a']
    
    # 市などの別の除外値
    CITY_TYPE_EXCLUDE = ['1', 'a']


# 生データのカラム名（データソース固有、インフラ層で使用）
class SourceColumns:
    """データソース固有のカラム名定数"""
    
    # 国勢調査データの生カラム名
    GENDER = '男女'
    AGE = '年齢'
    REGION_NAME_RAW = '地域名'
    REGION_ID = '地域識別コード'
    CITY_TYPE = '市などの別'
    CODE = 'コード'
    
    # 町丁目データのカラム名
    CITY_CODE = '市区町村コード'
    TOWN_CODE = '町丁字コード'
    CITY_NAME = '市区町村名'
    TOWN_NAME = '町丁字名'
    
    # 町丁目流入実績データのカラム名
    WITHIN_CITY = '自市内他区から'
    WITHIN_PREFECTURE = '県内他市町村から'
    FROM_OTHER_PREFECTURE = '他県から'
    
    # GeoJSONデータのカラム名
    HUB_DIST = 'HubDist'
    KIGO_E = 'KIGO_E'
    KEY_CODE = 'KEY_CODE'
    KIGO_E_VALUE = 'E1'  # 駅種別コードの値


# Excel読み込み設定
class ExcelReadSettings:
    """Excelファイル読み込み時の設定値"""
    
    # 将来人口予測Excelの読み込み設定
    FUTURE_POP_HEADER_ROW_1 = 3
    FUTURE_POP_HEADER_ROW_2 = 4
    FUTURE_POP_HEADER_COLS_1 = slice(0, 4)
    FUTURE_POP_HEADER_COLS_2 = slice(4, 11)
    FUTURE_POP_DATA_START_ROW = 4
    FUTURE_POP_TOTAL_COLS = 11


# 町丁目キー生成設定
class TownKeySettings:
    """町丁目キー生成時の設定値"""
    
    # 地域識別番号によるzfill長さ
    REGION_ID_2_ZFILL = 4
    REGION_ID_OTHER_ZFILL = 6
    DEFAULT_TOWN_CODE = "0"
